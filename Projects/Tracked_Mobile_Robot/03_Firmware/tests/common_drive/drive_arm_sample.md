# DV1 · 시작 승인 직후 첫 상태 보고에 새 엔코더 표본 싣기

2026-12-31 · [실물 1차와 원본](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_01/README.md) · [수정한 STM32 함수](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1641-L1680) · [이전판 비교](replay_arm_edge_before.py) · [수정판 검사](../track_183/test_drive_arm_edge.py)

**STM32 소스 반영과 PC 검사를 마쳤다.** 새로 승인된 주행의 첫 상태 보고가 엔코더를 읽는 시점과 겹칠 때만 보고를 잠깐 미룬다. 브라우저 PI와 ROS 2는 같은 DV1 경로를 쓴다. ESP32, 제어권 검사, PI 계산과 보호 기한은 그대로다. [STM32 Debug 빌드와 Run 후 통신](../../../assets/logs/sensor_design/2026-12-31_common_drive/arm_sample_idle/README.md)을 확인했다. [실물 2차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_02/README.md)에서 PC가 첫 속도 요청 전에 취소했다. [실물 3차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_03/README.md)에서 첫 ARMED 표식과 승인 순번, 첫 SET 접수 및 이후 적용을 확인했다. 1차와 똑같은 시점에 첫 표본을 보류했는지는 알 수 없다.

## 왜 출발 전에 멈췄나

승인 시점을 기준으로 앞뒤 5 ms를 보면 된다. 표에서 시각은 모두 STM32 기준이다.

| 시각 | 발생한 일 | 데이터 의미 |
|---:|---|---|
| 25,929 ms | 엔코더를 읽었다. | 아직 이번 주행을 승인하기 전의 표본이다. |
| 25,932 ms | 주행 시작 요청인 BEGIN을 수락했다. | 보드 상태가 ARMED로 바뀌었다. 이 시각은 TEL의 시각에서 명령 나이 2 ms를 뺀 값이다. |
| 25,934 ms | 100 ms마다 보내는 상태 보고 TEL의 차례가 왔다. | 이전 코드는 현재 ARMED 상태와 5 ms 전 엔코더 표본을 한 줄에 담았다. |

