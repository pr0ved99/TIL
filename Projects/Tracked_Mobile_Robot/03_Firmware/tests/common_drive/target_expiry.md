# DV1 · 목표 만료 때 종료 사유를 먼저 보내는 수정안

**PC 복사본에서만 검증했다.** 두 보드의 프로젝트 소스와 설치판에는 적용하지 않았다. 이 수정은 목표가 끊긴 이유와 정지 확인을 화면까지 전달한다. 네 번째 목표의 전송 지연이나 유실을 해결하지는 않는다.

## 현재 순서

1. [송신 스케줄러](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L530-L601)가 `link44_poll()`을 부른다. 함수 입구의 `dv_publish()`는 그때까지 만들어진 회신만 송신 대기열에 넣는다.
2. 그 뒤에 [목표 기한](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L17-L24)이 만료되면 [air48_trip()](../../stm32_uart_mvp/Core/Src/air48.inc#L40-L71)이 먼저 출력을 끄고 이전 연결 확인 상태를 지운다. [dv_off()](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L73-L93)가 `OUTPUT_OFF`와 종료 사유를 만든다.
3. 이때 회신을 아직 대기열에 넣지 않아 같은 송신 호출에서 다음 연결을 위한 `S41`이 나갈 수 있다. [ESP32의 주행 중 검사](../../esp32_wifi_link/main/bench/drive_exchange.inc#L58-L91)는 이 메시지가 들어오면 `link_inputs`로 종료한다. 뒤늦은 원래 사유는 무선 이력에 남아도 화면의 종료 결과가 바뀌지 않는다.

## 현행 코드

[air48.inc 332~336행](../../stm32_uart_mvp/Core/Src/air48.inc#L332-L336)의 `link44_poll()` 안이다.

```c
    const char *why = air48_guard(&now, true);
    if (why) {
        air48_trip(why);
        return;
    }
```

## 교체 후보 한 곳

- **역할**　`link44_poll()`은 진행 중인 주행의 허용 조건을 검사하고 위반 시 출력을 끈다. 스스로 출발시키지는 않는다.
- **연결**　`uart_tx_poll()`에서 받은 시각을 `air48_guard()`에 전달한다. `air48_trip()`이 남긴 종료 사건을 `dv_publish()`가 `dry44.pending`에 넣으면 송신 스케줄러가 새 `S41`보다 먼저 선택한다.
- **변경**　출력을 끈 직후 TRK183 구성에서만 `dv_publish()`를 한 번 더 호출한다. 새 사건이 없거나 이미 회신이 대기 중이면 그대로 돌아온다. 함수 입구의 기존 호출은 유지한다. 아직 정지 표본이 없으므로 여기에서 `STOPPED`를 만들지 않는다.
- **교체 범위**　[air48.inc 332~336행](../../stm32_uart_mvp/Core/Src/air48.inc#L332-L336)의 `const char *why`부터 `if (why)`를 닫는 중괄호까지다. 앞의 비활성 검사와 뒤의 `#if !TMR_MANUAL_ENABLED`는 유지한다.

```c
    const char *why = air48_guard(&now, true);
    if (why) {
        air48_trip(why);
#if TMR_TRACK183_ENABLED
        /* Queue the DV1 end reason before this TX poll can offer a new S41. */
        dv_publish();
#endif
        return;
    }
```

## PC 비교와 한계

[동일 조건 두 검사](../track_183/test_drive_runtime.py#L125-L151)는 목표 ±500 CPS, 기동 15%·250 ms, 상한 18%, 고정 FF 15%, Kp 0.1, Ki 0.2, 실행 2초를 쓴다. 모의 UART에 세 번만 SET을 전달하거나 계속 갱신한다. 실제 무선 지연은 주입하지 않았다.

| 입력 | 기존 코드 | 교체 후보 |
|---|---|---|
| SET 3개 뒤 갱신 중단 | PWM 0, 화면 `LINK_UNCONFIRMED · link_inputs` | PWM 0, `OUTPUT_OFF` 뒤 `STOPPED`, 화면 `LINK_ABORTED · TARGET_EXPIRED` |
| 계속 갱신 | 좌 +15%·우 −15% 기동, 2초 뒤 `TIME_LIMIT` | 같은 기동과 종료 |

기존 `test_drive_runtime.py`는 30건 통과, 표의 첫 행에서 종료 사유가 가려지는 1건은 알려진 실패로 표시했다. 복사본에서 아래 범위 322건이 모두 통과했다. 실제 적용 시 PC 검사 담당자가 알려진 실패 처리를 지우고 다시 검사한다. 브라우저의 요청 간격, 200 ms 목표 유효시간, 전압·비상정지 조건, 두 정지 표본과 제어권 반납 요건은 유지한다. 실물 확인은 남아 있다.

```sh
python3 -m pytest -q -p no:cacheprovider 03_Firmware/tests/track_183 03_Firmware/tests/manual_181 05_ROS2_Integration/bench/nav2_first_goal/test_ros2_drive.py
```
