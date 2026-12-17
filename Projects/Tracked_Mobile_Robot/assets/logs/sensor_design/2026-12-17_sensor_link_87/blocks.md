# SENSOR-LINK-87 · STM32에 반영한 일곱 구간

[검증 결과와 범위](README.md) · [작업 대상 파일](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) · [PC 검사기](../../../../03_Firmware/tests/speed_guard_77/check87.py)

**저장본 확인 완료.** 일곱 구간 모두 한 번씩 정확히 들어갔다. 아래는 적용된 코드와 이유를 확인하는 기록이다. 다시 입력할 필요가 없다. [저장본 줄 번호](installed/blocks.txt)

## 이 수정으로 달라지는 동작

엔코더가 100 ms마다 속도를 갱신하면 STM32가 새 PWM을 계산한다. 예를 들어 40번째 계산이 끝났을 때 정상적인 유지 명령의 끝만 아직 안 왔다면, 직전 출력과 PI 누적값을 유지하고 40번째 계산을 한 칸에 보관한다. 기다리는 동안에도 매번 정지 조건을 검사한다.

정상 명령이 5 ms 이내에 끝나면 보관한 보정을 한 번 적용하고 40번째 기록을 보낸다. 긴급 취소, 입력 이상, 원래의 명령 유효 시간 만료, 5 ms 초과 시 보관한 보정을 버리고 멈춘다. 수신 중이라는 이유로 명령의 수명을 연장하지 않는다.

## 저장본에서 찾아보기

행 번호와 링크는 87회차 반영 후 기준이다. 각 블록 위의 교체 설명은 입력 당시 기준이다.

### 1. [2104~2113행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2104) · uart_mvp_process에서 상태 보고 시점 선택

기존 마지막 주기 검사문 전체를 바꾼다. 바로 아래 `uart_tx_poll();`은 남긴다. 새 PWM이 대기 중인 동안 주기 보고만 잠시 미룬다. 정지 처리와 UART 전송은 계속 실행한다.

```c
    if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){
#if TMR_DUTY_BENCH_ENABLED
        if (!speed.waiting_keep) {
            bool paired = speed.tracking && speed.loop.result.status == P67_COMPUTED;
            send_tel(paired ? speed.window_sample : s_encoder_sample);
        }
#else
        send_tel(s_encoder_sample);
#endif
    }
```

### 2. [1555~1563행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1555) · preview_poll에서 보정 보고와 수신 확인 순서 정하기

기존 `report69(now);` 한 줄을 이 블록으로 바꾼다. 새 보정을 알린 다음 같은 명령에 수신 확인을 한 번 보낸다. 이때도 명령 허용 조건을 다시 검사한다.

```c
        report69(now);
        if (speed.keep_ready) {
            speed.keep_ready = false;
            if (!preview_live(HAL_GetTick())) {
                preview_close();
                return;
            }
            preview_ack(preview.seq + 1U, "DUTY_KEEP", now);
        }
```

### 3. [1472~1481행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1472) · preview_message에서 완성된 유지 명령 구분

함수 끝의 `preview_ack(m->seq, "DUTY_KEEP", now);`와 `return true;` 두 줄을 바꾼다. 마지막 닫는 중괄호는 남긴다. 기존 파서가 목표·모드·순번·ARM 번호를 검증한 뒤에만 이 경로에 들어온다. 보정과 겹치지 않으면 기존처럼 즉시 응답한다.

```c
    /* If this KEEP completes in the control window, serialize DRIVE first.
     * Validate against the old lease above. Never acknowledge a fragment. */
    if (speed.tracking && dry.tracking &&
        (speed.waiting_keep || dry.loop.result.status == P67_COMPUTED)) {
        if (speed.keep_ready) return false;
        speed.keep_ready = true;
    } else {
        preview_ack(m->seq, "DUTY_KEEP", now);
    }
    return true;
```

### 4. [1323~1414행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1323) · keep_block83부터 apply68까지 교체

