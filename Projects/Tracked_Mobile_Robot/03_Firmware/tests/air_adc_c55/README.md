# C-55 · 공중 전진 준비 중 ADC 갱신과 중단 사유

**STM32 소스 반영과 사용자 Debug 빌드 대조를 마쳤다.** [빌드 근거](../../../assets/logs/pcb_design/2026-12-22_first_board/air_adc_c55/build.json)에서 컴파일 옵션, 두 오브젝트와 ELF의 SHA-256, 확인한 함수와 호출 관계를 볼 수 있다. [사용자 Run 이후 USB 기록](../../../assets/logs/pcb_design/2026-12-22_first_board/air_adc_c55/README.md)에서 새 기동과 ADC 1,021쌍을 확인했다. ESP32는 기존 기동을 유지해 대조 상태가 `RESTART`였다. C-54 이후 구동 재시험은 보류한다.

## 어떤 증상을 고쳤나

[C-54 원본 대조](../../../assets/logs/pcb_design/2026-12-22_first_board/air_left_c54/README.md)에서 STM32는 172034ms에 `phase=2`, `on=0`, `off=0`, `reason=sensors`로 끝났다. 같은 시각에 ADC 1718번이 기록됐다. 브라우저의 `new_offer`는 시험이 끝난 뒤 도착한 새 제안에 대한 표시다. **PWM을 쓰기 전에 멈췄으므로 9%로 모터가 출발할 수 있는지는 여전히 모른다.**

메인 루프가 ADC를 처리하고 UART를 검사하는 사이에 DMA가 다음 절반으로 넘어갈 수 있다. 예컨대 STM32가 1717번까지 처리한 상태에서 1718번 완료 인터럽트가 들어오면, 기존 검사는 두 순번이 다르다는 이유로 중단했다. `9dac9fe0`의 PC 시험에서 같은 증상을 재현했다. 당시 실물 USB에는 세부 사유와 DMA 상태가 없어서 이 순서가 실제 원인이었는지는 확정할 수 없다.

## 새 표본을 채택하는 기준

DMA는 ADC 측정값을 원형 버퍼 두 구간에 번갈아 쓴다. `NDTR`은 전송이 남은 개수다. `pub`는 메인 루프에서 마지막으로 처리를 마친 순번이고, `dma`는 완료 인터럽트가 기록한 순번이다. 한 구간은 7채널 × 200회, 100ms 분량이다.

| 검사 순간 | STM32의 처리 |
|---|---|
| 순번과 DMA 위치가 일치 | 기존 표본의 유효 시간과 나머지 조건을 확인한다. |
| 완료 순번이 한 개 앞섬 | `k1_service_poll()`을 한 번 호출한다. 구간 순서, 합산 전후의 읽기 가능 여부, 100ms 간격, 전압과 네 채널을 검사한다. 통과하면 갱신된 시각으로 비상정지·통신·기한을 다시 검사한다. |
| DMA 위치만 먼저 바뀜 | 정확히 100ms 경계이고 첫 PWM 전, 실제 출력 0, 대기 중인 시험 회신 없음이면 송신 검사 한 번만 판단을 미룬다. 이때 검사 시각·명령 유효 시간·출력을 갱신하지 않는다. 다음 검사에서 새 표본을 확인하지 못하면 중단한다. |
| 미확인 상태에서 명령 수신·첫 출력 시도·구동 중 검사 | 즉시 차단한다. 인터럽트를 기다리는 반복문이나 자동 재시도는 없다. |
| 누락·덮어쓰기·유효하지 않은 새 표본 | 두 출력을 끄고 시험을 종료한다. ADC 처리 안에서 먼저 중단했다면 바깥 검사에서 그 이유를 덮어쓰지 않는다. |

이전 표본의 허용 시간을 늘리면 갱신이 끊긴 순간을 놓칠 수 있다. 새 표본을 한 번만 처리하는 방식은 해당 검사에 ADC 합산 시간이 추가된다. 20ms 검사 공백, 300ms 명령 만료, 220ms 첫 출력 전 유지 명령 제한과 기존 [C-48 구동 조건](../air_drive_c48/README.md)은 유지한다. 검사 함수가 실제 보드에서 쓰는 시간은 아직 측정하지 않았다. J3~J6의 범위 검사는 과전류·과열 자동 차단을 제공하지 않는다.

## USB에서 확인할 값

아래는 인터럽트가 다음 검사까지 오지 않은 PC 모의 시험의 예시 형식이다.

```text
AIR48,base=72,tag=MXULF090050143,phase=2,on=0,off=0,end=400,reason=dma_pending,pub=3,dma=3,ndtr=2800,sync=0
```

