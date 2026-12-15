# SENSOR-LINK-44 · STM32에서 첫 듀티만 계산하기

**다섯 파일 저장 완료**　[저장본 PC 검사](../../../assets/logs/sensor_design/2026-12-15_sensor_link_44/saved.txt)를 통과했어. [Debug 빌드와 ELF 검사](../../../assets/logs/sensor_design/2026-12-15_sensor_link_44/build.txt)에서 오류·경고 0건과 PWM 시작 함수 제외를 확인했어. 플래시는 보류해. 아래는 43회차에서 44회차로 넘어갈 때 쓴 입력 기록이야.

[PC 검사 결과](../../../assets/logs/sensor_design/2026-12-15_sensor_link_44/README.md) · [긴 교체 코드 열기](uart_tail.c.txt)

## 먼저 흐름을 보자

```text
전원 기동 → DISARM·PING 응답 → 대기
                              ↓ DUTY_SELECT
예정된 ARM → 속도 0 확인 → DUTY_START → DUTY_KEEP을 받으며 400 ms 정지 확인
                              ↓
첫 듀티 계산 → 요청값 0으로 취소·DISARMED → 계산값 한 번만 보고 → 회차 종료
```

기존 일반 조종에서도 ARM과 속도 0이 오기 때문에 시험 선택을 따로 뒀어. 시험용 빌드에서는 PWM 채널 시작을 건너뛰고, 0 명령도 모터 방향 설정을 거치지 않아. 예를 들어 `proposed=-100`은 후진 10%를 계산했다는 뜻이야. 시험 중 좌우 PWM 보고값은 둘 다 0이어야 해.

## 교체 위치와 완성 코드

행 번호는 43회차 저장본 기준이야. **같은 파일에서는 아래쪽부터** 교체하면 원래 행 번호를 그대로 쓸 수 있어. 코드 칸의 내용으로 지정 범위를 통째로 바꿔 줘.

### 1. [Inc/main.h 89행](../../stm32_uart_mvp/Core/Inc/main.h#L89)

`TMR_SENSOR_LINK_BENCH_ENABLED` 정의 한 줄을 다음 두 줄로 교체해. 자이로와 진단 설정은 유지해.

```c
#define TMR_SENSOR_LINK_BENCH_ENABLED 0U
#define TMR_DUTY_PREVIEW_ENABLED 1U
```

### 2. [Inc/duty_uart.h 8행](../../stm32_uart_mvp/Core/Inc/duty_uart.h#L8)

`duty_msg_type_t` 선언 한 줄을 교체해.

```c
typedef enum { DUTY_MSG_NONE, DUTY_MSG_START, DUTY_MSG_KEEP, DUTY_MSG_SELECT } duty_msg_type_t;
```

### 3. [Src/uart_frame_parser.c 338~340행](../../stm32_uart_mvp/Core/Src/uart_frame_parser.c#L338)

`duty_uart_parse()` 안의 `DUTY_START` 분기부터 `else return false;`까지 교체해. 선택 메시지도 기존 순번과 ARM 번호 검사를 거쳐.

```c
    if (consume_literal(&c, "DUTY_START")) msg.type = DUTY_MSG_START;
    else if (consume_literal(&c, "DUTY_KEEP")) msg.type = DUTY_MSG_KEEP;
    else if (consume_literal(&c, "DUTY_SELECT")) msg.type = DUTY_MSG_SELECT;
    else return false;
```

### 4. Src/main.c 두 곳

**먼저 [1108~1114행](../../stm32_uart_mvp/Core/Src/main.c#L1108)**. `motor_output_init(&htim4)`를 둘러싼 `#if`부터 `#endif`까지 바꿔. Cube가 생성한 `MX_TIM4_Init()`는 유지해.

```c
#if TMR_SENSOR_LINK_BENCH_ENABLED || TMR_DUTY_PREVIEW_ENABLED
  motor_output_stop_all();
#else
  if (motor_output_init(&htim4) != HAL_OK){
    Error_Handler();
  }
#endif
```

**다음 [48~60행](../../stm32_uart_mvp/Core/Src/main.c#L48)**. `#define MOTOR_FAULT_INJECTION_TEST_ENABLED`부터 첫 번째 `#error "Sensor link requires ADC and motor test off"` 바로 아래 `#endif`까지 교체해.

```c
#define MOTOR_FAULT_INJECTION_TEST_ENABLED  0U

_Static_assert(TMR_DUTY_PREVIEW_ENABLED == 0U || TMR_DUTY_PREVIEW_ENABLED == 1U,
               "Invalid duty preview setting");

_Static_assert(TMR_SENSOR_LINK_BENCH_ENABLED == 0U || TMR_SENSOR_LINK_BENCH_ENABLED ==1U,
               "Invalid drive inhibit setting");
_Static_assert(TMR_GYRO_STREAM_ENABLED == 0U || TMR_GYRO_STREAM_ENABLED == 1U,
               "Invalid gyro stream setting");
_Static_assert(TMR_LINK_DIAGNOSTICS_ENABLED == 0U || TMR_LINK_DIAGNOSTICS_ENABLED == 1U,
               "Invalid link diagnostic setting");

#if (TMR_DUTY_PREVIEW_ENABLED || TMR_SENSOR_LINK_BENCH_ENABLED || TMR_GYRO_STREAM_ENABLED || TMR_LINK_DIAGNOSTICS_ENABLED) && \
    (TMR_ADC_BENCH_ENABLED || MOTOR_OUTPUT_PIN_TEST_ENABLED || MOTOR_FAULT_INJECTION_TEST_ENABLED)
#error "Sensor link requires ADC and motor test off"
#endif
```

### 5. [Src/uart_mvp_protocol.c 911행부터 파일 끝까지](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L911)

**[uart_tail.c.txt 전체 복사](uart_tail.c.txt)** → 기존 911행 `static void handle_line(const char *line, size_t line_len){`의 첫 글자부터 맨 마지막 `}`까지 선택 → 붙여 넣고 저장해. 앞의 910행은 남겨 둬. 전체 파일을 덮어쓰거나 파일 끝에 덧붙이면 안 돼.

긴 블록에는 시험 코드와 기존 함수들이 함께 들어 있어. [시험 처리부만 읽기](preview.inc)에서 새 로직을 볼 수 있어. `preview.inc`와 `.txt` 파일 자체는 CubeIDE에 추가하지 마.

| 함수 | 역할 |
| --- | --- |
| `preview_intercept()` | 시험을 선택한 뒤 지정한 번호의 ARM만 허용해. PING·DISARM은 기존 처리를 유지해. |
| `preview_message()` | 명령 순번, 현재 ARM의 엔코더 표본과 150‰ 제한을 확인해. 유지 명령을 승인하기 전에 직전 갱신 시각을 검사해. |
| `preview_poll()` | 이번 주기 수신을 처리한 뒤 첫 계산값을 확정해. 미완성 줄이나 대기 중인 바이트가 있으면 확정을 미뤄. |
| `preview_close()` | 선택 이후 정지·취소·오류가 오면 회차를 닫아. 기존 FAULT 원인을 유지하고 늦게 온 재시작도 막아. |

## 저장본 확인 결과

세 곳 모두 `TMR_DUTY_PREVIEW_ENABLED`로 수정됐어. 공백과 진단 문구 대소문자 차이를 확인했고, 시험 모드의 PC 검사에서 PWM 시작 호출 0회, 좌우 출력 0을 확인했어. ESP32의 시험 전용 송수신은 아직 준비 전이야.