[엔코더 카운트는 5 ms 간격으로 갱신](../../stm32_uart_mvp/Core/Src/main.c#L316-L341)하며 [해당 시점의 승인 번호를 보관한다](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1461-L1468). [dv_open](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L181-L199)은 승인 번호를 기준 순번 + 1로 설정한다. 이미 읽은 표본에는 과거의 상태가 남는다.

ESP32는 [ARMED와 승인 번호의 일치](../../esp32_wifi_link/main/bench/bench_owner.inc#L95-L115)를 확인한다. PC 재현에서는 불일치가 발생하자 [drive_exchange_locked](../../esp32_wifi_link/main/bench/drive_exchange.inc#L85-L94)가 `link_inputs`로 제어권을 닫고 취소를 보냈다. 이어서 [drive_set_locked](../../esp32_wifi_link/main/bench/drive_input.inc#L34-L46)가 첫 속도 요청을 `owner`로 거절했다.

실물 기록에서 ESP32는 시작 승인 회신 33 ms 뒤 ARMED 보고를 받았고, 그 3 ms 뒤에 첫 요청을 거절했다. STM32에는 `cancel`과 접수·적용 0/0이 남았다. 이때의 승인 표식과 내부 `link_inputs`는 실물 압축 기록에 없으므로 PC 재현에 근거한 해석이다. 이전의 `TARGET_EXPIRED`와 달리 이번 종료는 속도 명령이 STM32에 전달되기 전이다.

## 함수별 변경 1곳

### uart_mvp_process · [uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1663-L1678)

**기존 코드**　`744dc870` 기준 2801~2810행. TRK183도 마지막 `#else`를 사용해서 주기만 되면 바로 보고했다.

~~~c
    if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){
#if TMR_DUTY_BENCH_ENABLED
        if (!speed.waiting_keep) {
            bool paired = speed.tracking && speed.loop.result.status == SPEED_LOOP_COMPUTED;
            send_tel(paired ? speed.window_sample : s_encoder_sample);
        }
#else
        send_tel(s_encoder_sample);
#endif
    }
~~~

**변경 이유**　승인 전에 읽은 값에 새 승인 번호를 덧붙이면 표본의 출처가 잘못된다. 반대로 ESP32에서 승인 번호 검사를 생략하면 다른 세션의 표본을 걸러낼 수 없다. STM32가 새 번호를 가진 표본을 실제로 읽은 뒤 그 값을 보고하도록 바꿨다.

**역할**　`uart_mvp_process()`는 수신 바이트와 명령을 처리하고, 주행 상태를 확인하며, 정기 보고와 송신 작업을 진행한다.

**연결**　[메인 루프](../../stm32_uart_mvp/Core/Src/main.c#L1572-L1585)가 엔코더 갱신과 비상정지 확인 뒤 호출한다. [send_tel](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L682-L722)이 보고를 만들고 ESP32가 이를 읽는다.

**변경**　DV1이 활성화돼 있고 첫 승인 표본을 기다리는 동안만 `send_tel` 호출을 보류한다. 블로킹 대기나 함수 조기 종료 없이 마지막 `uart_tx_poll()`까지 실행한다.

**교체 범위**　기존 2801~2810행 전체를 아래 [현재 소스 1663~1678행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1663-L1678)으로 교체했다. 위쪽 지연 회신 처리와 아래쪽 `uart_tx_poll();`은 유지한다. 소스에 이미 적용됐다.

~~~c
    if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){
#if TMR_DUTY_BENCH_ENABLED
        if (!speed.waiting_keep) {
            bool paired = speed.tracking && speed.loop.result.status == SPEED_LOOP_COMPUTED;
            send_tel(paired ? speed.window_sample : s_encoder_sample);
        }
#elif TMR_TRACK183_ENABLED
        /* BEGIN can fall between encoder reads. Keep TEL due until the first
         * post-ARM sample. Both TX polls still enforce the 20 ms ARM guard. */
        if (!dv.active || air48.phase != A48_ARM || s_encoder_sample.arm_valid) {
            send_tel(s_encoder_sample);
        }
#else
        send_tel(s_encoder_sample);
#endif
    }
~~~

### 추가된 줄 읽기

| 수정본 행 | 뜻 |
|---|---|
| 2821 | TRK183 구성에서만 이 분기를 컴파일한다. 다른 구성의 기존 보고 경로는 유지한다. |
| 2822 | 주석 첫 줄은 두 번의 표본 채취 사이에 BEGIN이 올 수 있음을 설명한다. |
| 2823 | 주석 둘째 줄은 다음 표본까지도 송신 처리와 20 ms 검사가 계속됨을 설명한다. |
| 2824 | 세 조건 중 하나라도 참이면 보고한다. DV1이 비활성이거나, 첫 승인 단계가 끝났거나, 승인된 표본을 이미 받았을 때다. 세 조건이 모두 거짓인 동안만 보고를 미룬다. |
| 2825 | 방금 읽은 표본을 그대로 전달한다. 이 호출이 실행될 때만 보고 기준 시각이 갱신되므로 보류 후 100 ms를 추가로 기다리지 않는다. |
| 2826 | 보고 조건을 닫는다. 이후에도 송신 처리는 계속된다. |

### 유지한 동작

- **표본 이상**　[첫 표본 보호](../../stm32_uart_mvp/Core/Src/drive_supervisor.inc#L189-L197)는 계속 동작한다. 승인 후 20 ms까지 새 표본이 없으면 차단한다. 유효하지 않은 표본, 잘못된 승인 번호, 비상정지와 전압 이상도 기존 경로에서 처리한다.
- **명령과 출력**　BEGIN 회신과 SET의 200 ms 유효시간, 주행 중 PI 적용 기한 20 ms는 그대로다. 두 20 ms 조건은 서로 다른 검사다. [dv_ready](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L316-L335)는 여전히 승인 번호와 정지 표본을 확인한다.
- **주기**　첫 보고는 실제 표본 갱신만큼 늦어질 수 있다. 그 보고를 만든 시각부터 다시 100 ms를 센다. K1과 자이로, 종료 회신은 기존 송신 순서를 따른다.

## PC 검증

PC 시험기는 기존에 UART를 처리할 때마다 엔코더도 함께 갱신했다. [시험기](../ground_pi_179/stm.c#L31-L37)에서 입력 앞에 `:`를 붙이면 마지막 표본과 승인 번호를 유지한 채 UART만 처리할 수 있다. 이 표시는 실제 보드에 보내는 명령에 포함되지 않는다.

| 비교 | 결과 |
|---|---|
| 이전판 4건 | 브라우저와 ROS 2 모두 승인 전 표본을 보내면 `link_inputs → owner → cancel`을 재현했다. 같은 시각에 승인 후 표본을 보내면 SET이 통과했다. |
| 수정판 첫 보고 8건 | 두 경로에서 승인 2·3·7·19 ms 후 표본을 받았다. 새 표본이 있는 첫 차례에만 ARMED를 보고했고 그다음 보고는 100 ms 후였다. 첫 SET을 STM32가 접수했다. |
| 수정판 차단 5건 | 비상정지·취소·잘못된 엔코더 표본·전압 이상과 승인 후 20 ms까지 표본이 없는 경우를 확인했다. 모두 출력 0이었다. |
| 수정판 ROS 2 모의 주행 1건 | ESP32가 첫 SET을 받은 뒤 새 TEL이 도착하는 순서에서도 좌 전진·우 후진을 2,000 ms 모의 출력했다. 18% 상한, TIME_LIMIT·STOPPED·LINK_OK와 정지 표본 두 개를 확인했다. |

프로젝트 루트에서 다음 두 검사를 재실행할 수 있다. 첫 파일은 Git `744dc870`의 STM32 코드 세 파일을 임시 폴더에서만 사용한다.

~~~bash
python3 -B -m pytest -p no:cacheprovider -q \
    03_Firmware/tests/common_drive/replay_arm_edge_before.py \
    03_Firmware/tests/track_183/test_drive_arm_edge.py
~~~

추가 PC 검사로 기존 주행 및 USB 모니터 776건, Wi-Fi 모니터 66건, 로컬 ROS 2와 가상 창 70건이 통과했다. PC 검사는 실물의 지연이나 구동을 보증하지 않는다. 실물 3차에서 우회전·정지와 TIME_LIMIT·STOPPED까지 확인했다. 종료 시점에 ESP32가 먼저 받은 DISARMED 상태를 주행 중 이상으로 처리해 정상 반납은 실패했다.
