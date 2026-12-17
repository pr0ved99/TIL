# SENSOR-LINK-81 · 유지 명령 수신과 속도 보정이 겹친 경우

> 이후 사용자가 빌드와 다운로드를 완료했다. [82회차 실측](../2026-12-17_sensor_link_82/README.md)에서 같은 오류가 두 번 재발했다. 아래는 당시 PC 검증 기록이다.

**STM32 저장본 PC 검사 완료 · 보드 빌드 전** [80회차](../2026-12-17_sensor_link_80/README.md)에서 P가 15회 보고 후 `rx_update`로 중단됐다. 이번 변경안은 다음 유지 명령의 앞부분이 예상과 맞을 때 한 번만 보정을 건너뛴다. 아래 두 곳은 이미 입력했다. ESP32와 헤더는 변경하지 않았다.

## 1. 속도 제어 상태에 두 줄 추가

[STM32 uart_mvp_protocol.c · 941행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L941)에서 `control70_t ctl;` 바로 아래, `} speed68_t;` 바로 위에 추가한다.

```c
    uint32_t waiting_keep;
    bool held;
```

`waiting_keep`는 이번에 끝까지 받아야 할 명령 번호다. 0이면 기다리는 명령이 없다. `held`는 직전 보정 기회에 출력을 유지했는지 나타낸다. 기존 시험 시작·종료 코드가 구조체를 초기화한다.

## 2. 기존 apply68 함수 한 개 교체

[같은 파일의 기존 1272~1304행](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1272)에서 `static bool apply68(`부터 함수의 마지막 `}`까지 아래 두 함수로 교체한다. 1번을 먼저 입력하면 1274~1306행이다. 바로 다음 `static bool preview_message(`는 남긴다.

