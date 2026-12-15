/* Called only by stm_uart_rx_task. Recheck the owner's lease at the last
 * possible point before committing each non-stop frame. No lock spans I/O. */
static int preview_write(int port, const char *line, int n)
{
    if (dp.phase != DP_STOP) {
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
        const bool commit = preview_permitted_locked(wifi_control_now());
        if (!commit) dp.failure = preview_owner.loss;
        xSemaphoreGive(s_stm_lock);
        if (!commit) return -1;
    }
    return uart_write_bytes(port, line, n);
}

static bool preview_check_locked(void)
{
    const bool permitted = preview_permitted_locked(wifi_control_now());
    if (!permitted && dp_active()) dp_cancel(preview_owner.loss ? preview_owner.loss : "permission");
    return permitted;
}

/* Validation of the last stopped TEL and final publication have one lock
 * boundary. A revoked lease cannot turn into PASS during stop confirmation. */
static void preview_finish_locked(void)
{
    if (dp.phase < DP_PASS || preview_owner.finished) return;
    preview_owner.live = false;
    preview_owner.pending = false;
    preview_owner.finished = true;
}

static void preview_tel(const stm_telemetry_t *tel)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    preview_check_locked();
    dp_tel(tel, wifi_control_now());
    preview_finish_locked();
    xSemaphoreGive(s_stm_lock);
}

static void preview_reply(const char *line)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    preview_check_locked();
    dp_reply(line, wifi_control_now());
    preview_finish_locked();
    xSemaphoreGive(s_stm_lock);
}

/* DISARM can arrive before SELECT has been transmitted. Send just the stop,
 * without selecting, arming, or claiming that STM has acknowledged it. */
static void preview_stop_only(void)
{
    uint32_t seq;
    dp.failure = "manual_stop";
    if (!wifi_uart_allocate_seq(&seq)) {
        dp.phase = DP_UNCONFIRMED;
        return;
    }
    dp.base = seq - 6U; /* dp_seq reserves base+6 for the stop. */
    dp.last_ack_tick = dp.last_tel_tick = s_stm_telemetry.t_ms;
    dp.drop = s_stm_telemetry.drop;
    dp.err = s_stm_telemetry.err;
    dp.phase = DP_STOP;
}

static void preview_step(void)
{
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    const bool permitted = preview_check_locked();
    if (preview_owner.stop_requested && dp.phase == DP_IDLE) {
        preview_stop_only();
    } else if (permitted && preview_owner.pending) {
        preview_owner.pending = false;
        if (!dp_begin(preview_owner.plan, &s_stm_telemetry, wifi_control_now(), true))
            preview_revoke_locked("selection_rejected");
    }
    xSemaphoreGive(s_stm_lock);
    dp_step(wifi_control_now(), permitted);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    preview_check_locked();
    preview_finish_locked();
    xSemaphoreGive(s_stm_lock);
}
