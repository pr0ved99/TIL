# DV1 · 출력 종료 회신을 먼저 보내는 이유

2026-12-31 · [ROS 2 우회전 3차 원본과 분석](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_03/README.md) · [수정한 STM32 소스](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1176-L1190) · [분할 수신 검사](../track_183/test_drive_off_order.py)

**STM32가 이미 PWM을 끈 뒤, ESP32에 종료 사유를 먼저 알린다.** 수신 중인 속도 명령이 끝나기를 기다리다 정기 상태 보고가 앞서는 경우를 고쳤다. STM32 소스에 반영했다. 아래 코드를 다시 입력할 필요는 없다. ESP32와 PC 주행 코드는 그대로다.

## 무엇이 문제였나

카펫 우회전 3차에서 STM32는 2,000 ms에 출력을 껐다. 사용자도 우회전과 양쪽 정지를 확인했다. 그런데 ESP32에는 아래 순서로 도착했다. 시간은 모두 ESP32의 수신 시계다.

| 도착 시각 | 받은 정보 | ESP32가 할 수 있었던 판단 |
|---:|---|---|
| 19,629 ms | 정기 상태 보고 `TEL`에 `DISARMED`, PWM 0/0, 속도 +514/−445 CPS | 아직 주행 중인데 승인이 사라졌다. `link_inputs`로 취소한다. |
| 19,639 ms | 출력 차단 회신 `OUTPUT_OFF · TIME_LIMIT` | 설정 시간에 도달한 이유를 알 수 있지만 이미 취소한 상태다. |
| 20,037 ms | 정지 회신 `STOPPED · TIME_LIMIT` | 정지 기록은 남는다. 취소된 세션을 정상 반납으로 바꾸지는 않는다. |

