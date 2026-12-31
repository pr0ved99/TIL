# DV1 우회전에서 오른쪽 PI 출력 한 줄씩 읽기

2027-01-01 · 소스 `1cac07e6` · [이름 대조표](../../TRK183_Drive_Names_ko.md) · [브라우저와 ROS 2의 공통 처리](drive_runtime.md) · [3단계 당시 해설](drive_runtime_walkthrough.md)

**오른쪽 목표가 −500 CPS이고 실측값이 −460 CPS라면 듀티가 얼마나 올라갈까?** 아래 조건에서 기동 후 첫 온전한 100 ms 구간의 오른쪽 출력 후보는 **−155‰**다. 크기는 15.5%이고 부호는 후진을 뜻한다. 같은 속도가 한 구간 더 이어지면 적분값이 쌓여 **−156‰**가 된다.

이 수치는 노트북에서 STM32의 계산 함수 두 개에 예제 값을 넣어 얻었다. 실제 바닥에서 관측한 속도와 듀티는 [실물 검증 기록](../../../docs/verification/71_DV1_ROS2_Turn_2026-12-31_ko.md)에서 확인한다.

## 먼저 읽을 숫자

| 항목 | 왼쪽 | 오른쪽 |
|---|---:|---:|
| 목표 CPS | +500 | −500 |
| 엔코더 CPS | +500 | −460 |
| 방향 부호 | +1 | −1 |
| 진행 방향으로 환산한 CPS | 500 | 460 |
| 목표 크기에서 환산 속도를 뺀 오차 | 0 | +40 |

[시작 설정](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L135-L154)은 양쪽 모두 FF 직접 지정 15%, Kp 0.1, Ki 0.2, 유지 상한 18%, 적분 기본 한계다. 시작 적분값은 0으로 둔다. 기동 250 ms는 이미 끝났다고 가정한다.

- 출력 1%는 10‰다. 따라서 FF 15%는 150‰, 상한 18%는 180‰다.
- 비례 보정은 `0.1 × 40 = 4‰`다. 첫 적분 증가는 `0.2 × 40 × 0.1초 = 0.8‰`다.
- 오른쪽 크기는 `150 + 4 + 0.8 = 154.8‰`다. 가장 가까운 정수로 반올림하고 방향을 붙이면 `−155‰`다. 다음 구간에는 적분이 1.6‰여서 `−155.6‰`에 해당하는 `−156‰`가 된다.

## 어느 함수부터 열까

[UART 수신](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L1282-L1295) → [drive_handle_frame](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L348-L372) → [drive_accept_speed_target](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L245-L267) 순서로 목표가 도착한다. `accepted_seq`는 접수한 목표의 순번이다.