- `reason`은 STM32가 처음 중단한 이유다. `dma_pending`은 완료 미확인, `dma_half`는 처리 순서와 버퍼 구간 불일치, `dma_range`는 잔여량 범위 오류, `dma_gap`은 완료 순번 건너뜀, `block_changed`와 `dma_changed`는 읽는 중 또는 반영 후 구간 변경을 뜻한다.
- `adc_gap`은 순번·간격 이상, `adc_invalid`는 유효하지 않은 전압 표본, `voltage`는 양쪽 전압 조건 미충족, `adc_channel`은 J3~J6 평균 범위 이탈이다. `gyro_fault`와 `gyro_age`로 자이로의 오류·미수신과 오래된 표본을 구분한다.
- `pub/dma/ndtr`은 출력 정지 호출 직후, USB 송신 전에 읽은 값이다. 세 값은 순차적으로 읽으므로 검사 시점과 완전히 일치한다고 가정하지 않는다. `sync`는 시험 중 검사 안에서 한 개를 갱신하거나 보류했던 전환을 확인한 횟수다. 일반 메인 루프의 전체 표본 수는 별도로 센다.
- [PC 판독기](../../../04_PC_Serial_Control/tools/monitor_c46.py)는 기존 형식과 네 필드가 모두 붙은 형식을 읽는다. [모니터](../../../04_PC_Serial_Control/docs/07_C46_Sensor_Monitor_ko.md)와 CSV는 같은 기동의 종료 시각 이후 유효한 USB 표본에 연결한다. 후속 표본이 없으면 `raw.bin`의 종료 행을 직접 확인한다. ESP32 통신 형식은 그대로다.

## 대조와 통과 기준

C-62에서 두 파일이 바뀌어 이 안내서의 13개 교체 블록은 당시 커밋 `962a00a6`에 대조한다. 현재 작업 트리 검사는 [C-62 저장 후 확인](../air_coast_c62/README.md)을 따른다.

프로젝트 루트에서 아래 명령을 쓴다. 첫 명령은 안내서만, 두 번째는 안내서와 PC 시험 전체를 검사한다.

```sh
python3 -B 03_Firmware/tests/air_adc_c55/check.py --guide-only
python3 -B 03_Firmware/tests/air_adc_c55/check.py
python3 -B assets/logs/pcb_design/2026-12-22_first_board/air_left_c54/verify.py
```

1. [검사기](check.py)가 C-48 당시 버전과 이 문서의 교체 범위를 각각 대조한다. 아래 블록을 `950eb31a`의 파일에 적용하면 현재 5개 파일과 일치해야 한다. 줄바꿈 형식은 비교에서 제외한다.
2. [모의 시험](../air_drive_c48/test_c48.py)은 [실제 C 함수와 가상 입출력](../air_drive_c48/stm.c)을 사용한다. ARM 중 400·500ms 두 시점에 반영 완료, 인터럽트 선행, NDTR 선행을 각각 넣는다. 여섯 경우 모두 한쪽 90‰·5초, 반대쪽 0, 종료 시 양쪽 0, 정지 회신 3단계를 확인한다. 정상 경로의 `sync`는 0, 경계 처리 경로는 1이어야 한다.
3. 전압 하강, 기준 전압 오류, 채널 이상, 순번 누락, 덮어쓰기, 주기 이탈, 인터럽트 미도착은 첫 출력 없이 종료해야 한다. 구동 중 1400ms에 정상 완료를 넣으면 끝까지 진행하고, 미완료 또는 채널 이상이면 같은 검사에서 양쪽 PWM이 0이 돼야 한다. [PC 검사](../../../04_PC_Serial_Control/tests/test_monitor_c46.py)는 구형 로그, 신형 로그, 잘린 필드와 범위 초과도 구분한다.
4. STM32 `stm32_uart_mvp`의 Debug 구성은 사용자가 빌드한다. C-48과 같은 공중 시험용 빌드에만 `TMR_AIR48_ENABLED=1`을 임시로 지정한다. `main.c`와 `uart_mvp_protocol.c` 컴파일 인자에 둘 다 `-DTMR_AIR48_ENABLED=1`이 있어야 한다. 기본값은 0이다. 이전 빌드 폴더에 남은 옵션만으로 새 결과를 판정하지 않는다. ESP32 변경은 없다. 이 절의 검사는 빌드 산출물까지다. 다운로드와 실물 시험은 별도 단계다.

## 12월 26일 빌드 판정

