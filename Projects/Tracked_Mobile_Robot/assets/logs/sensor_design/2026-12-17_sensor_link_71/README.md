# SENSOR-LINK-71 · 전진 OFF가 1초 전에 끝난 이유

**수정 후 결과** · [전진 그래프 PDF](after_fix/speed_comparison_ko.pdf) · [실물 비교와 후진 기록](after_fix/README.md)

사용자가 아래 변경을 반영하고 STM32에 다운로드했다. 전진 OFF·P·PI와 후진 OFF 각각 7회·2/2 완료를 확인했다. 후진은 첫 시도에서 오른쪽이 멎어 출발을 더 확인해야 한다. 아래는 수정 전 두 시험과 당시 PC 검증 기록이다.

## 수정 전 실물 기록

2026-12-17 · 궤도를 띄우고 좌우 목표 300 CPS, 속도 보정 OFF, 출발 7%로 설정했다. 정상 구동 시간은 출발을 포함해 약 1초다. 이번 두 번의 결과는 모두 중단 후 정지 확인이다. 양쪽 300 CPS 유지나 P·PI와의 비교는 아직 평가할 수 없다.

| 실물 | 근거 | 판단 |
|---|---|---|
| 첫 시도 | [상태 보고](start_samples.csv) · [원본](forward_off.jsonl.gz) · [판정](forward_off_trace.json) | 양쪽 7%를 보낸 다섯 번째 보고까지 왼쪽 +1, 오른쪽 +4카운트. 사용자는 움찔한 뒤 멎었다고 했다. 0.5초 안에 두 번 연속으로 회전 조건을 만족하지 못해 `no_start`가 발생했다. 보고 0회. |
| 재시도 | [USB 원본](off_retry_usb.txt) · [변화량](retry_counts.csv) · [ESP32 저장 결과](off_retry_end.jsonl) · [해석](retry_trace.json) | 양쪽이 출발했고 왼쪽 +119, 오른쪽 +98카운트. ESP32가 첫 속도 보고를 받은 뒤 상태 보고 검사에서 `bad_tel`로 중단했다. 전환 1/2, 보고 1회. |

두 보드는 사용자가 70회차 펌웨어를 올렸다. [ESP32 화면](after_esp_145549.page.json) 27,591바이트가 빌드와 일치했다. 첫 시도와 재시도 사이 사용자가 직접 한 다른 구동은 제외했다. 재시도에서 [별도 Wi-Fi 기록기](next_screen.jsonl.txt)는 연결 두 자리가 사용 중이어서 열지 않았다. USB에서 카운트가 변한 첫 표본과 마지막 표본은 STM32 시각 377410, 377911 ms다. 차이 501 ms는 표본 간격이며 실제 PWM 인가 시간을 정확히 재지는 못했다.

ESP32가 정지 명령을 쓴 뒤 21 ms에 응답을 받았고 62 ms에 양쪽 PWM 0, 262 ms와 362 ms에 속도 0과 누적값 불변을 확인했다. 정지 판정 기한을 넘겨서 생긴 오류로 볼 근거는 없다. 사용자가 양쪽 정지·S0 잠금·S1 OFF·USB 유지를 보고했고, 이후 상태 33건이 모두 비상정지·출력과 속도 0이었다.

## PC에서 확인한 시각 중복

[실제 코드의 판정](../../../../03_Firmware/esp32_wifi_link/main/wifi_link_main.c#L4240)에서 `bad_tel`은 시간 순서, 유효성, 이동 명령, 출력 및 속도 대조 실패에 공통으로 쓰인다. 실물의 중단 직전 두 상태 보고 원문은 확보하지 못했다. 아래는 [PC 재현 예시](timing_example.txt)다.

1. STM32가 정기 보고를 만들 때 시계가 2700 ms가 됐다. 아직 양쪽 출력은 7.0%다.
2. 다음 루프에서 엔코더를 읽고 양쪽을 6.8%로 바꿨다. OFF에서도 출발 뒤에는 목표 속도에 맞는 기본 출력을 쓴다. 아직 시계는 2700 ms다.
3. 출력 변경 직후 상태를 다시 보냈다. ESP32는 전후 보고 사이 경과 시간이 0이어서 중단했다. 같은 화면 결과가 나왔다.

[검사 코드](check_bad_tel.py)는 가상 시계만 바꿔 출력 변경 직전의 1 ms 경계를 재현한다. 전송 내용이나 ESP32 판정을 조작하지 않았다. [결과표](timing_cases.csv)에서 OFF·P·PI × 전진·후진 × 7회 갱신 위치로 구성한 42건 모두 기존판에서 중단됐고 아래 수정안에서는 42건 모두 통과했다. 시각 중복을 만들지 않은 대조군은 양쪽 모두 6건씩 통과했다. 70회차의 정상·재시작·고장·출력 변화·시각 검사 결과표 5개도 그대로 재현했다.

## STM32 한 파일에서 수정할 곳 세 군데

[Core/Src/uart_mvp_protocol.c](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) · PC 임시 복사본만 검증했다. 실물 소스에는 아직 반영하지 않았다.

**1.** [454행 send_tel](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L454)에서 함수 시작부터 `motor_output_get_applied();`까지 아래처럼 쓴다. 보고에 찍은 시각을 기준으로 다음 보고 시각을 계산한다.

```c
static void send_tel(void){
    uint32_t now_ms = HAL_GetTick();
    s_last_tel_ms = now_ms;
    motor_output_applied_t applied =
        motor_output_get_applied();
```

**2.** [1091행 report69](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1091)에서 `++reports69;` 다음의 주석과 `s_last_tel_ms = now - TEL_PERIOD_MS;`를 아래로 바꾼다. 같은 시각에 이미 보고했을 때만 다음 1 ms부터 새 보고를 보낼 수 있게 한다.

```c
    /* If a periodic TEL already used this tick, schedule the new snapshot
     * for the next tick. Never delay the control loop or invent a timestamp. */
    const uint32_t defer_ms = (s_last_tel_ms == now) ? 1U : 0U;
    s_last_tel_ms = now - TEL_PERIOD_MS + defer_ms;
```

**3.** [1958행 uart_mvp_process](../../../../03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1958) 끝의 주기 검사부터 `uart_tx_poll();`까지 아래처럼 쓴다. 시각 기록은 1번에서 한 번만 한다.

```c
    if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){
        send_tel();
    }
    uart_tx_poll();
```

루프를 멈추는 지연을 넣지 않는다. 모터 출력·정지 명령·ESP32의 검사 기준은 유지한다. 다음 루프가 늦어지면 보고도 늦을 수 있다. 이번 변경은 첫 시험의 미출발을 해결하지 않는다.

이 폴더에서 `python3 -B check_start.py`, `python3 -B check_retry.py`, `python3 -B check_bad_tel.py` 순으로 재현한다. 실제 수정 후에는 사용자 빌드와 설치를 거쳐 같은 조건의 OFF가 2/2로 끝나고 정지 확인이 표시되는지, 출력 전환 전후 보고의 시각이 증가하는지 대조한다. 이후 P·PI를 비교한다.
