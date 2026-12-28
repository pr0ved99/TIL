/* TRK183 read-only history. The UART task appends under s_stm_lock. HTTP
 * copies one entry at a time and releases the lock before formatting/I/O. */
enum { HISTORY183_CAP = 160, HISTORY183_PAGE = 3072 };
typedef struct {
    uint64_t rx_ms;
    char text[224];
} history183_item_t;
static history183_item_t history183[HISTORY183_CAP];
static uint64_t history183_head;

static history183_item_t *history183_next_locked(void)
{
    history183_item_t *item = &history183[history183_head % HISTORY183_CAP];
    item->rx_ms = (uint64_t)esp_timer_get_time() / 1000U;
    ++history183_head;
    return item;
}

static void history183_line_locked(const char *line)
{
    history183_item_t *item = history183_next_locked();
    size_t n = strlen(line);
    if (n >= sizeof item->text) strcpy(item->text, "X,size");
    else memcpy(item->text, line, n + 1U);
}

static void history183_tel_locked(const stm_telemetry_t *t)
{
    history183_item_t *item = history183_next_locked();
    const char *pair = pair41.state ? pair41.state : "WAIT";
    if (!strcmp(pair, "MATCH") || !strcmp(pair, "CHECK")) {
        if (strcmp(s_stm_startup_status, "READY")) pair = "STARTUP";
        else if (item->rx_ms - pair41.received >= SENSOR41_ECHO) pair = "STALE";
    }
    int n = snprintf(item->text, sizeof item->text,
        "T,%" PRIu32 ",%s,%s,%" PRIu32 ",%s,%s,%" PRIu32 ",%" PRIu32
        ",%" PRIi32 ",%" PRIi32 ",%u,%" PRIu32 ",%" PRIi32 ",%" PRIi32
        ",%" PRId64 ",%" PRId64 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32,
        pair41.stm, s_stm_startup_status, pair, t->t_ms, t->state, t->reason,
        t->last_seq, t->command_age_ms, t->left_pwm, t->right_pwm,
        (unsigned)t->encoder_valid, t->encoder_t_ms, t->left_cps, t->right_cps,
        t->left_count, t->right_count, t->err, t->drop, s_stm_tel_count);
    if (n <= 0 || (size_t)n >= sizeof item->text) strcpy(item->text, "X,tel");
}

/* No diagnostic payload goes through command parsing or refreshes any lease. */
static void history183_diag(const char *line)
{
    size_t n = strlen(line);
    char crc[5];
    bool ok = n > 10 && n < 192 && line[n - 5] == ',';
    if (ok) {
        snprintf(crc, sizeof crc, "%04X", trk_crc(line, (unsigned)n - 5U));
        ok = !strcmp(crc, line + n - 4);
    }
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    history183_line_locked(ok ? line : "X,crc");
    xSemaphoreGive(s_stm_lock);
}

/* Cursor is private to the caller. Zero boot requests the oldest available
 * record. A reboot yields a different boot ID and starts a fresh segment. */
static int history183_page(char *dst, size_t size, uint32_t boot, uint64_t after)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    uint64_t last = history183_head;
    uint64_t now = (uint64_t)esp_timer_get_time() / 1000U;
    xSemaphoreGive(s_stm_lock);
    uint64_t first = last < HISTORY183_CAP ? 1U : last - HISTORY183_CAP + 1U;
    if (boot != s_boot_id) after = 0;
    if (after > last) return -1;
    int n = snprintf(dst, size, "W183,1,%" PRIu32 ",%" PRIu64 ",%" PRIu64 ",%" PRIu64 "\n",
                     s_boot_id, now, first, last);
    if (n < 0 || (size_t)n >= size) return -1;
    for (uint64_t id = after < first ? first : after + 1U; id <= last; ++id) {
        history183_item_t item;
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
        bool overrun = history183_head - id >= HISTORY183_CAP;
        if (!overrun) item = history183[(id - 1U) % HISTORY183_CAP];
        xSemaphoreGive(s_stm_lock);
        if (overrun) return -1; /* Retry against the new oldest record. */
        int len = snprintf(dst + n, size - n, "%" PRIu64 ",%" PRIu64 ",%s\n",
                           id, item.rx_ms, item.text);
        if (len < 0) return -1;
        if ((size_t)len >= size - n) break;
        n += len;
    }
    return n;
}