[drive_monitor_motion](../../stm32_uart_mvp/Core/Src/drive_motion_monitor.inc#L109-L183)이 표본을 확인하고 [track_update_output](../../stm32_uart_mvp/Core/Src/track_controller.inc#L101-L145)이 기동과 속도 구간을 구분한다. [drive_queue_pi_window](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L205-L212)는 계산에 쓸 시간 간격과 출력 적용을 기다리기 시작한 시각을 저장한다.

아래 세 함수는 호출 순서대로 배치했다. 첫 함수 228행에서 두 번째 함수로, 두 번째 함수 158행에서 세 번째 함수로 들어간다. 계산식만 볼 때는 [세 번째 함수](../../stm32_uart_mvp/Core/Src/track_controller.inc#L70-L99)부터 읽어도 된다.

## 1. drive_compute_pi_output이 좌우 목표를 함께 고른다

[drive_runtime.inc 216~241행](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L216-L241)

- **216행**　`static const char *drive_compute_pi_output(uint32_t *selected_seq)`\
  호출한 쪽에서 넘겨준 순번 변수의 주소를 받는다. 반환값은 오류 사유를 가리키는 포인터이고, 오류가 없으면 `NULL`이다.
- **217행**　`{`\
  함수 본문을 시작한다.
- **218행**　`const drive_target_update_t input = dv.mailbox.update;`\
  접수한 목표와 순번을 한 번에 복사한다. 이 계산에서 참조할 한 쌍이 정해진다.
- **219행**　`const drive_speed_target_t target = input.target;`\
  복사본에서 왼쪽과 오른쪽의 부호 있는 목표 속도를 꺼낸다.
- **220행**　`if (!input.target_seq || !drive_session_matches(&dv.begin.session, &input.session) ||`\
  순번이 0이거나 BEGIN으로 연 세션과 다른 목표인지 검사한다.
- **221행**　`dv_sign(target.left_cps) != trk.plan.sign[0] ||`\
  왼쪽 목표의 부호를 현재 설정한 왼쪽 방향과 비교한다.
- **222행**　`dv_sign(target.right_cps) != trk.plan.sign[1])`\
  오른쪽도 같은 방식으로 비교한다. 세 줄 중 하나라도 참이면 다음 행으로 간다.
- **223행**　`return "track_write";`\
  출력 조건이 맞지 않으므로 `track_write`를 호출한 쪽에 돌려준다.
- **224행**　`trk.plan.goal[0] = trk_abs(target.left_cps);`\
  왼쪽 목표 +500에서 크기 500을 저장한다.
- **225행**　`trk.plan.goal[1] = trk_abs(target.right_cps);`\
  오른쪽 목표 −500에서도 크기 500을 저장한다. 방향은 `sign[1]`에 남는다.
- **226행**　`const int previous_integral[2] = {trk.integral[0], trk.integral[1]};`\
  계산을 미룰 경우를 대비해 좌우 적분값을 복사한다.
- **227행**　`int next_duty[2];`\
  이번 계산 결과를 받을 정수 두 칸을 만든다.
- **228행**　`const char *fault = track_compute_duty_pair(next_duty, dv.pi_interval_ms);`\
  다음 절의 함수를 한 번 호출해 양쪽 결과를 채운다. 여기서 `pi_interval_ms`는 100이다.
- **229행**　`if (fault) return fault;`\
  계산 중 오류가 생기면 그 사유를 그대로 반환한다.
- **230행**　`if (ring_buffer_available(&s_rx_rb)) {`\
  계산하는 동안 UART 수신 버퍼에 데이터가 들어왔는지 확인한다.
- **231행**　`trk.integral[0] = previous_integral[0];`\
  수신 데이터가 있으면 왼쪽 적분을 계산 전 값으로 되돌린다.
- **232행**　`trk.integral[1] = previous_integral[1];`\
  오른쪽 적분도 되돌려 같은 100 ms가 두 번 누적되는 일을 막는다.
- **233행**　`return NULL; /* Leave selected_seq zero and the original deadline intact. */`\
  순번과 원래 적용 기한을 그대로 둔 채 돌아간다. 호출부는 아직 0인 `selected_seq`를 보고 출력을 미룬다.
- **234행**　`}`\
  수신이 겹쳤을 때의 처리가 끝난다.
- **235행**　`dv.pi_interval_ms = 0;`\
  여기까지 왔다면 이 구간을 사용했으므로 보관한 간격을 0으로 지운다.
- **236행**　`trk.tracking = true;`\
  기동 이후의 유지 제어가 시작됐음을 기록한다.
- **237행**　`g179.axis[0].next = next_duty[0];`\
  왼쪽 출력 후보 +150을 저장한다.
- **238행**　`g179.axis[1].next = next_duty[1];`\
  오른쪽 출력 후보 −155를 저장한다. 실제 PWM 쓰기는 뒤에서 진행한다.
- **239행**　`*selected_seq = input.target_seq;`\
  포인터를 통해 호출부의 `selected_seq`에 이번 목표 순번을 적는다.
- **240행**　`return NULL;`\
  오류 없이 계산을 마친다. 233행과 달리 순번이 채워져 있다.
- **241행**　`}`\
  함수가 끝난다.

## 2. track_compute_duty_pair가 속도와 방향을 분리한다

[track_controller.inc 148~163행](../../stm32_uart_mvp/Core/Src/track_controller.inc#L148-L163)

- **148행**　`static const char *track_compute_duty_pair(int next_duty[2], uint32_t elapsed_ms)`\
  왼쪽과 오른쪽 출력 후보를 담을 배열과 이번 속도 구간의 길이를 받는다.
- **149행**　`{`\
  함수 본문을 시작한다.
- **150행**　`for (unsigned track_index = 0; track_index < 2; ++track_index) {`\
  인덱스 0인 왼쪽부터 1인 오른쪽까지 한 번씩 계산한다.
- **151행**　`const int sign = trk.plan.sign[track_index];`\
  지금 계산할 궤도의 명령 방향을 읽는다. 이 예의 오른쪽은 −1이다.
- **152행**　`if (!sign) {`\
  해당 궤도의 방향이 0인지 확인한다.
- **153행**　`next_duty[track_index] = 0;`\
  정지를 지정한 궤도라면 출력에 0을 적는다.
- **154행**　`continue;`\
  이번 궤도의 나머지 계산을 건너뛴다.
- **155행**　`}`\
  정지 궤도 처리가 끝난다.
- **156행**　`const int measured_cps = (track_index ? s_right_cps : s_left_cps) * sign;`\
  오른쪽이면 `s_right_cps`, 왼쪽이면 `s_left_cps`를 골라 방향을 곱한다. 오른쪽은 `−460 × −1 = 460`이다.
- **157행**　`const int duty_permille =`\
  한쪽 듀티 크기를 천분율로 받을 변수를 선언한다.
- **158행**　`track_compute_duty_permille(track_index, measured_cps, elapsed_ms);`\
  오른쪽 차례에는 다음 절의 함수에 `1, 460, 100`을 넘긴다. 반환값은 155다.
- **159행**　`if (!duty_permille) return "pi_low";`\
  구동할 궤도의 계산 결과가 0이면 `pi_low`를 반환한다. 152행에서 정지를 지정한 궤도는 이미 건너뛰었다.
- **160행**　`next_duty[track_index] = sign * duty_permille;`\
  크기에 부호를 붙인다. 오른쪽 값은 `−1 × 155 = −155`다.
- **161행**　`}`\
  두 궤도를 모두 처리하면 반복문을 마친다.
- **162행**　`return NULL;`\
  양쪽 출력 후보가 준비됐으므로 오류 없이 첫 함수의 229행으로 돌아간다.
- **163행**　`}`\
  함수가 끝난다.

## 3. track_compute_duty_permille가 한쪽 듀티 크기를 계산한다

[track_controller.inc 70~99행](../../stm32_uart_mvp/Core/Src/track_controller.inc#L70-L99)

- **70행**　`static int track_compute_duty_permille(unsigned track_index, int measured_cps, unsigned elapsed_ms)`\
  궤도 인덱스, 방향을 맞춘 실측 CPS, 구간 길이 ms를 받는다. 반환 단위는 ‰다.
- **71행**　`{`\
  함수 본문을 시작한다.
- **72행**　`const track_control_plan_t *plan = &trk.plan;`\
  설정 구조체를 읽기 전용 포인터로 참조한다. `plan->goal`은 이 구조체의 목표 배열이다.
- **73행**　`const bool custom_pi = plan->text[0] == 'W';`\
  설정 형식이 `W`인지 확인한다. DV1 시작 설정은 이 형식을 사용한다.
- **74행**　`const int64_t error_cps = (int64_t)plan->goal[track_index] - measured_cps;`\
  목표 크기에서 진행 방향 기준 속도를 뺀다. 오른쪽은 `500 − 460 = 40`이다.
- **75행**　`const int feedforward_scaled = custom_pi && plan->ff_pm[track_index] != TRK_AUTO`\
  궤도별 설정을 쓰고 FF도 직접 지정했는지 확인한다.
- **76행**　`? (int)plan->ff_pm[track_index] * 1000`\
  참이면 지정한 150‰에 1,000을 곱해 150,000을 얻는다.
- **77행**　`: trk_base_milli(plan->goal[track_index]);`\
  거짓이면 목표 속도에 대응하는 기본 출력 함수를 사용한다.
- **78행**　`const unsigned kp = custom_pi ? plan->axis_kp[track_index] : plan->kp;`\
  비례 게인을 궤도별 값 또는 공통값에서 고른다. Kp 0.1은 정수 100으로 저장된다.
- **79행**　`const unsigned ki = custom_pi ? plan->axis_ki[track_index] : plan->ki;`\
  적분 게인을 고른다. Ki 0.2는 정수 200으로 저장된다.
- **80행**　`const int64_t cap = (int64_t)plan->cap[track_index] * 1000000;`\
  상한 180‰를 내부 계산 단위로 바꾼다. 내부에서는 1‰가 1,000,000이다.
- **81행**　`const int64_t base_output = (feedforward_scaled + kp * error_cps) * 1000;`\
  FF에 비례 보정을 더한다. `(150,000 + 100 × 40) × 1,000 = 154,000,000`이다.
- **82행**　`if (plan->mode == 'I') {`\
  모드가 `I`이면 적분을 갱신한다. P 모드는 이 블록을 건너뛴다.
- **83행**　`int64_t next_integral = trk.integral[track_index] + ki * error_cps * elapsed_ms;`\
  직전 적분에 `200 × 40 × 100 = 800,000`을 더한다. 구간 길이는 ms 단위로 넣는다.
- **84행**　`const bool custom_limits = custom_pi && plan->i_minus_pm != TRK_AUTO;`\
  사용자가 적분 상하한을 직접 지정했는지 확인한다.
- **85행**　`const int integral_max = custom_limits`\
  양의 적분 상한을 저장할 변수를 선언한다.
- **86행**　`? (int)plan->i_plus_pm * 1000000`\
  직접 지정한 경우 양의 한계를 내부 계산 단위로 바꾼다.
- **87행**　`: (plan->goal[track_index] == 400 ? 12000000 : 10000000);`\
  기본값은 목표가 400 CPS일 때 +12‰, 그 외에는 +10‰다. 예제에서는 +10‰다.
- **88행**　`const int integral_min = custom_limits ? -(int)plan->i_minus_pm * 1000000 : -10000000;`\
  음의 적분 한계는 직접 지정값에 음수를 붙이거나 기본값 −10‰를 쓴다.
- **89행**　`if (next_integral > integral_max) next_integral = integral_max;`\
  계산한 적분이 상한을 넘으면 상한으로 줄인다.
- **90행**　`if (next_integral < integral_min) next_integral = integral_min;`\
  하한보다 작으면 하한까지 올린다.
- **91행**　`if (!((error_cps > 0 && base_output + next_integral >= cap) ||`\
  양의 오차로 출력이 이미 상한에 닿거나 넘어서는 경우를 찾는다.
- **92행**　`(error_cps < 0 && base_output + next_integral < 500000)))`\
  음의 오차로 출력이 반올림 후 0이 되는 경우도 찾는다. 두 조건 바깥의 `!`가 결과를 뒤집는다.
- **93행**　`trk.integral[track_index] = (int)next_integral;`\
  위 두 상황에 해당하지 않을 때만 후보 적분값을 저장한다. 예제에서는 800,000을 저장한다.
- **94행**　`}`\
  적분 갱신 블록을 닫는다.
- **95행**　`const int64_t output_scaled = base_output + trk.integral[track_index];`\
  비례 보정까지 합친 값에 실제 저장된 적분을 더해 154,800,000을 얻는다.
- **96행**　`if (output_scaled < 500000) return 0;`\
  0.5‰ 미만이면 0을 반환한다. 호출부의 159행이 이 결과를 검사한다.
- **97행**　`if (output_scaled >= cap) return (int)plan->cap[track_index];`\
  출력이 상한 이상이면 설정한 한계인 180‰를 반환한다.
- **98행**　`return (int)((output_scaled + 500000) / 1000000);`\
  나머지는 0.5‰를 더하고 정수 나눗셈을 한다. 154.8‰가 155‰로 반올림된다.
- **99행**　`}`\
  함수가 끝난다. 두 번째 함수 159행부터 이어 읽는다.

## 계산한 값이 실제로 적용됐는지 확인하기

[air48_start의 적용 검사](../../stm32_uart_mvp/Core/Src/drive_supervisor.inc#L399-L418)는 새 계산을 미뤘는지, 시간과 방향·상한 조건을 만족하는지 확인한다. 적용 대기가 20 ms에 이르면 다음 출력을 허용하지 않는다. 앞에서 예로 든 100 ms는 속도를 구한 구간 길이다. 두 시간은 각각 다른 순간부터 센다.

양쪽 듀티가 이미 적용한 값과 같으면 재기록을 생략한다. 바뀌었으면 [track_apply_duty 호출](../../stm32_uart_mvp/Core/Src/drive_supervisor.inc#L447-L473)을 거친다. [dv_applied](../../stm32_uart_mvp/Core/Src/drive_runtime.inc#L337-L346)는 출력과 타이머를 확인한 뒤 `applied_seq`를 갱신한다. 이 순번만으로는 실제 궤도가 목표 속도에 도달했는지 알 수 없다.

| PC에 넣은 표본 | 왼쪽 후보 | 오른쪽 후보 | 오른쪽 저장 적분 |
|---|---:|---:|---:|
| +500, −460 CPS 첫 100 ms | +150‰ | −155‰ | 0.8‰ |
| 같은 속도 다음 100 ms | +150‰ | −156‰ | 1.6‰ |
| 적분을 0으로 초기화하고 +500, −100 CPS로 100 ms | +150‰ | −180‰ | 0‰ |

마지막 행에서는 비례 보정만 더해도 `150 + 0.1 × 400 = 190‰`다. 상한이 180‰이므로 91~93행에서 적분을 더 쌓지 않고 97행에서 180‰를 반환한다.

**확인 범위**　[PC 시험의 설정 생성 함수](../track_183/test_pi_panel.py#L25-L36)에서 양쪽 상한을 `180`으로 지정했다. 같은 파일의 [C 계산 검사](../track_183/test_pi_panel.py#L104-L143)에 방향 처리 함수까지 포함해 노트북에서 세 행의 부호 있는 출력과 적분값을 대조했다. 이 예제에서는 UART·타이머·모터를 구동하지 않았다.
