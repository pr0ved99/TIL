# SENSOR-LINK 139 · 전진 400 CPS에서 누적 보정 한도 조정

**STM32 한 곳이야. 이미 입력한 코드가 아래와 같다면 다시 교체할 필요 없어.** [138회차 카펫 실측](../../../assets/logs/sensor_design/2026-12-20_sensor_link_138/README.md)에서 후반 360개 중 232개가 누적 보정 상한에 닿았어. 이번에는 느릴 때 누적해 둘 수 있는 보정량을 조금 늘려 보는 거야.

## 1. STM32 · [`stm32_uart_mvp/Core/Src/speed_controller.c`](../../stm32_uart_mvp/Core/Src/speed_controller.c)

### [226~229행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L226) 교체 · 1-1 `apply_pi_targets()`

- **역할**　왼쪽과 오른쪽의 목표 속도에서 각 엔코더가 읽은 속도를 빼. 그 차이로 현재 보정량(P)과 누적 보정량(I)을 계산하고, 기본 출력에 둘을 더해 각 궤도의 PWM을 정해.
- **연결**　[`update_speed_control()`](../../stm32_uart_mvp/Core/Src/speed_controller.c#L257)이 속도 표본을 확인하면 [`apply_common_target()`](../../stm32_uart_mvp/Core/Src/speed_controller.c#L250)이 양쪽 목표와 측정값을 [`apply_pi_targets()`](../../stm32_uart_mvp/Core/Src/speed_controller.c#L194)에 넘겨. 계산한 좌우 PWM은 [`preview_poll()`](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1635)이 [`apply_motor_output()`](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1406)에 전달해.
- **변경**　이번 오차를 더한 누적값 `candidate_i`가 얼마까지 커질 수 있는지 정하는 부분이야. 일반 PI에서 양쪽 **목표**가 모두 전진 400 CPS일 때만 상한을 +10‰에서 +12‰로 늘려. 공통 상수 `I_LIMIT`를 바꾸면 감속할 때의 하한과 다른 속도까지 바뀌기 때문에 이 블록에서 상한만 따로 정해.
- **교체 범위**　수정 전 `int64_t integral = ctl->integral[i];`부터 `if (candidate_i < -I_LIMIT) candidate_i = -I_LIMIT;`까지 양 끝을 포함한 네 줄이야. 위의 `if (base_plus_p < SCALE / 2)` 검사와 아래의 `/* Freeze outward integration ... */` 주석부터는 남겨 둬. 교체 후에는 226~233행이 돼.

```c
        int64_t integral = ctl->integral[i];
        int64_t candidate_i = integral + KI_MILLI * error_cps * elapsed_ms;
        /* Extra positive trim only for common forward PI at 400 CPS. */
        const int32_t upper_i_limit =
            (ctl->mode == SPEED_MODE_PI && goal_cps == 400 && right_goal_cps == goal_cps)
                ? 12 * SCALE : I_LIMIT;
        if (candidate_i > upper_i_limit) candidate_i = upper_i_limit;
        if (candidate_i < -I_LIMIT) candidate_i = -I_LIMIT;
```

**계산 예시**　왼쪽 목표가 400 CPS이고 실제로는 350 CPS라면 50 CPS가 부족해. 지난번에 +10‰를 쌓아 뒀고 이번 계산까지 100 ms가 지났다면 +1‰를 더해 `candidate_i`가 +11‰가 돼. 기존에는 +10‰에서 잘렸고, 이번에는 +11‰가 남아. 이때 왼쪽 PWM은 반올림 후 94‰에서 95‰로 바뀌어. 오른쪽은 자기 측정값으로 따로 계산해.

## 2. 그대로 두는 부분

- `SCALE`은 1‰를 정수 1,000,000으로 표현하는 단위야. Ki는 오차를 쌓는 속도를 정하고, 이번에 추가한 `upper_i_limit`은 쌓을 수 있는 최대량을 정해. Kp와 Ki, 하한 −10‰는 그대로야.
- 출발 출력은 90‰, 최종 상한은 100‰(10%)야. 바로 아래의 포화 방지 코드는 출력이 상한에 닿을 때 그 방향으로 더 쌓지 않게 해. 반대로 속도가 너무 빠르면 쌓인 값을 줄일 수 있어.
- 장소는 기록용이야. 공중·대리석·카펫 모두 같은 조건을 적용해. 다른 목표 속도, 좌우 독립 제어, ROOM 제어는 기존 한도를 써. ESP32와 `ground_pi.def`는 그대로 둬.
- 명령 시간이 만료되거나 한쪽 회전이 끊기면 `update_speed_control()`에서 `reset_speed_control()`을 통해 양쪽 누적값과 출력을 0으로 돌려. 정상 종료 때는 [`enter_final_rest()`](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1238)가 제어 상태를 초기화해.

## 3. 검사 결과

[PC 검사 결과 발췌](results.txt) · [검사 코드](check139.py) · [경계 조건 검사](limits.c)

교체 전 소스는 새 상한 검사에서 예상대로 실패했어. 위 블록을 넣은 임시 사본과 네가 입력한 저장본은 모두 아래 검사를 통과했어. 최종 저장본은 들여쓰기를 포함해 교체 블록을 적용한 소스와 일치해.

| PC에서 확인한 내용 | 결과 |
|---|---|
| 저장된 17건의 엔코더 속도를 다시 입력 | 138회차 +12‰ 후보와 좌우 PWM 799쌍 일치 |
| 다른 모드·목표의 제어 기록과 ROOM 목표 | 8,460개와 5,001개가 각각 기존과 일치 |
| 좌우 독립 누적, 출력 한도에서 누적 억제, 감속 시 누적 감소 | 통과 |
| 400 CPS·5초·2,100카운트 조건의 정상 진행 | 보정 47회 완료 |
| 명령 만료·회전 소실·출력 불일치·허가 해제·표본 오류 | 양쪽 0 반환과 누적 초기화 확인 |

결과 파일의 `ABORTED`는 각 중단 조건을 의도적으로 넣은 경우야. 예상한 사유로 멈춰야 해당 검사가 통과해.

이 폴더에서 `python3 -B check139.py --guide`는 안내서의 교체 블록을 임시 사본에 적용해. `python3 -B check139.py`는 실제 저장한 소스를 검사해.

사용자가 [STM32 새 빌드](build.json)를 다운로드한 다음 카펫에서 400 CPS·5초 시험을 세 번 진행했어. 실행 파일의 `apply_pi_targets()`에서 일반 PI 모드, 전진 400 CPS, 좌우 목표 일치 조건과 두 상한을 확인했어. 기기에 설치된 바이너리를 직접 읽지는 않았어.