| 완료 시각(KST) | Debug 빌드 | 적용된 옵션과 결과 |
|---|---|---|
| 20시 31분 54초 | 오류·경고 0건 | 두 파일에 옵션이 빠져 기본값 0이 적용됐다. 이 결과물은 C-55 공중 시험에 쓰지 않는다. |
| 20시 35분 36초 | 오류·경고 0건 | 두 컴파일 명령에 `-DTMR_AIR48_ENABLED=1`이 있고 두 오브젝트와 최종 ELF의 매크로 정보도 1이다. |

두 번째 ELF에서 `air48_guard → air48_capture → k1_service_poll` 호출과 `air48_trip`의 출력 정지 및 ADC 상태 저장을 확인했다. `AIR048`, `SEL,AS1`, `dma_pending`, `adc_invalid`, 종료 행의 `pub/dma/ndtr/sync`도 확인했다. ESP32는 기존 C-48과 같은 통신 표식을 쓰므로 화면의 `MATCH`만으로 C-55 설치 여부를 구분할 수 없다. 임시 옵션은 사용자 로컬 설정에만 적용했고 공통 헤더 기본값은 0이다.

## 함수별 교체 코드

제목은 현재 파일의 범위로 연결한다. 각 교체 범위는 수정 전 `950eb31a`의 양 끝 행을 포함한다. 한 파일 안에서는 아래쪽부터 순서대로 대조한다. 변경하지 않은 주변 코드는 유지한다. 수정 전 코드는 프로젝트 루트에서 `git show 950eb31a:./03_Firmware/stm32_uart_mvp/Core/Src/main.c`처럼 파일명으로 열 수 있다.

## 1. [air48_port.h](../../stm32_uart_mvp/Core/Src/air48_port.h#L5-L9) · air48_capture와 air48_adc_snapshot 선언

**역할** 메인 루프의 ADC 처리와 UART 시험 제어 사이에서 공유할 자료형과 함수 원형을 정의한다.

**연결** air48_guard가 처리 순번을 넘기면 검사 결과와 USB 오류 수를 받고, air48_trip은 종료 시점의 세 값을 받는다.

**변경** 검사 성공은 NULL, 실패는 세부 이유로 반환한다. DMA 상태를 보관할 구조체를 추가한다.

