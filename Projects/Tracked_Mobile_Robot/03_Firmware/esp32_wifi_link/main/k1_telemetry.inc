/* K1 is a read-only observation. A frame never advances TEL, the startup
 * handshake, the command owner or a trial. Only the UART task publishes. */
enum { K1_FRESH_MS = 300U };

typedef struct {
    uint32_t seq, ms, j7_uv, j8_uv;
    const char *state, *reason;  /* pointers to the allowed literals below */
    uint64_t received_ms;
    bool valid;
} stm_k1_t;

static stm_k1_t s_stm_k1;

static bool k1_number(const char **cursor, const char *prefix, uint32_t *value)
{
    size_t n = strlen(prefix);
    if (strncmp(*cursor, prefix, n) != 0) return false;
    *cursor += n;
    if (**cursor == '0' && (*cursor)[1] >= '0' && (*cursor)[1] <= '9') return false;
    return wifi_command_parse_u32(cursor, value);
}

static bool k1_parse(const char *line, stm_k1_t *out)
{
    /* Validate the complete suffix. No free-form UART text reaches JSON. */
    static const struct { const char *state, *reason; bool valid; } allowed[] = {
        {"BOTH_LOW", "-", true}, {"J7_ONLY", "-", true}, {"BOTH_HIGH", "-", true},
        {"PENDING", "BOTH_LOW", true}, {"PENDING", "J7_ONLY", true},
        {"PENDING", "BOTH_HIGH", true}, {"PENDING", "voltage_step", true},
        {"UNRESOLVED", "intermediate", true},
        {"REVIEW", "pair_gap", true}, {"REVIEW", "j8_only", true},
        {"OUT_OF_RANGE", "input_range", false}, {"STALE", "block_timeout", false},
        {"INVALID", "adc_dma_start", false}, {"INVALID", "tim2_start", false},
        {"INVALID", "adc_or_dma_error", false}, {"INVALID", "missed_block", false},
        {"INVALID", "block_changed", false}, {"INVALID", "discontinuity", false},
        {"INVALID", "zero_vrefint", false}, {"INVALID", "adc_range", false},
        {"INVALID", "reference_range", false}
    };
    uint32_t valid;
    if (!k1_number(&line, "K1,seq=", &out->seq) ||
        !k1_number(&line, ",ms=", &out->ms) ||
        !k1_number(&line, ",valid=", &valid) || valid > 1U ||
        !k1_number(&line, ",j7_uv=", &out->j7_uv) ||
        !k1_number(&line, ",j8_uv=", &out->j8_uv) ||
        strncmp(line, ",state=", 7U) != 0) return false;
    if (valid ? (out->j7_uv > 16000000U || out->j8_uv > 16000000U)
              : (out->j7_uv != UINT32_MAX || out->j8_uv != UINT32_MAX)) return false;
    line += 7;
    for (size_t i = 0; i < sizeof allowed / sizeof allowed[0]; ++i) {
        const size_t n = strlen(allowed[i].state);
        if (valid == allowed[i].valid && !strncmp(line, allowed[i].state, n) &&
            !strncmp(line + n, ",reason=", 8U) && !strcmp(line + n + 8, allowed[i].reason)) {
            out->state = allowed[i].state;
            out->reason = allowed[i].reason;
            out->valid = valid != 0;
            return true;
        }
    }
    return false;
}

/* Append to the regular status object. No additional socket, request or ticket. */
static int k1_append_json(char *json, size_t capacity, size_t length,
                          const stm_k1_t *k, uint64_t now, uint32_t tel_ms, bool fresh)
{
    if (!length || length >= capacity || json[length - 1] != '}') return -1;
    size_t offset = length - 1U;
    size_t room = capacity - offset;
    const uint64_t age = now - k->received_ms;
    int n;
    if (!fresh || !k->reason || age >= K1_FRESH_MS ||
        (tel_ms - k->ms >= K1_FRESH_MS && k->ms - tel_ms >= K1_FRESH_MS)) {
        n = snprintf(json + offset, room, ",\"k1\":null}");
    } else {
        char volts[56] = "\"j7_uv\":null,\"j8_uv\":null";
        if (k->valid) {
            int v = snprintf(volts, sizeof volts, "\"j7_uv\":%" PRIu32 ",\"j8_uv\":%" PRIu32,
                             k->j7_uv, k->j8_uv);
            if (v < 0 || (size_t)v >= sizeof volts) return -1;
        }
        n = snprintf(json + offset, room,
            ",\"k1\":{\"seq\":%" PRIu32 ",\"ms\":%" PRIu32 ",\"age_ms\":%" PRIu64
            ",\"valid\":%s,%s,\"state\":\"%s\",\"reason\":\"%s\"}}",
            k->seq, k->ms, age, k->valid ? "true" : "false", volts, k->state, k->reason);
    }
    return n < 0 || (size_t)n >= room ? -1 : (int)offset + n;
}
