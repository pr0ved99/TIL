# SENSOR-LINK 139 · 400 CPS 직진 PI의 누적 보정 한도

**STM32의 [speed_controller.c](../../stm32_uart_mvp/Core/Src/speed_controller.c#L226) 한 곳만 교체한다.** 양쪽 목표가 모두 전진 400 CPS인 일반 PI에서 느릴 때 더할 수 있는 누적 보정의 최대치를 +10‰에서 +12‰로 늘린다. 최종 PWM은 여전히 100‰(10%) 이하다.

## 1. 수정할 함수가 하는 일

[주행 판단 함수](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1255)에서 [속도 제어기](../../stm32_uart_mvp/Core/Src/speed_controller.c#L194)로 다음 순서로 넘어간다.

| 함수 | 맡은 일 |
|---|---|
| `predict_trial_state()` | 양쪽이 출발했는지 확인하고 속도 제어를 시작한다. 시험 시간과 카운트 한도도 확인한다. |
| `update_speed_control()` → `speed_loop_update()` | 명령 유효 시간, 실제 출력, 엔코더 방향과 갱신 상태를 검사한다. 새 속도를 계산할 때까지 기존 명령을 유지한다. |
| `apply_common_target()` | 양쪽에 같은 목표를 전달한다. 실제 속도와 누적값은 좌우가 서로 다를 수 있다. |
| **`apply_pi_targets()`** | 좌우 각각 기본 출력에 현재 오차 보정(P)과 누적 보정(I)을 더한다. **여기서 I가 커질 수 있는 범위만 바꾼다.** |
| `apply_motor_output()` | 별도 출력 조건을 확인하고 모터에 적용한다. PI 계산 함수는 PWM을 직접 쓰지 않는다. |

[138회차 카펫 기록](../../../assets/logs/sensor_design/2026-12-20_sensor_link_138/README.md)에서 후반 360개 중 232개가 I 상한에 닿았다. 예를 들어 속도가 400 CPS에 도달하면 P는 0이 된다. 그때 I가 최대라면 기본 79.098‰에 더해 유지할 수 있는 PWM 명령은 반올림 후 89‰에서 91‰로 바뀐다. 실제 출력은 매번 좌우 오차에 따라 달라진다.

## 2. 교체할 위치와 코드

[STM32 · Core/Src/speed_controller.c · 기존 226~229행](../../stm32_uart_mvp/Core/Src/speed_controller.c#L226)에서 `apply_pi_targets()` 함수 안을 찾는다.

- 시작 줄은 `int64_t integral = ctl->integral[i];`이다.
- 마지막 줄은 `if (candidate_i < -I_LIMIT) candidate_i = -I_LIMIT;`이다.
- **이 네 줄을 포함해 아래 한 블록으로 교체한다.** 바로 다음의 `/* Freeze outward integration ... */`부터는 유지한다. 173행의 공통 상수 `I_LIMIT`도 그대로 둔다.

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

## 3. 바뀌는 동작과 유지되는 동작

- `integral`은 이쪽 궤도에 쌓인 값이다. `candidate_i`는 이번 오차와 경과 시간을 반영한 다음 누적값이다. 오차를 쌓는 속도인 Ki는 그대로다.
- `upper_i_limit`은 **목표**를 검사한다. 실측이 잠깐 400 CPS가 된 경우는 선택 조건에 영향을 주지 않는다. `SCALE`은 1‰를 정수 1,000,000으로 표현하기 위한 단위다.
- 400 CPS가 아닌 목표, 좌우 독립 제어, ROOM 제어는 기존 범위를 쓴다. 하한은 항상 −10‰다. 173행의 공통 상수만 올리면 이 범위들까지 바뀐다.
- 장소는 기록용이다. 공중·대리석·카펫에서 양쪽 400 CPS를 선택하면 모두 적용된다. ESP32 화면, 통신 형식, `ground_pi.def`, Kp·Ki와 출발 90‰는 바꾸지 않는다.
- 기존 포화 방지가 유지된다. 최종 출력이 상한에 닿을 때 그쪽으로 더 쌓지 않고 반대 방향으로는 풀 수 있다. 명령 시간 초과나 한쪽 회전 소실 등으로 제어가 중단되면 누적값을 지우고 양쪽 0을 반환한다. 정상 종료 때도 `enter_final_rest()`가 제어 상태를 초기화한다.

## 4. 저장한 다음

우선 이 파일만 저장하고 입력 내용을 대조한다. STM32 빌드·다운로드와 실측은 그다음 단계다. ESP32를 다시 올릴 필요는 없다.

[PC 검사 결과 발췌](results.txt) · [검사 코드](check139.py) · [경계 조건 검사](limits.c)

교체 전 소스는 새 상한 검사에서 예상대로 실패했다. 위 블록을 넣은 임시 사본은 다음 검사를 통과했다.

| PC에서 확인한 내용 | 결과 |
|---|---|
| 저장된 17건의 엔코더 속도를 다시 입력 | 138회차 +12‰ 후보와 좌우 PWM 799쌍 일치 |
| 다른 모드·목표의 제어 기록과 ROOM 목표 | 8,460개와 5,001개가 각각 기존과 일치 |
| 좌우 독립 누적, 출력 한도에서 누적 억제, 감속 시 누적 감소 | 통과 |
| 400 CPS·5초·2,100카운트 조건의 정상 진행 | 보정 47회 완료 |
| 명령 만료·회전 소실·출력 불일치·허가 해제·표본 오류 | 양쪽 0 반환과 누적 초기화 확인 |

결과 파일의 `ABORTED`는 각 중단 조건을 의도적으로 넣은 경우다. 지정한 사유로 중단돼야 해당 검사가 통과한다.

이 폴더에서 `python3 -B check139.py --guide`는 위 교체 블록을 임시 사본에 적용한다. `python3 -B check139.py`는 실제 저장된 STM32 소스를 검사한다. 두 방식 모두 PC에서 실행한다.

통과 기준은 138회차 +12‰ 후보와 PWM이 일치하고, 다른 제어 모드와 목표의 동작 및 정지 조건 검사가 통과하는 것이다. PC에서는 실제 속도 개선을 판정할 수 없다. 이후 실측에서 같은 400 CPS·5초 조건으로 후반 목표 오차, 순간 오차, 목표 초과, 좌우 차이와 정지를 함께 비교한다.