**교체 범위** [air48_port.h 원본 5~5행의 반영 위치](../../stm32_uart_mvp/Core/Src/air48_port.h#L5-L9) · `950eb31a` 기준 5~5행. 기존 air48_capture 선언만 바꾸고 air48_pwm 이하를 유지한다.

```c
typedef struct {
    uint32_t published, completed, remaining;
} air48_adc_t;
air48_adc_t air48_adc_snapshot(void);
const char *air48_capture(uint32_t seq, uint32_t *usb_errors);
```

## 2. [k1_runtime.inc](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L69-L81) · k1_half_matches와 k1_half_readable

**역할** DMA가 현재 쓰는 구간과 프로그램이 읽을 구간이 겹치는지 판정한다.

**연결** k1_service_poll은 합산 전후에 순번까지 검사한다. air48_capture도 같은 NDTR 범위와 구간 규칙을 쓴다.

**변경** 구간 계산을 분리해 두 경로의 기준을 통일한다. 읽는 도중 바뀐 완료 순번도 계속 거부한다.

**교체 범위** [k1_runtime.inc 원본 69~77행의 반영 위치](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L69-L81) · `950eb31a` 기준 69~77행. 기존 k1_half_readable 전체를 교체하고 k1_mean_x100부터 유지한다.

```c
static bool k1_half_matches(uint32_t remaining, uint32_t half)
{
  /* NDTR also catches an overwrite before its pending IRQ has run.
   * Remaining 1..1400 writes the second half, 1401..2800 the first. */
  return remaining > 0U && remaining <= ADC_BENCH_BUFFER_SAMPLES &&
         (remaining > ADC_BENCH_HALF_SAMPLES) == (half == 1U);
}

static bool k1_half_readable(k1_completion_t done)
{
  uint32_t remaining = __HAL_DMA_GET_COUNTER(hadc1.DMA_Handle);
  return k1_half_matches(remaining, done.half) && s_adc_dma_completed_blocks == done.seq;
}
```

## 3. [k1_runtime.inc](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L36-L47) · k1_stop_sampling

**역할** ADC 취득이 더 진행될 수 없으면 TIM2 트리거를 끄고 실패 상태를 남긴다.

**연결** 기동 또는 주기 검사에서 받은 사유를 공중 시험 종료와 K1 상태 보고에 함께 전달한다.

**변경** 기존 adc_stop 한 가지로 묶던 사유를 그대로 전달한다. 정지를 먼저 처리하고 트리거를 끈다.

**교체 범위** [k1_runtime.inc 원본 36~47행의 반영 위치](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L36-L47) · `950eb31a` 기준 36~47행. 함수 전체를 교체하고 k1_service_start부터 유지한다.

```c
static void k1_stop_sampling(uint32_t seq, uint32_t now, const char *why)
{
#if TMR_AIR48_ENABLED
  air48_trip(why);
#endif
  /* Stop the trigger. HAL_ADC_Stop_DMA can wait for a DMA abort, so keep
   * it off the control path. Nothing restarts TIM2 after a fault. */
  (void)HAL_TIM_Base_Stop(&htim2);
  s_k1_voltage = k1_voltage_fault(&s_k1_monitor, seq, now, why);
  s_k1_stats.stopped = true;
  uart_mvp_queue_k1(&s_k1_monitor.last);
}
```

## 4. [main.c](../../stm32_uart_mvp/Core/Src/main.c#L977-L1023) · air48_adc_snapshot과 air48_capture

**역할** 자이로, ADC, 완료 순번과 실제 버퍼 위치를 확인해 현재 표본의 사용 가능 여부를 판정한다.

**연결** UART의 air48_guard가 관측한 순번을 넘긴다. 한 개 앞선 완료는 기존 k1_service_poll에 맡기고, air48_trip도 같은 구조체로 종료 시점을 읽는다.

**변경** 완료 인터럽트와 반영 사이의 시간차를 구분한다. 새 구간 처리 후 갱신 수, 채널, 하드웨어, 자이로 시각과 구간을 다시 검사한다.

**교체 범위** [main.c 원본 977~985행의 반영 위치](../../stm32_uart_mvp/Core/Src/main.c#L977-L1023) · `950eb31a` 기준 977~985행. 기존 설명 주석과 air48_capture 전체를 바꾼다. 위의 air48_gyro_ms와 아래의 air48_pwm은 유지한다.

```c
/* Read NDTR before the completion counter, as in k1_half_readable(). */
air48_adc_t air48_adc_snapshot(void)
{
  air48_adc_t view;
  view.published = s_k1_last_seq;
  view.remaining = __HAL_DMA_GET_COUNTER(hadc1.DMA_Handle);
  view.completed = s_adc_dma_completed_blocks;
  return view;
}

/* Main loop only. A single new completion can arrive between the regular
 * K1 poll and a UART guard. Never use the old block across that boundary. */
const char *air48_capture(uint32_t seq, uint32_t *usb_errors)
{
  *usb_errors = link_usb_errors;
  if (!link_gyro_count || link_error) return "gyro_fault";
  if (HAL_GetTick() - air48_gyro_ms >= 300U) return "gyro_age";
  if (s_k1_stats.stopped) return "adc_stopped";
  if (k1_capture_error()) return "adc_hw";
  if (!air48_channels_ok) return "adc_channel";

  air48_adc_t view = air48_adc_snapshot();
  if (view.published != seq) return "adc_publish";
  if (!view.remaining || view.remaining > ADC_BENCH_BUFFER_SAMPLES) return "dma_range";
  if (view.completed == seq) {
    uint32_t half = s_k1_irq_half;
    if (s_adc_dma_completed_blocks == seq) {
      if (half != ((seq - 1U) & 1U)) return "dma_half";
      /* The half can switch just before its IRQ. Never spin for the ISR. */
      return k1_half_matches(view.remaining, half) ? NULL : "dma_pending";
    }
  }
  if (s_adc_dma_completed_blocks - seq != 1U) return "dma_gap";
  if (s_k1_irq_half != (seq & 1U)) return "dma_half";

  /* Normal K1 path owns timing, raw half checks on both sides of the sum,
   * voltage classification and publication. It can trip the trial itself. */
  k1_service_poll();
  if (s_k1_stats.stopped) return "adc_stopped";
  if (s_k1_last_seq - seq != 1U) return "adc_publish";
  if (!air48_channels_ok) return "adc_channel";
  if (k1_capture_error()) return "adc_hw";
  if (HAL_GetTick() - air48_gyro_ms >= 300U) return "gyro_age";
  if (!k1_half_readable((k1_completion_t){s_k1_last_seq, s_k1_last_ms, s_k1_irq_half}))
    return "dma_changed";
  return NULL;
}
```

## 5. [uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L520-L529) · uart_tx_poll

**역할** UART 송신 완료와 시간 제한을 감시하고 응답, 텔레메트리, 센서 보고를 순서대로 전송한다.

**연결** uart_mvp_process의 송신 검사에서 link44_poll을 부른 뒤 현재 시각을 송신 기한과 각 메시지의 경과 시간 계산에 쓴다.

**변경** 검사 안에서 새 블록을 처리하는 사이 시각이 바뀔 수 있다. 갱신 전 시각으로 더 새 메시지의 경과 시간을 빼는 문제를 막는다.

**교체 범위** [uart_mvp_protocol.c 원본 514~519행의 반영 위치](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L520-L529) · `950eb31a` 기준 514~519행. 함수 시작부터 link44_poll을 감싼 조건부 컴파일 끝까지 교체한다. s_tx_fault 검사부터 유지한다.

```c
static void uart_tx_poll(void){
    uint16_t length;
    uint32_t now_ms = HAL_GetTick();
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    link44_poll(now_ms);
#if TMR_AIR48_ENABLED
    /* The guard can publish a newly completed K1 block. */
    now_ms = HAL_GetTick();
#endif
#endif
```

## 6. [uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L437-L468) · uart_mvp_queue_k1

**역할** 전압 보고를 송신 대기열에 넣고 시험의 전압 조건과 마지막 순번을 갱신한다.

**연결** k1_service_poll 또는 k1_stop_sampling에서 호출한다. air48_guard와 UART 송신기가 그 결과를 쓴다.

**변경** 잘못된 전압 표본과 순번·주기 이상을 구분한다. 유효한 표본에서도 양쪽 전압 조건 또는 간격이 틀리면 즉시 중단한다.

**교체 범위** [uart_mvp_protocol.c 원본 437~462행의 반영 위치](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L437-L468) · `950eb31a` 기준 437~462행. 함수 전체를 바꾸고 함수 바깥의 #endif와 uart_tx_force_safe는 유지한다.

```c
void uart_mvp_queue_k1(const k1_voltage_report_t *sample)
{
#if TMR_SENSOR_LINK_BENCH_ENABLED
#if TMR_AIR48_ENABLED
    const bool high = sample && sample->state == K1_BOTH_HIGH &&
        air48_voltage(sample->j7_uv, sample->j8_uv);
    if (dry44.active) {
        const bool gap = sample && (sample->seq - air48_seq != 1U ||
                                    sample->board_ms - air48_ms != 100U);
        if (sample && (sample->state == K1_INVALID || sample->state == K1_STALE))
            air48_trip(gap ? "adc_gap" : "adc_invalid");
        else if (!high) air48_trip("voltage");
        else if (gap) air48_trip("adc_gap");
    }
    air48_high = high;
    if (sample) {
        air48_seq = sample->seq;
        air48_ms = sample->board_ms;
    }
#endif
    dry44.low = sample && sample->state == K1_BOTH_LOW &&
        sample->j7_uv <= 60000U && sample->j8_uv <= 60000U;
    if (dry44.low) dry44.low_ms = sample->board_ms;
#endif
    s_tx_k1_len = 0U;
    if (s_tx_fault) return;
    int n = uart_mvp_format_k1(s_tx_k1, sizeof s_tx_k1, sample);
    if (n > 0 && (size_t)n < sizeof s_tx_k1) {
        s_tx_k1_len = (uint16_t)n;
        s_tx_k1_ms = sample->board_ms;
    }
}
```

## 7. [air48.inc](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L242-L247) · link44_request

**역할** 수신한 시험 요청을 대조하고 단계와 명령 번호를 확인해 회신을 만든다.

**연결** UART 수신 처리기가 명령 행과 시각을 전달한다. 검사를 통과한 명령만 다음 단계에 반영한다.

**변경** 요청 처리에서는 미확인 인터럽트에 유예를 주지 않는다. 검사 후 시각으로 기한과 요청을 비교한다.

**교체 범위** [air48.inc 원본 199~204행의 반영 위치](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L242-L247) · `950eb31a` 기준 199~204행. 함수 시작부터 dry44.pending 조건까지 바꾼다. 뒤의 세션 선택과 단계 처리 및 reject 레이블을 유지한다.

```c
static void link44_request(const char *line, size_t len, uint32_t now)
{
    const sensor41_t *m = &pair41.msg;
    const char *why = air48_guard(&now, false);
    if (why) { air48_trip(why); return; }
    if (dry44.pending || (dry44.active && air48.phase == A48_DONE)) goto reject;
```

## 8. [air48.inc](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L212-L240) · air48_start

**역할** 정지 대기와 유지 명령 검사를 마친 뒤 선택한 한쪽에 처음 PWM을 쓴다.

**연결** UART 수신 처리 후 호출한다. 정지 400ms와 최신 유지 명령, 센서 및 출력 조건을 대조하고 직후 다시 검사한다.

**변경** 첫 쓰기 직전 완전히 검증된 표본만 허용한다. 처리 중 시간이 지났거나 수신 바이트가 생기면 쓰기를 취소한다.

**교체 범위** [air48.inc 원본 173~197행의 반영 위치](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L212-L240) · `950eb31a` 기준 173~197행. 설명 주석과 함수 전체를 교체한다. link44_request는 별도 범위다.

```c
/* Only after the RX queue has been serviced. A partial frame vetoes
 * the first write. ZERO has already settled both direction pins at PWM 0. */
static void air48_start(void)
{
    uint32_t now = HAL_GetTick();
    if (!dry44.active || air48.phase != A48_REST || now - air48.since < 400U) return;
    if (dry44.index <= 4U || now - dry44.stamp >= 220U || dry44.pending ||
        s_line_len || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
    const char *why = air48_guard(&now, false);
    if (why) { air48_trip(why); return; }
    if (now - dry44.stamp >= 220U || ring_buffer_available(&s_rx_rb)) {
        air48_trip("first_keep");
        return;
    }
    bool left = air48.plan.side == 1U;
    int pm = (int)air48.plan.value;
    air48.on = now;
    air48.phase = A48_RUN;
    air48.baseline = air48.prev;
    if (motor_output_set_signed(left ? pm : 0, left ? 0 : pm) != HAL_OK ||
        ring_buffer_available(&s_rx_rb)) {
        air48_trip("write");
        return;
    }
    link44_poll(HAL_GetTick());
}
```

## 9. [air48.inc](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L196-L210) · link44_poll

**역할** 시험 실행 중 조건을 반복 확인하고 시간이 끝나면 출력을 끈 뒤 관성 정지 단계로 넘긴다.

**연결** 송신 검사와 첫 PWM 쓰기 직후에 호출한다. 실패는 air48_trip으로 전달한다.

**변경** 출력을 시작하지 않는 검사임을 전달한다. 처리 후 시각을 사용해 구동 종료를 확인한다.

**교체 범위** [air48.inc 원본 157~171행의 반영 위치](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L196-L210) · `950eb31a` 기준 157~171행. 설명 주석과 함수 전체를 교체한다. 다음 air48_start 주석은 유지한다.

```c
/* This is also called from the TX scheduler. It may stop, never start. */
static void link44_poll(uint32_t now)
{
    if (!dry44.active) return;
    const char *why = air48_guard(&now, true);
    if (why) {
        air48_trip(why);
        return;
    }
    if (air48.phase == A48_RUN && now - air48.on >= air48.plan.run * 1000U) {
        motor_output_stop_all();
        air48.off = air48.still = HAL_GetTick();
        air48.phase = A48_COAST;
    }
}
```

## 10. [air48.inc](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L89-L194) · air48_input_fault와 air48_guard

**역할** 비상정지, 통신, 명령 기한, 전압, ADC, 엔코더, 실제 PWM과 기동·정지 조건을 검사한다.

**연결** link44_request, air48_start, link44_poll이 현재 시각의 주소와 호출 종류를 전달한다. 검사 실패 시 호출자가 출력을 차단한다.

**변경** 갱신 전후에 입력과 시각을 다시 확인한다. 종료 처리 안에서 이미 기록한 사유를 보존한다. NDTR만 먼저 바뀌면 첫 출력 전의 제한된 송신 검사 한 번만 보류한다.

**교체 범위** [air48.inc 원본 82~155행의 반영 위치](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L89-L194) · `950eb31a` 기준 82~155행. 기존 Never refresh 주석부터 air48_guard 끝까지 교체한다. 바로 위 link44_end는 유지한다.

```c
static const char *air48_input_fault(uint32_t now)
{
    const bool active = dry44.active, armed = active && air48.phase >= A48_ARM;
    if (estop_enforce_latch()) return "estop";
    if (air48.idle_fault || s_state != (armed ? ROBOT_ARMED : ROBOT_DISARMED) ||
        s_encoder_arm_valid != armed || s_vx_mmps || s_w_mradps || s_distance_mm ||
        (armed && s_encoder_arm_seq != dry44.id.base + 1U)) return "arm";
    if (!link_synced || s_tx_fault || s_rx_desync_pending || s_rx_line_mode != UART_RX_COLLECT ||
        s_line_overflow || (active && (s_error_count != dry44.errors ||
        ring_buffer_dropped(&s_rx_rb) != dry44.drops))) return "uart";
    if (active && now - dry44.stamp >= LINK44_LEASE) return "lease";
    if (active && now - air48.poll > 20U) return "poll_gap";
    if (!air48_high) return "voltage";
    if (now - air48_ms >= 300U) return "adc_age";
    return NULL;
}

/* Never refresh a late lease. New blocks must follow the same 100 ms cadence
 * as the raw acquisition. Repeated polls of one block do not renew its age. */
static const char *air48_guard(uint32_t *clock, bool tx_only)
{
    uint32_t now = *clock;
    const bool active = dry44.active, armed = active && air48.phase >= A48_ARM;
    const char *input = air48_input_fault(now);
    if (input) return input;
    const uint32_t before = air48_seq;
    uint32_t usb;
    const char *fault = air48_capture(before, &usb);
    /* A nested K1 failure has already stopped PWM and cleared the session.
     * Never continue a request or replace the original reason after that. */
    if (active && !dry44.active) return air48.reason;
    now = HAL_GetTick();
    *clock = now;
    input = air48_input_fault(now);
    if (input) return input;
    const bool pending = fault && !strcmp(fault, "dma_pending");
    if (fault && !pending) return fault;
    if (air48.waiting_irq && air48_seq - air48.wait_seq != 1U) return "dma_pending";
    if (active && (before != air48_seq || air48.waiting_irq)) ++air48.syncs;
    air48.waiting_irq = false;
    /* One TX check at the expected edge, only before PWM. Requests, first
     * writes and running output all require an already validated block. */
    if (pending && (!tx_only || !active || air48.phase >= A48_RUN ||
                    dry44.pending || now - air48_ms != 100U)) return "dma_pending";
    if (active && usb != air48.usb) return "usb_loss";
    air48.usb = usb;
    const encoder_sample_t e = s_encoder_sample;
    if (!e.valid || now - e.sample_ms > 20U || e.sample_ms != air48.sample ||
        air48.left_ms != air48.right_ms || e.sample_ms - air48.left_ms >= 100U ||
        (active && e.sample_ms - air48.last_sample > 20U)) return "encoder";
    /* ARM does not retrospectively tag the old sample. Require a fresh one
     * before ZERO and allow at most one sampling interval plus jitter. */
    if (armed && (!e.arm_valid || e.arm_seq != s_encoder_arm_seq) &&
        !(air48.phase == A48_ARM && !e.arm_valid && now - air48.since < 20U))
        return "encoder_arm";
    const bool left = air48.plan.side == 1U;
    const unsigned pm = active && air48.phase == A48_RUN ? air48.plan.value : 0U;
    const int l = left ? (int)pm : 0, r = left ? 0 : (int)pm;
    motor_output_applied_t out = motor_output_get_applied();
    if (out.left_signed_permille != l || out.right_signed_permille != r ||
        !air48_pwm(l, r)) return "output";
    if (!active) return s_left_cps || s_right_cps ? "moving" : NULL;
    if (left ? e.right_count != dry44.right || s_right_cps :
               e.left_count != dry44.left || s_left_cps) return "idle_moved";
    int64_t count = left ? e.left_count : e.right_count;
    int32_t cps = left ? s_left_cps : s_right_cps;
    bool changed = count != air48.prev;
    if (e.sample_ms == air48.last_sample && (changed || cps != air48.cps)) return "sample";
    if (air48.phase < A48_RUN && (changed || cps)) return "not_still";
    if (count < air48.prev || cps < 0) return "reverse";
    if (cps >= MOTOR_BENCH_MAX_CPS) return "speed";
    if ((uint64_t)count - (uint64_t)(left ? dry44.left : dry44.right) >=
        motor_bench_limit(air48.plan)) return "distance";
    if (pending) {
        air48.waiting_irq = true;
        air48.wait_seq = air48_seq;
        return NULL;  /* no refresh of poll, sample, lease or output */
    }
    if (air48.phase == A48_RUN) {
        if (air48.good >= 2U && !cps) return "stalled";
        if (now - air48.on >= 500U && air48.good < 2U) return "no_start";
        uint32_t tick = air48.left_ms;
        if (tick - air48.on <= now - air48.on && (!air48.window_seen || tick != air48.window)) {
            uint32_t dt = tick - air48.window;
            uint64_t n = (uint64_t)count - (uint64_t)air48.baseline;
            if (e.sample_ms != tick || (air48.window_seen &&
                (dt < 100U || dt > 120U || n * 1000U / dt != (unsigned)cps))) return "window";
            air48.good = n && cps ? air48.good + 1U : 0U;
            air48.window_seen = true;
            air48.window = tick;
            air48.baseline = count;
        }
    } else if (air48.phase >= A48_COAST) {
        if (changed || cps) {
            if (air48.offered) return "moved_after_rest";
            air48.still = now;
        }
        if (air48.still - air48.off >= 1600U) return "coast";
        if (!air48.confirmed && now - air48.still >= 400U) return "quiet_timeout";
    }
    air48.prev = count;
    air48.cps = cps;
    air48.last_sample = e.sample_ms;
    air48.poll = now;
    return NULL;
}
```

## 11. [air48.inc](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L50-L62) · air48_log

**역할** 종료 때 저장해 둔 이벤트 한 건을 USB용 문자열로 만든다.

**연결** 메인 루프가 송신 버퍼를 제공하고 PC 기록기가 종료 행을 읽는다.

**변경** 기존 필드 뒤에 처리 순번, 인터럽트 완료 순번, DMA 잔여량과 추가 갱신 확인 횟수를 붙인다.

**교체 범위** [air48.inc 원본 46~55행의 반영 위치](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L50-L62) · `950eb31a` 기준 46~55행. 함수 전체를 교체하고 다음 air48_preempt는 유지한다.

```c
int air48_log(char *dst, unsigned size)
{
    if (!air48.log_pending) return 0;
    air48.log_pending = false;
    return snprintf(dst, size,
        "AIR48,base=%lu,tag=%s,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "pub=%lu,dma=%lu,ndtr=%lu,sync=%lu\r\n",
        (unsigned long)dry44.id.base, dry44.id.tag, air48.end_phase,
        (unsigned long)air48.on, (unsigned long)air48.off,
        (unsigned long)air48.end_ms, air48.reason,
        (unsigned long)air48.end_adc.published, (unsigned long)air48.end_adc.completed,
        (unsigned long)air48.end_adc.remaining, (unsigned long)air48.syncs);
}
```

## 12. [air48.inc](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L28-L48) · air48_trip

**역할** 두 출력을 먼저 정지시키고 활성 시험과 재사용 가능한 요청 상태를 해제한다.

**연결** 입력 검사나 ADC 처리 중 오류가 생기거나 시험이 끝나면 호출한다. air48_log가 첫 종료 기록을 소비한다.

**변경** 출력 정지 직후의 DMA 상태를 보관한다. 이미 종료한 시험은 이후 호출에서 덮어쓰지 않는다.

**교체 범위** [air48.inc 원본 25~44행의 반영 위치](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L28-L48) · `950eb31a` 기준 25~44행. 함수 전체를 바꾸고 위의 air48_encoder_time은 유지한다.

```c
void air48_trip(const char *reason)
{
    if (!dry44.active) return;
    motor_output_stop_all();
    air48.end_ms = HAL_GetTick();
    air48.end_phase = air48.phase;
    air48.end_adc = air48_adc_snapshot();
    if (air48.phase == A48_RUN) air48.off = air48.end_ms;
    air48.reason = reason;
    air48.log_pending = true;
    dry44.active = false;
    dry44.pending = 0;
    s_encoder_arm_valid = s_encoder_sample.arm_valid = false;
    s_encoder_arm_seq = s_encoder_sample.arm_seq = 0;
    s_has_accepted_cmd = false;
    if (!estop_enforce_latch()) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
    pair41_clear();
}
```

## 13. [air48.inc](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L5-L19) · air48 상태 구조체

**역할** 하나의 시험에서 단계, 시간, 움직임, 출력, 종료 기록을 공유한다.

**연결** air48_guard가 갱신 확인 상태를 보관하고 air48_trip이 종료값을 저장하면 air48_log가 읽는다.

**변경** 종료 시점의 ADC 상태, 갱신 확인 횟수와 한 번 보류한 순번을 추가한다.

**교체 범위** [air48.inc 원본 5~16행의 반영 위치](https://github.com/pr0ved99/TIL/blob/962a00a63aa9edbe0eb57aff1705b828a2f6a3a5/Projects/Tracked_Mobile_Robot/03_Firmware/stm32_uart_mvp/Core/Src/air48.inc#L5-L19) · `950eb31a` 기준 5~16행. 구조체 전체를 바꾸고 위의 단계 열거형과 아래의 air48_encoder_time을 유지한다.

```c
static struct {
    unsigned phase, good;
    motor_bench_t plan;
    uint32_t poll, since, on, off, still, usb, window, sample, left_ms, right_ms;
    int64_t prev, baseline;
    int32_t cps;
    uint32_t last_sample;
    bool window_seen, offered, confirmed, log_pending, idle_fault;
    const char *reason;
    uint32_t end_ms;
    unsigned end_phase;
    air48_adc_t end_adc;
    uint32_t syncs, wait_seq;
    bool waiting_irq;
} air48;
```
