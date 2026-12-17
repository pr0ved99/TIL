# SENSOR-LINK-85 · 연결된 함수 구간 전체

[수정 이유와 바뀌는 줄만 보기](README.md)

[STM32 uart_mvp_protocol.c](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c)의 83회차 저장본을 기준으로 한다. 아래 세 구간은 변경 후의 전체 내용이다. README의 부분 입력을 끝냈다면 중복해서 입력하지 않는다.

## 1. 수신 처리와 출력 판단 순서

[1969~2060행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1969) 전체를 한 번에 교체한다.

```c
static uint32_t process_rx85(uint32_t budget){
    uint8_t byte;
    for(; budget != 0U; budget--){
        (void)estop_enforce_latch();
        command_timeout_enforce();
        distance_motion_enforce();

        if(s_rx_desync_pending != 0u){
            begin_rx_resynchronization();
        }

        if(!ring_buffer_pop(&s_rx_rb, &byte)){
            break;
        }

        if(s_rx_desync_pending != 0u){
            begin_rx_resynchronization();
            continue;
        }

        /* CAN (0x18) cancels a pending line without executing it.
         * Keep discarding through LF; preserve a prior hardware-error report.
         * Cancel a pending preview immediately. DISARM still owns its ACK.
         */
        if(byte == 0x18u){
#if TMR_DUTY_BENCH_ENABLED
            preview_close();
#endif
            s_line_len = 0u;
            s_line_overflow = 0u;
            if(s_rx_line_mode == UART_RX_COLLECT){
                s_rx_line_mode = UART_RX_DISCARD_CANCEL;
            }
            continue;
        }

        if(s_rx_line_mode != UART_RX_COLLECT){
            if(byte == '\n'){
                if(s_rx_line_mode == UART_RX_DISCARD_ERROR){
                    uart_sendf("ERR,seq=0,type=RX,code=RX_DESYNC\n");
                }
                s_rx_line_mode = UART_RX_COLLECT;
            }
            continue;
        }

        if(byte == '\n'){
            if(s_line_len > 0u && s_line[s_line_len - 1u] == '\r'){
                s_line_len--;
            }
            if(s_line_len > UART_FRAME_MAX_LEN){
                s_line_overflow = 1u;
            }
            s_line[s_line_len] = '\0';

            if(s_line_overflow){
                s_error_count++;
                uart_sendf("ERR,seq=0,type=RX,code=LINE_OVERFLOW\n");
            }
            else if(s_line_len > 0u){
                handle_line(s_line, (size_t)s_line_len);
            }

            s_line_len = 0u;
            s_line_overflow = 0u;
            continue;
        }

        if(s_line_len < (UART_LINE_BUFFER_SIZE - 1u)){
            s_line[s_line_len] = (char)byte;
            s_line_len++;
        }
        else{
            s_line_overflow = 1u;
        }
    }
    return budget;
}

void uart_mvp_process(void){
    uart_tx_poll();
#if TMR_DUTY_BENCH_ENABLED
    uint32_t budget = UART_RX_POLL_BYTE_BUDGET;
    for (unsigned pass = 0; pass < 2U; ++pass) {
        budget = process_rx85(budget);
        bool retry_rx = false;
        preview_poll(pass == 0U && budget ? &retry_rx : NULL);
        if (!retry_rx) break;
    }
#else
    (void)process_rx85(UART_RX_POLL_BYTE_BUDGET);
#endif
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    delayed_disarm_ack_poll();
#endif
    if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){
        send_tel();
    }
    uart_tx_poll();
}
```

## 2. 다시 읽어야 할 때 계산을 보류

[1502~1582행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1502) 전체를 한 번에 교체한다.