```c
/* Match only the incomplete KEEP for this run. This never renews permission. */
static bool keep_prefix81(void)
{
    if (s_line_len < 2U || ring_buffer_available(&s_rx_rb) || preview.seq == UINT32_MAX)
        return false;
    char expected[56];
    int n = snprintf(expected, sizeof expected, "%c,5,%d,DUTY_KEEP,seq=%lu,arm=%lu",
                     mode70, tag69, (unsigned long)preview.seq + 1UL,
                     (unsigned long)preview.arm);
    return n > 0 && (size_t)n < sizeof expected && s_line_len <= (size_t)n &&
           !memcmp(s_line, expected, s_line_len);
}

static bool apply68(duty_trial_t next, speed68_t proposed, uint32_t now)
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
            if (now - speed.loop.window_ms > 5U ||
                (preview.seq != speed.waiting_keep && !keep_prefix81())) {
                bench_fault(DUTY_RX_UPDATE, 0U, now);
                return false;
            }
            if (preview.seq == speed.waiting_keep) proposed.waiting_keep = 0U;
        }
        const bool update = speed.tracking && proposed.tracking &&
                            proposed.loop.result.status == P67_COMPUTED;
        if (update) proposed.held = false;
        if (pending && (changed || proposed.tracking != speed.tracking)) {
            if (!update || !reports69 || mode70 == MODE70_OFF || speed.held ||
                now - proposed.loop.window_ms > 5U || !keep_prefix81()) {
                duty_reason_t reason = DUTY_RX_START;
                if (proposed.tracking != speed.tracking) reason = DUTY_RX_ATTACH;
                else if (speed.tracking) reason = DUTY_RX_UPDATE;
                bench_fault(reason, 0U, now);
                return false;
            }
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

## 동작 원리

- 예를 들어 PC 시험의 15번째에 왼쪽 6.5%, 오른쪽 7.4%를 적용했다. 16번째에 7.0%, 8.0%를 계산하던 중 다음 유지 명령이 23바이트만 들어왔다. 이때 두 출력과 PI 누적값을 그대로 둔다. 속도 표본과 실제 출력은 정상 보고하므로 ESP32가 보고를 누락한 것으로 판단하지 않는다.
- 명령을 끝까지 읽고 기존 검사에서 승인하면 다음 100 ms 주기에 새 속도로 다시 계산한다. P의 17번째 출력은 7.0%, 7.5%였다. 16번째 계산값은 폐기했다. 17번째 속도는 모의 입력이다.
- 출발, 속도 제어 진입, 첫 속도 보고 전, OFF에는 예외를 적용하지 않는다. 계산한 출력이 이미 같은 경우에는 기존 동작을 따른다. 수신 중 출력 변경이 두 주기 연속으로 필요하면 중단한다. 여러 번 연속으로 이전 출력을 유지하지 않기 위한 조건이다.
- 수신 버퍼에 아직 읽지 않은 바이트가 있거나, 처리한 부분이 2바이트 미만이거나, 앞부분이 현재 모드·목표·다음 번호·ARM으로 만들 수 있는 유지 명령과 일치하지 않으면 보류를 허용하지 않는다. 앞부분만으로 구동 허가 시간을 연장하지 않는다.
- **5 ms는 선택한 시험값**이다. 115200 baud, 8N1에서 이 형식의 유지 명령은 최장 49바이트로 전송 자체에 약 4.25 ms가 걸린다. 보정에 쓰인 엔코더 표본 시각을 기준으로 5 ms 이내에 승인을 확인해야 한다. 5 ms를 넘기면 다음 검사에서 중단한다. 별도의 대기 루프가 없고 하드웨어 응답 시간 보장은 없다.
- 취소·비상정지·명령 만료·시험 종료는 기존 경로로 처리한다. 보정 보류 중에는 직전 출력이 다음 보정까지 유지되므로 감속 보정도 한 주기 늦어질 수 있다. 시험 시간은 5초, 출력 상한은 100‰다.

## PC 검증과 한계

|확인한 항목|결과|
|---|---|
|[80회차 조건 재생](replay81.csv)|기존 P가 중단했던 8건에서 보정 1회 보류 후 47회 완료. 26가지 입력·시점 조합을 OFF·P·PI에 적용한 78건 모두 2/2·최종 출력 0.|
|[방향·목표·적분·시간 경계](limits81.csv)|추가 14건. 전후진 목표를 바꿔도 보류 시 직전 PWM과 적분값이 유지됐다. 표본 후 5 ms에 완성되는 유지 명령도 확인했다.|
|[중단·거절](faults81.csv)|26건 모두 최종 출력 0. 3,198 ms에서 보류 후 명령이 끊긴 경우 3,204 ms에 중단했다. 수신 중 3,199 ms에 취소·비상정지·UART 오류·명령 만료를 각각 넣었을 때 같은 모의 시각에 출력이 0이 됐다.|
|[기존 79회차 검사](../2026-12-17_sensor_link_79/installed/)|1,781건의 9개 결과표를 원본과 바이트 단위로 비교했다. [기존 키 해제](release.csv), [첫 변경 겹침](wire.csv), [시간 조합](alignment.csv)도 포함한다.|

웹 키 해제 모의시험은 요청 3,200 ms, 해제 송신 3,202 ms, PWM 0은 3,203 ms였다. 비상정지 주입 2건은 모의 PWM이 0이 된 뒤 화면이 `UNCONFIRMED`로 끝났다. 직접 취소 바이트를 주입한 2건은 `speed_tag`로 끝났다. 마지막 두 경우의 화면 사유를 정상 완료로 집계하지 않는다.

[검사 코드](../../../../03_Firmware/tests/speed_guard_77/check81.py)는 임시 폴더에서 PC용으로 실행했다. 원래 로봇에서 들어오던 명령의 정체는 아직 모른다. 47회는 속도 보고 횟수이고, 보류 여부는 이번 PC 검사에 별도로 기록했다. 실물의 기존 화면은 보류 횟수를 따로 보여 주지 않는다. 실제 보드 빌드·플래시·실측은 남아 있다.

[사용자 저장본](installed/expected.json)은 [검증안](expected.json)과 비교해 `apply68()` 뒤에 빈 줄 한 줄만 추가됐다. 검사기는 비교할 때 이 빈 줄만 허용한다. 실제 저장본 그대로 PC에서 검사한 [12개 결과표](installed/)가 1,899건 모두 원래 결과와 일치했다. 다음은 CubeIDE에서 STM32만 빌드하는 일이다.

프로젝트 루트에서 저장본을 다시 검사하려면 `python3 -B 03_Firmware/tests/speed_guard_77/check81.py --installed`를 실행한다.
