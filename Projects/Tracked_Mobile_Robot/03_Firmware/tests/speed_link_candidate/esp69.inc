/* State belongs to dp. Reset together with the complete transaction. */
static bool output69(const stm_telemetry_t *t)
{
    if (!dp.corrections) return dp_output_matches(t, dp.point_value);
    /* A response may overtake one queued TEL. Accept only the immediately
     * preceding pair for a timestamp strictly earlier than the new edge. */
    uint32_t age = dp.corrected_at - t->t_ms;
    if (age && age <= 50U)
        return t->left_pwm == dp.previous_left && t->right_pwm == dp.previous_right;
    if (age && age <= INT32_MAX) return false;
    if (t->encoder_t_ms == dp.corrected_at &&
        (t->left_cps != dp.lc || t->right_cps != dp.rc)) return false;
    return t->left_pwm == dp.left && t->right_pwm == dp.right;
}

static bool drive69(const char *line, uint32_t tick)
{
    int32_t lc, rc, lp, rp;
    int dir = dp.plan.direction;
    if (dp.corrections && !dp.witnessed) return false;
    if (dp.phase != DP_KEEP1 || dp.points != 1U || dp.failure ||
        tick - dp.point_tick < 300U || tick - dp.point_tick >= 1000U ||
        tick - dp.last_ack_tick > INT32_MAX ||
        (dp.corrections && (tick - dp.corrected_at < 100U || tick - dp.corrected_at > 120U)) ||
        !stm_parse_i32_field(line,"lc=",&lc) || !stm_parse_i32_field(line,"rc=",&rc) ||
        !stm_parse_i32_field(line,"lp=",&lp) || !stm_parse_i32_field(line,"rp=",&rp) ||
        (dir > 0 ? (lc <= 0 || rc <= 0 || lp <= 0 || rp <= 0)
                 : (lc >= 0 || rc >= 0 || lp >= 0 || rp >= 0)) ||
        lp < -100 || lp > 100 || rp < -100 || rp > 100) return false;
    char canonical[128];
    int n = snprintf(canonical, sizeof canonical,
        "DRIVE,arm=%" PRIu32 ",lc=%" PRIi32 ",rc=%" PRIi32 ",lp=%" PRIi32
        ",rp=%" PRIi32 ",t_ms=%" PRIu32, dp.base+1U, lc, rc, lp, rp, tick);
    if (n <= 0 || (size_t)n >= sizeof canonical || strcmp(line, canonical)) return false;
    dp.previous_left = dp.corrections ? dp.left : dp.point_value;
    dp.previous_right = dp.corrections ? dp.right : dp.point_value;
    dp.lc = lc;
    dp.rc = rc;
    dp.left = lp;
    dp.right = rp;
    dp.corrected_at = tick;
    dp.witnessed = false;
    ++dp.corrections;
    return true;
}

/* Keep the original ARM, zero CMD and DISARM acknowledgments unwrapped.
 * Other P replies echo the signed goal and the number of committed updates.
 * A missing final DRIVE is detectable even when the next frame is zero. */
static const char *unwrap69(const char *line)
{
    int cps = 0;
    const char *p = prefix69(line, &cps);
    if (!p) return NULL;
    if (!dp.plan.speed_cps) return cps ? NULL : line;
    if (!cps) {
        if ((dp.phase == DP_ARM || dp.phase == DP_ZERO || dp.phase == DP_STOP) &&
            !strncmp(line, "ACK,", 4)) return line;
        return NULL;
    }
    if (cps != dp.plan.speed_cps || dp.phase == DP_ARM || dp.phase == DP_ZERO ||
        dp.phase >= DP_STOP || p[0] < '0' || p[0] > '7' || p[1] != ',') return NULL;
    unsigned count = (unsigned)(p[0]-'0');
    p += 2;
    if (count != dp.corrections + (!strncmp(p,"DRIVE,",6) ? 1U : 0U)) return NULL;
    return p;
}