`/* NULL permits`로 시작하는 주석부터 `apply68`의 닫는 중괄호까지 바꾼다. 기존 `keep_block83`과 `check_keep85`도 이 범위에 포함한다. 다음 `static bool preview_message(`는 남긴다. 이 부분이 핵심이다. 도착한 바이트가 다음 유지 명령과 일치할 가능성이 있을 때만 잠시 기다린다. 수신 버퍼에서 바이트를 꺼내는 일과 최종 승인은 기존 수신 코드가 담당한다.

```c
/* A partial line can veto a write. It can never authorize one. */
static const char *keep_prefix87(unsigned queued)
{
    if (preview.seq == UINT32_MAX) return "seq_limit";
    char expected[56];
    int n = snprintf(expected, sizeof expected, "%c,5,%d,DUTY_KEEP,seq=%lu,arm=%lu\n",
                     mode70, tag69, (unsigned long)preview.seq + 1UL,
                     (unsigned long)preview.arm);
    if (n <= 0 || (size_t)n >= sizeof expected || s_line_len + queued > (size_t)n ||
        memcmp(s_line, expected, s_line_len)) return "prefix";
    /* The ISR only appends. Leave all bytes for the normal parser. */
    unsigned tail = s_rx_rb.tail;
    for (unsigned i = 0; i < queued; ++i) {
        if (s_rx_rb.buffer[(tail + i) % RING_BUFFER_SIZE] !=
            (uint8_t)expected[s_line_len + i]) return "prefix";
    }
    return NULL;
}

/* A single slot belongs to the current 100 ms encoder window. While the
 * next KEEP is incomplete, advance the window but not PWM or the integrator. */
static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now, bool *retry_rx)
{
    bool update = speed.tracking && proposed.tracking &&
                  proposed.loop.result.status == P67_COMPUTED;
    if (update) proposed.window_sample = s_encoder_sample;
    if (speed.waiting_keep && proposed.tracking &&
        (speed.loop.last.cps[0] != s_left_cps || speed.loop.last.cps[1] != s_right_cps)) {
        bench_fault(DUTY_SAMPLE, 0U, now);
        return false;
    }
    if (proposed.tracking && (update || speed.waiting_keep)) {
        unsigned queued = ring_buffer_available(&s_rx_rb);
        uint32_t age = HAL_GetTick() - proposed.loop.window_ms;
        if (speed.waiting_keep || queued || s_line_len) {
            if (age > 5U || (speed.waiting_keep && update))
                return rx_abort83(now, "timeout", queued, age);
            if (queued && retry_rx) {
                *retry_rx = true;
                return false;
            }
            if (speed.keep_ready) {
                if (queued || s_line_len || !speed.waiting_keep ||
                    speed.waiting_keep != preview.seq + 1U)
                    return rx_abort83(now, "extra", queued, age);
                proposed.loop.result = speed.pending_output;
                proposed.ctl = speed.pending_ctl;
                proposed.waiting_keep = 0U;
                proposed.held = false;
            } else {
                const char *why = keep_prefix87(queued);
                if (why) return rx_abort83(now, why, queued, age);
                if (update) {
                    proposed.pending_output = proposed.loop.result;
                    proposed.pending_ctl = proposed.ctl;
                    proposed.loop.result = speed.loop.result;
                    proposed.loop.result.status = P67_HOLD;
                    proposed.ctl = speed.ctl;
                    proposed.waiting_keep = preview.seq + 1U;
                    proposed.held = true;
                }
            }
        }
    }

    const int16_t left = expected68(&next, &proposed, 0);
    const int16_t right = expected68(&next, &proposed, 1);
    const bool changed = left != expected68(&preview.trial, &speed, 0) ||
                         right != expected68(&preview.trial, &speed, 1);
    if (!left && !right) {
        if (changed) motor_output_stop_all();
        if (next.phase == DUTY_DONE && (s_line_len || ring_buffer_available(&s_rx_rb)))
            return false;
    } else if (changed || proposed.tracking != speed.tracking) {
        if (!speed.tracking && (s_line_len || ring_buffer_available(&s_rx_rb))) {
            bench_fault(proposed.tracking ? DUTY_RX_ATTACH : DUTY_RX_START, 0U, now);
            return false;
        }
        if (changed && (left < -100 || left > 100 || right < -100 || right > 100 ||
            !preview_live(HAL_GetTick()) || motor_output_set_signed(left, right) != HAL_OK)) {
            bench_fault(DUTY_OUTPUT, 0U, now);
            return false;
        }
    }
    preview.trial = next;
    speed = proposed;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}
```