```c
static void preview_poll(bool *retry_rx)
{
    if (preview.phase==PREVIEW_IDLE || preview.phase==PREVIEW_CLOSED) return;
    const uint32_t now=HAL_GetTick();
    if (!preview_live(now)) {
        preview_close();
        return;
    }
    if (preview.phase!=PREVIEW_WAIT_KEEP) return;
    duty_input_t in=preview_input(now);
    duty_trial_t next=preview.trial;
    const int16_t old=next.request;

    speed68_t proposed = speed;
    predict68(&next, &proposed, &in, now);
    const int16_t value = next.request;
    if (next.phase==DUTY_ABORT) {
        bench_fault(next.reason,next.fault_sides,now);
        return;
    }
    if (speed.enabled) {
        if (!apply68(next, proposed, now, retry_rx)) return;
        report69(now);
    } else {
        /* An unfinished line can be a stop. Do not postpone any zero. */
        if (((value && value!=old) || next.phase==DUTY_DONE) &&
            (s_line_len || ring_buffer_available(&s_rx_rb))) return;
        if (value!=old) {
            if (!value) motor_output_stop_all();
            else if (value < -100 || value > 100 || !preview_live(HAL_GetTick()) ||
                     motor_output_set_signed(duty_output(next.plan.target,0,value),
                                             duty_output(next.plan.target,1,value))!=HAL_OK) {
                bench_fault(DUTY_OUTPUT,0U,now);
                return;
            }
            preview.trial=next;
            if (!preview_live(HAL_GetTick())) {
                preview_close();
                return;
            }
        } else preview.trial=next;

    }
    if (value!=old) {
        quiet_sent=quiet_echoed=false;
        if (!bench_index) preview_first_permille=value;
        ++bench_index;
        if (duty_seeking(next.plan.mode)) {
            reply69("DUTY_POINT,arm=%lu,i=%u,value=%d,t_ms=%lu,m=%08lx%08lx\n",
                       (unsigned long)preview.arm,bench_index,(int)value,(unsigned long)now,
                       (unsigned long)next.misses[1],(unsigned long)next.misses[0]);
        } else {
            reply69("DUTY_POINT,arm=%lu,i=%u,value=%d,t_ms=%lu\n",
                       (unsigned long)preview.arm,bench_index,(int)value,(unsigned long)now);
        }
    }
    /* Both tracks must be still. Signal the midpoint once, then require
     * the remaining 200 ms and a matching echo before any restart. */
    if (bench_index && !quiet_sent && next.phase==DUTY_REST &&
        next.still_ms-next.phase_ms<1600U && now-next.still_ms>=200U &&
        now-in.sample_ms<=5U) {
        quiet_sent=true;
        quiet_since=next.still_ms;
        reply69("DUTY_QUIET,arm=%lu,i=%u,since=%lu,t_ms=%lu\n",
                   (unsigned long)preview.arm,bench_index,(unsigned long)quiet_since,
                   (unsigned long)now);
    }
    if (next.phase==DUTY_DONE) {
        preview_close();
        if (duty_seeking(next.plan.mode)) {
            reply69("DUTY_RESULT,arm=%lu,seq=%lu,proposed=%d,t_ms=%lu,m=%08lx%08lx\n",
                       (unsigned long)preview.arm,(unsigned long)preview.seq,
                       (int)preview_first_permille,(unsigned long)now,
                       (unsigned long)next.misses[1],(unsigned long)next.misses[0]);
        } else {
            reply69("DUTY_RESULT,arm=%lu,seq=%lu,proposed=%d,t_ms=%lu\n",
                       (unsigned long)preview.arm,(unsigned long)preview.seq,
                       (int)preview_first_permille,(unsigned long)now);
        }
    }
}
```

## 3. 재확인을 요청할 수 있는 조건

[1333~1391행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1333) 전체를 한 번에 교체한다.

```c
/* Only an unread byte may request one more pass. Never renew a lease here. */
static bool check_keep85(uint32_t now, uint32_t age, const char *block, bool *retry_rx)
{
    unsigned queued = ring_buffer_available(&s_rx_rb);
    if (block) return rx_abort83(now, block, queued, age);
    if (queued && retry_rx) {
        *retry_rx = true;
        return false;
    }
    const char *why = keep_block83(queued);
    if (why) return rx_abort83(now, why, queued, age);
    return true;
}

static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now, bool *retry_rx)
{
    const int16_t left = expected68(&next, &proposed, 0);
    const int16_t right = expected68(&next, &proposed, 1);
    const bool changed = left != expected68(&preview.trial, &speed, 0) ||
                         right != expected68(&preview.trial, &speed, 1);
    const bool pending = s_line_len || ring_buffer_available(&s_rx_rb);
    if (!left && !right) {
        if (changed) motor_output_stop_all();
    } else {
        if (speed.waiting_keep) {
            uint32_t age = now - speed.loop.window_ms;
            if (age > 5U || preview.seq != speed.waiting_keep) {
                const char *block = age > 5U ? "timeout" : NULL;
                if (!check_keep85(now, age, block, retry_rx)) return false;
            } else {
                proposed.waiting_keep = 0U;
            }
        }
        const bool update = speed.tracking && proposed.tracking &&
                            proposed.loop.result.status == P67_COMPUTED;
        if (update) proposed.held = false;
        if (pending && (changed || proposed.tracking != speed.tracking)) {
            if (proposed.tracking != speed.tracking || !speed.tracking) {
                duty_reason_t reason = proposed.tracking != speed.tracking ?
                                       DUTY_RX_ATTACH : DUTY_RX_START;
                bench_fault(reason, 0U, now);
                return false;
            }
            uint32_t age = now - proposed.loop.window_ms;
            const char *block = !update ? "no_update" :
                                !reports69 ? "first" :
                                mode70 == MODE70_OFF ? "off" :
                                speed.held ? "repeat" :
                                age > 5U ? "old_sample" : NULL;
            if (!check_keep85(now, age, block, retry_rx)) return false;
            /* Advance the sample, keep the applied pair and freeze I. */
            proposed.loop.result.pm[0] = speed.loop.result.pm[0];
            proposed.loop.result.pm[1] = speed.loop.result.pm[1];
            proposed.ctl = speed.ctl;
            proposed.waiting_keep = preview.seq + 1U;
            proposed.held = true;
        } else if (changed && (left < -100 || left > 100 || right < -100 || right > 100 ||
                   !preview_live(HAL_GetTick()) || motor_output_set_signed(left, right) != HAL_OK)) {
            bench_fault(DUTY_OUTPUT, 0U, now);
            return false;
        }
    }
    if (pending && next.phase == DUTY_DONE) return false;
    preview.trial = next;
    speed = proposed;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}
```