첫 TEL의 엔코더 표본은 출력 종료보다 2 ms 앞서 읽었다. PWM을 끈 순간에 속도까지 0일 필요는 없다. [ESP32의 주행 검사](../../esp32_wifi_link/main/bench/drive_exchange.inc#L62-L94)는 종료 사유를 알기 전까지 예상 밖의 승인 해제를 감시한다. 종료 회신을 먼저 받으면 [정지 확인](../../esp32_wifi_link/main/bench/drive_exchange.inc#L30-L60)으로 넘어가 속도가 0이 되는 과정을 관측한다.

**실물에서 확인한 것은 수신 순서와 10 ms 차이다.** PC에서는 마지막 속도 명령 `SET`이 두 조각으로 들어오면 같은 순서가 발생했다. 당시 STM32 수신 버퍼 내용은 기록되지 않았다.

## 변경 1 · 송신 가능 여부를 검사하는 함수 선언

**기존 코드**　수정 전 `6580d83a` 기준 369행이다.

~~~c
static bool dv_feedback_pending(void);
~~~

**변경 이유**　기존 함수는 회신이 남아 있는지만 알려 준다. 이번에는 전송할 수 있는 상태인지도 검사해야 한다. 기존 [dv_feedback_pending 함수](https://github.com/pr0ved99/TIL/blob/05c5c1449e8e9dedfc06f0abc37aebbb9a5ad3bb/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L30-L33)는 다른 제어 조건에도 쓰이므로 의미를 유지했다.

- **역할**　`dv_feedback_ready()`가 현재 회신을 보낼 차례인지 판정한다.
- **연결**　위쪽의 `uart_tx_poll()`에서 아래쪽 함수 정의를 참조할 수 있게 미리 선언한다.
- **변경**　송신부가 호출할 함수의 선언을 교체한다. 기존 함수 정의는 `drive_runtime.inc`에 남는다.
- **교체 범위**　[기존 369~369행](https://github.com/pr0ved99/TIL/blob/6580d83a0f94ddfca56ffc4be8c8bcd60ace4ec2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L369-L369)만 아래 한 줄로 교체했다. 위의 `#if`와 아래의 `dv_prepare_feedback` 선언은 유지한다.

~~~c
static bool dv_feedback_ready(void);
~~~

## 변경 2 · uart_tx_poll의 전송 순서

**기존 코드**　수정 전 596~600행이다.

~~~c
    else if (dv_feedback_pending() && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dv_prepare_feedback((char *)s_tx_frame, sizeof s_tx_frame);
        if (!length) return;
        dv_selected = true;
    }
~~~

**변경 이유**　기존 조건은 조립 중인 줄이나 읽지 않은 바이트가 하나라도 있으면 모든 DV1 회신을 보류했다. 뒤에 있는 [TEL 송신 분기](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L565-L573)는 이 제약이 없어 먼저 선택될 수 있었다.

- **역할**　`uart_tx_poll()`은 이전 전송 완료와 오류를 확인한 뒤 USART1로 내보낼 프레임 하나를 고른다.
- **연결**　[메인 루프의 UART 처리](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1641-L1680)가 수신 처리 전후에 호출한다. 선택된 DV1 회신은 `dv_prepare_feedback()`이 만들고 HAL 송신 시작 결과를 `dv_finish_feedback()`이 기록한다.
- **변경**　분기 조건만 새 함수로 바꿨다. 이미 송신 중인 프레임은 끝까지 보내며, [기존 응답 대기열](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L544-L549)의 우선순위도 유지한다.
- **교체 범위**　[기존 596~600행](https://github.com/pr0ved99/TIL/blob/6580d83a0f94ddfca56ffc4be8c8bcd60ace4ec2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L596-L600)이다. 앞쪽 응답 처리와 아래의 `#endif`는 유지한다.

~~~c
    else if (dv_feedback_ready()) {
        length = dv_prepare_feedback((char *)s_tx_frame, sizeof s_tx_frame);
        if (!length) return;
        dv_selected = true;
    }
~~~

## 변경 3 · dv_feedback_ready의 판단 기준

**기존 코드**　수정 전 2314행이다. 이 줄 아래에 바로 `#else`가 있었다.

~~~c
#include "air48.inc"
~~~

**변경 이유**　[주행 종료 처리](https://github.com/pr0ved99/TIL/blob/05c5c1449e8e9dedfc06f0abc37aebbb9a5ad3bb/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L40-L69)는 양쪽 출력을 먼저 끄고 [dv_off](https://github.com/pr0ved99/TIL/blob/05c5c1449e8e9dedfc06f0abc37aebbb9a5ad3bb/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L83-L103)를 호출한다. 이때 새 속도 목표를 받는 상태가 끝나고 종료 사유가 정해진다. 뒤늦게 완성된 [SET은 종료된 주행에 적용되지 않는다](https://github.com/pr0ved99/TIL/blob/05c5c1449e8e9dedfc06f0abc37aebbb9a5ad3bb/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L335-L350). 반면 [일시 정지용 0 목표](https://github.com/pr0ved99/TIL/blob/05c5c1449e8e9dedfc06f0abc37aebbb9a5ad3bb/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/drive_runtime.inc#L261-L283)도 `OUTPUT_OFF`를 쓸 수 있으므로 상태 이름 하나로 판단하면 안 된다.

- **역할**　`dv_feedback_ready()`는 송신 가능 여부만 반환한다. 출력, 수신 버퍼, 회신 순번은 바꾸지 않는다.
- **연결**　`air48.inc`가 포함하는 `drive_runtime.inc`에서 `dv`와 기존 판정 함수를 정의한다. 이 정의가 보이는 위치에 새 함수를 두고 변경 2에서 호출한다.
- **변경**　종료 중이고 출력이 꺼졌으며 종료 사유가 확정된 회신만 수신 줄 완성을 기다리지 않는다. 직접 응답 `A`와 후속 알림 `E` 모두 같은 기준을 쓴다.
- **교체 범위**　[기존 2314행](https://github.com/pr0ved99/TIL/blob/6580d83a0f94ddfca56ffc4be8c8bcd60ace4ec2/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2314)을 [현재 소스 1176~1190행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1176-L1190)으로 교체했다. 첫 줄의 include는 한 번만 남기고 기존 `#else`는 유지한다.

~~~c
#include "air48.inc"

#if TMR_TRACK183_ENABLED
static bool dv_feedback_ready(void)
{
    if (!dv_feedback_pending()) return false;

    /* Once output is off, a partial SET cannot change the terminal report.
     * Send it before the DISARMED TEL. A zero target alone is not terminal. */
    if (dv.ending && dv.reply.report.state == DRIVE_REPLY_OUTPUT_OFF &&
        dv.reply.report.end_reason != DRIVE_END_NONE) return true;

    return !s_line_len && !ring_buffer_available(&s_rx_rb);
}
#endif
~~~

| 수정본 행 | 조건과 결과 |
|---|---|
| 2316~2318 | TRK183 구성에서만 함수를 정의한다. |
| 2319 | 대기 중인 회신이 없으면 보낼 것이 없다. 이미 송신한 종료 사유를 다시 내보내지 않는다. |
| 2321~2322 | 종료와 일시 정지를 구분하는 이유를 설명한다. |
| 2323 | `dv.ending`은 세션 종료 중임을 뜻한다. 이번 회신이 `OUTPUT_OFF`여야 한다. |
| 2324 | 종료 사유가 `NONE`이 아니면 지금 보낼 수 있다. |
| 2326 | 나머지 회신은 조립 중인 줄도 없고 수신 큐도 비어야 한다. |
| 2327~2328 | 함수와 TRK183 전용 구간을 닫는다. |

## 검증 범위

PC 검사 632건이 통과했다. TRK183·MAN181과 USB·Wi-Fi 모니터 536건, ROS 2 로컬 통신·조작창 등 96건이다. 첫 실행에서 건너뛴 `test_dv1_stamped_source`는 ROS 2 Jazzy 환경에서 별도로 통과했다. 공통 헤더와 제어권, ESP32 호스트 검사는 ASan·UBSan으로도 확인했다. 사용자가 STM32 빌드·Run을 마쳤다. [STM32 빌드·Run 후 통신 확인](../../../assets/logs/sensor_design/2026-12-31_common_drive/off_order_idle/README.md)에서 새 ELF의 종료 분기와 ESP32 재기동 뒤 MATCH 205건을 확인했다.

**[실물 4차](../../../assets/logs/sensor_design/2026-12-31_common_drive/ros2_turn_04/README.md)**　ESP32가 OUTPUT_OFF를 첫 DISARMED보다 122 ms 먼저 받았다. 무선 기록에 STOPPED와 정지 표본 두 건이 남았다. 마지막 속도 요청 거절로 PC가 일찍 수신을 끝내 LINK_OK는 확인하지 못했다. 이후 [PC 수신 처리](../../../05_ROS2_Integration/bench/nav2_first_goal/ros2_drive.md)를 별도로 수정했다.

- **실행 순서**　[PC 모의 주행](../track_183/test_drive_off_order.py)에서 브라우저와 ROS 2 각각 마지막 SET의 1·4·8바이트를 종료 1 ms 전에 주고 나머지를 4 ms 뒤에 전달했다. 이전판 6건은 모두 TEL이 앞섰다. 수정판 6건은 모두 출력 2,000 ms, OUTPUT_OFF → DISARMED TEL, STOPPED·TIME_LIMIT, 100 ms 간격의 정지 표본 두 건과 LINK_OK를 확인했다.
- **대기열**　[호스트 송신 선택 검사](../track_183/k1_priority_host.c#L101-L133)는 미완성 줄과 미처 읽지 않은 바이트, 일시 정지와 종료, A와 E를 조합한 8가지 경우를 비교한다. 기존 응답이 먼저 나가고, 수신 내용이 남아 있고, 회신과 TEL이 한 번씩 나가는지 검사했다.
- **보호 유지**　목표 유효시간 200 ms, PWM 적용 기한 20 ms, 송신 감시, 전압과 비상정지, 정지 확인 기준은 변경하지 않았다. 이미 다른 순서로 도착한 두 메시지를 ESP32가 정상으로 간주하도록 바꾸지 않았다.
- **실물 확인 기준**　새 설치판에서 동일한 종료 요청에 대해 ESP32가 OUTPUT_OFF를 먼저 수신하고, STOPPED와 두 정지 표본을 확인한 뒤 같은 기동에서 LINK_OK로 끝나야 한다. 이후 재기동으로 얻은 MATCH는 반납 근거로 쓰지 않는다. PC 검증만으로 실물 반납은 확인할 수 없다.

프로젝트 루트에서 실제 보드 연결 없이 실행한다.

~~~bash
python3 -B -m pytest -q -p no:cacheprovider \
    03_Firmware/tests/track_183/test_drive_off_order.py \
    03_Firmware/tests/track_183/test_k1_priority.py \
    03_Firmware/tests/track_183/test_drive_mailbox.py
~~~