### 5. [1266~1268행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1266) · predict68에서 5초 종료 시 보류 해제

5초 만료 분기의 `s->tracking = false;` 한 줄을 바꾼다. 뒤의 `s->loop =` 초기화는 그대로 남긴다. 종료 시각이 오면 보정을 기다리지 않고 출력을 0으로 내린다.

```c
        s->tracking = false;
        s->waiting_keep = 0U;
        s->held = s->keep_ready = false;
```

### 6. [942~946행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L942) · speed68_t에 대기 중인 계산 한 개 보관

`uint32_t waiting_keep;`와 `bool held;` 두 줄을 바꾼다. 적용 중인 PWM과 적분값을 그대로 둔 채 새 값과 해당 엔코더 표본을 임시 보관한다. 중단하면 기존 `preview_close`에서 전체를 지운다.

```c
    uint32_t waiting_keep;
    bool held, keep_ready;
    p67_result_t pending_output;
    control70_t pending_ctl;
    encoder_sample_t window_sample;
```

### 7. [454~493행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L454) · send_tel에서 보정에 쓴 엔코더 표본 사용

`static void send_tel(void){`부터 함수 끝까지 바꾼다. 다음 `parse_error_code`는 남긴다. 달라지는 곳은 함수 인자와 함수 안의 `s_encoder_sample.` 여섯 곳이다. 실제 송신 시각은 현재 시각으로 쓰고 엔코더 시각과 카운트는 계산에 사용한 표본을 쓴다. 속도 값이 대기 중 달라지면 4번에서 중단한다.

```c
static void send_tel(encoder_sample_t sample){
    uint32_t now_ms = HAL_GetTick();
    s_last_tel_ms = now_ms;
    motor_output_applied_t applied =
        motor_output_get_applied();

    char left_count[21];
    char right_count[21];
    i64_to_decimal(sample.left_count, left_count);
    i64_to_decimal(sample.right_count, right_count);

    uart_sendf("TEL,t_ms=%lu,state=%s,reason=%s,"
               "command_age_ms=%lu,last_seq=%lu,"
               "vx_mmps=%ld,w_mradps=%ld,"
               "left_pwm=%ld,right_pwm=%ld,"
               "left_cps=%ld,right_cps=%ld,"
               "encoder_valid=%u,encoder_t_ms=%lu,"
               "left_count=%s,right_count=%s,"
               "encoder_arm_valid=%u,encoder_arm_seq=%lu,"
               "batt_mv=0,drop=%lu,err=%lu\n",
                (unsigned long)now_ms,
                state_name(s_state),
                reason_name(s_reason),
                (unsigned long)command_age_ms(now_ms),
                (unsigned long)s_last_seq,
                (long)s_vx_mmps,
                (long)s_w_mradps,
                (long)applied.left_signed_permille,
                (long)applied.right_signed_permille,
                (long)s_left_cps,
                (long)s_right_cps,
                sample.valid ? 1U : 0U,
                (unsigned long)sample.sample_ms,
                left_count,
                right_count,
                sample.arm_valid ? 1U : 0U,
                (unsigned long)sample.arm_seq,
                (unsigned long)ring_buffer_dropped(&s_rx_rb),
                (unsigned long)s_error_count);
}
```

## 저장본 검사 결과

저장한 소스의 해시와 PC 검사 결과표 14개가 검증안과 일치했다. [검사 결과](README.md)에는 정상 실행과 오류 주입 결과를 구분해 기록했다. 실물에서 5초·47회·전환 2/2와 실제 정지를 확인하는 단계는 남아 있다.
