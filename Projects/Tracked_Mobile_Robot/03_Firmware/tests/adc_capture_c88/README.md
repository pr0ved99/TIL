# C-88 · 구동 차단 상태에서 ADC 저장과 지연 전송 연결

**소스에 반영했다. 다시 입력할 필요가 없다.** [PC 검증 결과](../../../assets/logs/pcb_design/2026-12-22_first_board/drive_capture_c88/README.md) · [검사기](check.py) · [수신 판독기](../../../04_PC_Serial_Control/tools/adc_capture88.py)

## 사용 범위

기존 C-78은 블록 하나를 저장한다. C-88은 기존 전송이 끝난 뒤 C-86에서 고른 3개 구간을 저장하고 C-87에서 시험한 순서로 같은 배열을 나눠 보낸다. 세 구간 모두 **모터 구동이 차단된 정지 상태**다. C-68의 상대 순번만 이용하며 표본은 현재 ADC에서 받는다. 구동 중 전류나 실제 정지 거리는 측정하지 않는다.

- **빌드 선택**　기본값은 0이다. C-88을 선택할 때만 STM32CubeIDE의 Debug 구성에서 Properties → C/C++ Build → Settings → Tool Settings → MCU GCC Compiler → Preprocessor → Define symbols에 `TMR_ADC_CAPTURE88_ENABLED=1`을 한 번 추가한다. 기존 `TMR_AIR48_ENABLED=0`, `TMR_ADC_QUALITY_ENABLED=1`, `TMR_ADC_RAW_ENABLED=1`은 유지한다. 두 C 파일에 같은 빌드 정의가 필요하다. 헤더의 기본값과 ESP32는 그대로 둔다. 기본 구성 복귀는 추가 정의 제거 후 재빌드로 한다. 설정 편집만으로 설치판은 바뀌지 않는다.
- **기동당 한 번**　기존 C-78의 201~240번 기록이 끝난 뒤 250번에서 같은 상대 보드와 정지 조건을 확인한다. 251번 연속 200스캔, 264~285번에 분산된 100쌍, 313번 연속 200스캔을 쓴다. 1스캔의 채널 순서는 J7, VREFINT, J8, J3, J4, J5, J6이다. 가운데 구간은 2,188.5 ms에 걸쳐 있어 연속 100 ms 그래프로 해석할 수 없다.
- **상태 흐름**　`WAIT → COPY → HASH → SEND → SUBMITTED`. 실패하면 `ABORT`로 끝나며 재시도하지 않는다. `SUBMITTED`는 HAL에 마지막 줄을 넘겼다는 뜻이다. PC에서 120개 데이터와 마지막 처리 시간 줄을 확인해야 복원 완료로 판정한다. 모터 정지 판정이나 구동 허가에는 사용하지 않는다.
- **시간과 누락**　한 줄 179 B를 쓰는 동안 기존 송신을 끼워 넣을 수 없다. C-87 모형의 17 ms에 여유 3 ms를 더해 다음 블록까지 20 ms 이하가 남으면 보류한다. 각 줄은 최소 100 ms 간격이다. 밀린 줄을 한꺼번에 보내지 않는다. 상대 확인 만료와 센서 갱신 실패는 중단 조건이다. 전체 회선 장애가 나면 기록이 빠질 수 있다. 임의의 수신 시간 제한으로 모터 전원을 유지할 이유는 없다.
- **PC에서 확인**　프로젝트 폴더에서 `python3 -B 03_Firmware/tests/adc_capture_c88/check.py`로 검사한다. 저장된 단일 기동의 ST-LINK 기록은 `python3 -B 04_PC_Serial_Control/tools/adc_capture88.py raw.bin --csv scans.csv`로 읽는다. 출력 파일을 덮어쓰지 않는다. 600행의 `block_end_ms`는 DMA 완료 시각이고 `scan_in_block`은 그 블록 안의 0~199번 위치다. 7개 값은 12비트 ADC 코드다.
- **완료 기준**　PC에서는 기능을 끈 경우와 기존 USB 출력·중단 처리 결과가 같고 4,200개 값이 모두 원본과 일치해야 한다. 손상·중단 자료로 완성 CSV를 만들면 실패다. 실물 확인은 별도다. 구동 차단, 이전 기록의 연속성, USB 오류와 누락, 루프·엔코더 간격, 정지 상태, 실제 RAM·스택과 처리 시간을 함께 봐야 한다. 이 안내는 보드 설치나 통전을 요청하지 않는다.

## 파일별 변경

기준은 `9a1e1aa2`다. 기존 파일의 범위는 유지할 앞뒤 문맥을 포함한다. 아래 코드는 현재 소스의 해당 범위와 같다. 새 파일은 한 번만 만들며 함수별로 나눈 순서대로 이어진다.

## 1. 상태 조회 인터페이스

**역할** 보드 간 연결 상태를 읽는 데 필요한 최소 정보와 기능 선택값을 정의한다.

**연결** main.c와 uart_mvp_protocol.c가 같은 선언을 공유한다.

**변경** 정지 진단을 켰을 때만 두 엔코더의 누적값, 보드 번호, 교환 순번과 오류 수를 노출한다.

**교체 범위** [uart_mvp_protocol.h 8~20행](../../stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h#L8-L20) · 기준 8~9행의 K1 조건과 헤더를 유지한다.

```c
#ifndef TMR_ADC_CAPTURE88_ENABLED
#define TMR_ADC_CAPTURE88_ENABLED 0
#endif

#if TMR_K1_RUNTIME_ENABLED
#include "k1_voltage.h"
#if TMR_ADC_CAPTURE88_ENABLED
typedef struct {
    int64_t left, right;
    uint32_t stm, esp, round, errors;
} capture88_context_t;
bool uart_mvp_capture88_context(capture88_context_t *ctx);
#endif
```

## 2. 빌드 조합 검사

**역할** 기존 구동 차단 구성을 벗어나는 조합을 컴파일 단계에서 거절한다.

**연결** Debug 전처리 정의와 SENSOR용 RAW·QUALITY 선택을 대조한다.

**변경** 새 옵션이 1일 때만 허용하며 AIR48 동시 사용, RAW 누락이나 필수 진단 비활성은 빌드 오류다.

**교체 범위** [main.c 72~80행](../../stm32_uart_mvp/Core/Src/main.c#L72-L80) · 기준 72~74행의 양쪽 기존 검사 사이에 추가한다.

```c
#endif

#if TMR_ADC_CAPTURE88_ENABLED && (TMR_ADC_CAPTURE88_ENABLED != 1 || !TMR_ADC_RAW_ENABLED || \
    !TMR_ADC_QUALITY_ENABLED || TMR_AIR48_ENABLED || !TMR_K1_RUNTIME_ENABLED || \
    !TMR_SENSOR_LINK_BENCH_ENABLED || !TMR_LINK_DIAGNOSTICS_ENABLED || !TMR_GYRO_STREAM_ENABLED)
#error "C-88 requires the drive-inhibited C-78 sensor build"
#endif

_Static_assert(TMR_ADC_BENCH_ENABLED == 0U || TMR_ADC_BENCH_ENABLED == 1U,
```

## 3. uart_mvp_capture88_context

**역할** 기존 정지 통신 확인 조건과 상대 기동 번호를 읽는다.

**연결** capture88_watch가 호출하며 link44_still에서 S0 잠금, 저전압, 출력과 속도 0, 엔코더 최신 상태를 확인한다.

**변경** 진행 중인 DS1 시험과 E41 확인 만료를 거절한다. 보드 상태나 권한은 변경하지 않는다.

**교체 범위** [uart_mvp_protocol.c 2266~2282행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2266-L2282) · 기준 2266~2268행의 link44_still 끝과 link44_end 선언을 유지한다.

```c
}

#if TMR_ADC_CAPTURE88_ENABLED
/* Read-only: same lock, rails, encoder freshness and zero-output checks as DS1. */
bool uart_mvp_capture88_context(capture88_context_t *ctx)
{
    uint32_t now = HAL_GetTick();
    const sensor41_t *m = &pair41.msg;
    if (dry44.active || !link44_still(now) || !m->stm || !m->esp || !m->round ||
        now - pair41.confirmed_ms >= SENSOR41_EXPIRY) return false;
    *ctx = (capture88_context_t){s_encoder_sample.left_count, s_encoder_sample.right_count,
                                m->stm, m->esp, m->round, s_error_count};
    return true;
}
#endif

static void link44_end(void)
```

## 4. k1_runtime.inc 저장 모듈 포함

**역할** 새 파일을 main.c와 같은 번역 단위에 연결한다.

**연결** 앞에서 선언된 DMA 구조, C-78 상수, CRC16을 그대로 쓴다.

**변경** 옵션이 꺼지면 저장소와 함수 전체를 컴파일에서 제외한다.

**교체 범위** [k1_runtime.inc 229~235행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L229-L235) · 기준 229~231행에서 adcq_send 뒤와 k1_stop_sampling 앞을 유지한다.

```c
#endif

#if TMR_ADC_CAPTURE88_ENABLED
#include "adc_capture88.inc"
#endif

static void k1_stop_sampling(uint32_t seq, uint32_t now, const char *why)
```

## 5. k1_service_poll

**역할** DMA가 덮어쓰기 전 현재 반쪽의 선택한 코드만 복사한다.

**연결** ADC 합산 후 capture88_copy를 호출하고 원래의 ADC 오류와 DMA 소유권 검사를 다시 거친다.

**변경** 복사 도중 버퍼가 바뀌면 기존 수집 중단이 우선한다. 임시 복사한 값은 전송하지 않는다.

**교체 범위** [k1_runtime.inc 425~429행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L425-L429) · 기준 421~422행의 온도 합산과 일반 경로 분기를 유지한다.

```c
  uint32_t pc2 = sum[ADC_SLOT_PC2], pc3 = sum[ADC_SLOT_PC3];
#if TMR_ADC_CAPTURE88_ENABLED
  capture88_copy(done);
#endif
#else
```

## 6. link_diagnostics_process 진입

**역할** USB가 바쁜 동안에도 저장·전송 조건을 점검한다.

**연결** 메인 루프에서 UART 수신과 ADC 갱신을 처리한 후 capture88_watch를 부른다.

**변경** 자이로와 USB의 기존 오류를 전달한다. 조건을 잃으면 이 기동의 C-88만 중단한다.

**교체 범위** [main.c 1100~1104행](../../stm32_uart_mvp/Core/Src/main.c#L1100-L1104) · 기준 1094~1095행의 시각 취득과 K1 분기를 유지한다.

```c
  uint32_t now = HAL_GetTick();
#if TMR_ADC_CAPTURE88_ENABLED
  capture88_watch(link_usb_errors, link_gyro_count && !link_error);
#endif
#if TMR_K1_RUNTIME_ENABLED
```

## 7. link_diagnostics_process 송신 순서

**역할** 기존 센서 송신 뒤 남은 기회에만 C-88 작업을 실행한다.

**연결** 기존 큐가 비고 RAW 전송이 끝나면 capture88_idle에 정적 송신 버퍼를 넘긴다.

**변경** 기존 ADCQ1 요약과 C-78 전송을 우선하고 별도의 대용량 송신 버퍼를 두지 않는다.

**교체 범위** [main.c 1227~1234행](../../stm32_uart_mvp/Core/Src/main.c#L1227-L1234) · 기준 1218~1219행의 품질 조건과 adcq_send 호출을 유지한다.

```c
#if TMR_ADC_QUALITY_ENABLED
#if TMR_ADC_CAPTURE88_ENABLED
      if (!s_adcq_pending && s_adcr.state == ADCR_END) {
        capture88_idle(line, sizeof line, &link_usb_errors);
        return;
      }
#endif
      adcq_send(line, sizeof line, &link_usb_errors);
```

## 8. s_c88 저장소와 크기

**역할** 세 구간의 실제 표본, 각 구간 첫 시각, 처리 단계와 시간 최댓값을 보관한다.

**연결** 복사·검증·송신 함수가 메인 루프에서만 사용한다.

**변경** 4,200개 코드를 16비트 배열 하나에 저장한다. 원시값은 8,400 B이고 나머지는 상태와 식별자다.

**교체 범위** [adc_capture88.inc 1~19행](../../stm32_uart_mvp/Core/Src/adc_capture88.inc#L1-L19) · 신규 파일의 해당 범위 전체다. 앞뒤 함수는 유지한다.

```c
/* C-88. One stationary capture per boot. Included only by the inhibited
 * sensor build. No drive commands, trial state writes or peripheral setup. */
enum {
  C88_PRE = 251U, C88_MID = C88_PRE + 13U, C88_POST = C88_PRE + 62U,
  C88_BLOCKS = 22U, C88_TOTAL = 3U * ADC_BENCH_HALF_SAMPLES,
  C88_PARTS = 3U * ADCR_PARTS, C88_BYTES = 179U,
  C88_PERIOD_MS = 100U, C88_RESERVE_MS = 20U
};
_Static_assert(ADCR_TARGET + ADCR_PARTS <= C88_PRE && C88_TOTAL == 4200U &&
               C88_PARTS == 120U && C88_PARTS * ADCR_WORDS == C88_TOTAL,
               "C-88 depends on the C-78 layout and a separate time window");

static struct {
  uint16_t words[C88_TOTAL];
  uint32_t anchor_ms[3], count, crc, hashed, part, last_tx;
  uint32_t copy_us, crc_us, format_us;
  capture88_context_t context;
  enum { C88_WAIT, C88_COPY, C88_HASH, C88_SEND, C88_SUBMITTED, C88_ABORT } state;
} s_c88;
```

## 9. capture88_us와 capture88_peak

**역할** 기존 1 ms HAL 시각과 SysTick 카운터를 조합해 짧은 처리 구간을 잰다.

**연결** 복사, CRC32 한 조각, 데이터 한 줄 포맷의 세 최댓값이 DSTAT1에 들어간다.

**변경** 타이머와 인터럽트 설정은 유지한다. 인터럽트 대기와 측정 비용을 포함할 수 있고 순수 CPU 명령 시간이나 전송 시간은 아니다.

**교체 범위** [adc_capture88.inc 21~39행](../../stm32_uart_mvp/Core/Src/adc_capture88.inc#L21-L39) · 신규 파일의 해당 범위 전체다. 앞뒤 함수는 유지한다.

```c
/* Read the existing 1 ms HAL timebase. No changes to SysTick or IRQ masking.
 * Only short elapsed times are used, including across the uint32_t wrap. */
static uint32_t capture88_us(void)
{
  uint32_t tick = HAL_GetTick();
  const uint32_t reload = SysTick->LOAD;
  uint32_t value = SysTick->VAL;
  if (tick != HAL_GetTick()) {
    tick = HAL_GetTick();
    value = SysTick->VAL;
  }
  return tick * 1000U + (reload - value) * 1000U / (reload + 1U);
}

static void capture88_peak(uint32_t start, uint32_t *peak)
{
  uint32_t dt = capture88_us() - start;
  if (dt > *peak) *peak = dt;
}
```

## 10. capture88_copy

**역할** 첫 구간과 마지막 구간은 한 블록 전체를 복사하고 가운데는 C-86 선택표를 적용한다.

**연결** k1_service_poll이 전달한 half로 DMA 시작 위치를 계산한다.

**변경** 쌍 번호 i의 첫 스캔은 2 × floor(i × 4421 / 200)이다. 각 쌍은 한 블록 안에 들어간다. 200스캔의 기존 채널 합은 바뀌지 않는다.

**교체 범위** [adc_capture88.inc 41~76행](../../stm32_uart_mvp/Core/Src/adc_capture88.inc#L41-L76) · 신규 파일의 해당 범위 전체다. 앞뒤 함수는 유지한다.

```c
/* Called between the two DMA ownership checks. The bytes are provisional
 * until the service has published this same block and the guard accepts it. */
static void capture88_copy(k1_completion_t done)
{
  if (s_c88.state != C88_COPY) return;
  uint32_t mid = done.seq - C88_MID;
  if (done.seq != C88_PRE && done.seq != C88_POST && mid >= C88_BLOCKS) return;
  uint32_t start = capture88_us();
  const volatile uint16_t *raw = s_adc_dma_raw + done.half * ADC_BENCH_HALF_SAMPLES;
  if (mid >= C88_BLOCKS) {
    unsigned slot = done.seq == C88_PRE ? 0U : 2U;
    if (s_c88.count != slot * ADC_BENCH_HALF_SAMPLES) {
      s_c88.state = C88_ABORT;
      return;
    }
    s_c88.anchor_ms[slot] = done.ms;
    for (unsigned i = 0; i < ADC_BENCH_HALF_SAMPLES; ++i)
      s_c88.words[s_c88.count++] = raw[i];
  } else {
    if (mid == 0U) s_c88.anchor_ms[1] = done.ms;
    if (s_c88.count < ADC_BENCH_HALF_SAMPLES) {
      s_c88.state = C88_ABORT;
      return;
    }
    /* C-86: 100 adjacent pairs spread over 22 DMA halves. */
    while (s_c88.count < 2U * ADC_BENCH_HALF_SAMPLES) {
      unsigned pair = (s_c88.count - ADC_BENCH_HALF_SAMPLES) / (2U * ADC_BENCH_CHANNELS);
      unsigned scan = 2U * (pair * 4421U / 200U);
      if (scan / ADC_BENCH_SCANS_PER_HALF != mid) break;
      unsigned offset = (scan % ADC_BENCH_SCANS_PER_HALF) * ADC_BENCH_CHANNELS;
      for (unsigned j = 0; j < 2U * ADC_BENCH_CHANNELS; ++j)
        s_c88.words[s_c88.count++] = raw[offset + j];
    }
  }
  capture88_peak(start, &s_c88.copy_us);
}
```

## 11. capture88_watch

**역할** 정지·저전압과 상대 보드가 같은지 검사하고 마지막 유효 블록 뒤에만 해시 계산을 허용한다.

**연결** uart_mvp_capture88_context의 결과와 STM32 내부 수집·송신 상태를 대조한다.

**변경** 기동 번호, 오류 수, 누적 엔코더의 변동도 중단한다. 기존 진단이 중단됐거나 데이터가 부족하면 완료로 바꾸지 않는다.

**교체 범위** [adc_capture88.inc 78~101행](../../stm32_uart_mvp/Core/Src/adc_capture88.inc#L78-L101) · 신규 파일의 해당 범위 전체다. 앞뒤 함수는 유지한다.

```c
static void capture88_watch(uint32_t errors, bool imu_ok)
{
  if (s_c88.state == C88_SUBMITTED || s_c88.state == C88_ABORT ||
      s_k1_last_seq < C88_PRE - 1U) return;
  capture88_context_t ctx;
  if (errors || !imu_ok || s_adcq_dropped || s_k1_stats.stopped ||
      s_k1_voltage.state != K1_BOTH_LOW || s_adcr.state != ADCR_END ||
      s_adcr.part != ADCR_PARTS || !uart_mvp_capture88_context(&ctx)) {
    s_c88.state = C88_ABORT;
    return;
  }
  if (s_c88.state == C88_WAIT) {
    s_c88.context = ctx;
    s_c88.state = C88_COPY;
  }
  const capture88_context_t *id = &s_c88.context;
  if (ctx.stm != id->stm || ctx.esp != id->esp || ctx.errors != id->errors ||
      ctx.left != id->left || ctx.right != id->right) {
    s_c88.state = C88_ABORT;
  } else if (s_c88.state == C88_COPY && s_k1_last_seq == C88_POST) {
    s_c88.crc = UINT32_MAX;
    s_c88.state = s_c88.count == C88_TOTAL ? C88_HASH : C88_ABORT;
  }
}
```

## 12. capture88_hash

**역할** 저장된 8,400바이트의 전송 무결성을 검사할 CRC32를 계산한다.

**연결** capture88_idle이 유휴 차례마다 35개 코드만 처리한다. PC에서는 같은 16비트 리틀엔디언 순서로 재계산한다.

**변경** 한 번에 배열 전체를 처리하는 지연을 피하고 12비트 범위 밖 코드를 거절한다.

**교체 범위** [adc_capture88.inc 103~124행](../../stm32_uart_mvp/Core/Src/adc_capture88.inc#L103-L124) · 신규 파일의 해당 범위 전체다. 앞뒤 함수는 유지한다.

```c
/* One 70-byte slice at most per idle poll. CRC32 uses little-endian samples. */
static void capture88_hash(void)
{
  uint32_t start = capture88_us();
  uint32_t crc = s_c88.crc;
  for (unsigned i = 0; i < ADCR_WORDS; ++i) {
    uint16_t v = s_c88.words[s_c88.hashed++];
    if (v > 4095U) {
      s_c88.state = C88_ABORT;
      return;
    }
    crc ^= v;
    for (unsigned bit = 0; bit < 16U; ++bit)
      crc = (crc >> 1) ^ ((crc & 1U) ? 0xedb88320U : 0U);
  }
  s_c88.crc = crc;
  if (s_c88.hashed == C88_TOTAL) {
    s_c88.crc = ~crc;
    s_c88.state = C88_SEND;
  }
  capture88_peak(start, &s_c88.crc_us);
}
```

## 13. capture88_format

**역할** 한 줄에 다섯 스캔을 실어 DRAW1을 만들고 끝에 DSTAT1 한 줄을 만든다.

**연결** 보드 두 개의 기동 번호, 최초 교환 순번과 전체 CRC32로 한 묶음을 구분한다. PC 판독기는 줄별 CRC16도 검사한다.

**변경** 정지 기록은 S로 표시한다. 소문자 16진수로 기존 ADCF1 오류 태그와 충돌을 피한다. 마지막 줄에는 복사·CRC 조각·포맷의 최대 소요 시간이 µs 단위로 들어간다.

**교체 범위** [adc_capture88.inc 126~157행](../../stm32_uart_mvp/Core/Src/adc_capture88.inc#L126-L157) · 신규 파일의 해당 범위 전체다. 앞뒤 함수는 유지한다.

```c
/* S is reserved for stationary SENSOR data. The E41 round identifies the
 * capture, not a drive session. No result here can prove a stop. */
static int capture88_format(char *line, size_t size)
{
  if (size <= C88_BYTES || s_c88.part > C88_PARTS) return -1;
  const capture88_context_t *id = &s_c88.context;
  int n;
  if (s_c88.part == C88_PARTS) {
    n = snprintf(line, size, "DSTAT1,%08lx,%08lx,%08lx,%08lx,%08lx,%08lx,%08lx",
        (unsigned long)id->stm, (unsigned long)id->esp, (unsigned long)id->round,
        (unsigned long)s_c88.crc, (unsigned long)s_c88.copy_us,
        (unsigned long)s_c88.crc_us, (unsigned long)s_c88.format_us);
    if (n != 69) return -1;
  } else {
    const uint32_t seq[] = {C88_PRE, C88_MID, C88_POST};
    unsigned slot = s_c88.part / ADCR_PARTS;
    n = snprintf(line, size, "DRAW1,%08lx,%08lx,%08lx,S,%u,%08lx,%08lx,%02x,%08lx,",
        (unsigned long)id->stm, (unsigned long)id->esp, (unsigned long)id->round, slot,
        (unsigned long)seq[slot], (unsigned long)s_c88.anchor_ms[slot],
        (unsigned)(s_c88.part % ADCR_PARTS), (unsigned long)s_c88.crc);
    if (n != 67) return -1;
    for (unsigned i = 0; i < ADCR_WORDS; ++i) {
      unsigned word = s_c88.words[s_c88.part * ADCR_WORDS + i];
      if (word > 4095U) return -1;
      for (int shift = 8; shift >= 0; shift -= 4)
        line[n++] = "0123456789abcdef"[(word >> shift) & 15U];
    }
  }
  unsigned crc = adcq_crc(line, (size_t)n);
  int tail = snprintf(line + n, size - (size_t)n, "*%04X\r\n", crc);
  return tail == 7 ? n + tail : -1;
}
```

## 14. capture88_room

**역할** 새 DMA 완료가 대기하거나 전송 여유가 부족하면 다음 기회로 미룬다.

**연결** 마지막 처리 순번과 IRQ 완료 순번, 마지막 DMA 시각과 송신 시각을 대조한다.

**변경** 포맷 전후에 검사해 문자열을 만드는 동안 다음 블록이 도착하면 전송을 양보한다.

**교체 범위** [adc_capture88.inc 159~164행](../../stm32_uart_mvp/Core/Src/adc_capture88.inc#L159-L164) · 신규 파일의 해당 범위 전체다. 앞뒤 함수는 유지한다.

```c
static bool capture88_room(uint32_t now)
{
  return s_adc_dma_completed_blocks == s_k1_last_seq &&
         now - s_k1_last_ms < C88_PERIOD_MS - C88_RESERVE_MS &&
         (!s_c88.part || now - s_c88.last_tx >= C88_PERIOD_MS);
}
```

## 15. capture88_idle

**역할** 남은 송신 기회 한 번에 CRC 계산 한 조각 또는 비동기 한 줄만 처리한다.

**연결** 기존 link_diagnostics_process가 넘긴 버퍼는 HAL 송신 종료 때까지 유지된다.

**변경** 접수 거절 때 오류를 남기고 중단한다. 중단 직전 이미 접수한 한 줄은 끝날 수 있다. 마지막 상태 줄이 없으면 120개를 모두 받아도 PC 판독은 실패한다.

**교체 범위** [adc_capture88.inc 166~187행](../../stm32_uart_mvp/Core/Src/adc_capture88.inc#L166-L187) · 신규 파일의 해당 범위 전체다. 앞뒤 함수는 유지한다.

```c
/* Last USB consumer. Reuse the scheduler's static line until HAL completes. */
static void capture88_idle(char *line, size_t size, uint32_t *errors)
{
  if (s_c88.state == C88_HASH) {
    capture88_hash();
    return;
  }
  if (s_c88.state != C88_SEND || !capture88_room(HAL_GetTick())) return;
  uint32_t start = capture88_us();
  int n = capture88_format(line, size);
  capture88_peak(start, &s_c88.format_us);
  uint32_t now = HAL_GetTick();
  if (!capture88_room(now)) return;
  if (n < 0 || (size_t)n >= size ||
      HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
    s_c88.state = C88_ABORT;
    ++*errors;
    return;
  }
  s_c88.last_tx = now;
  if (++s_c88.part > C88_PARTS) s_c88.state = C88_SUBMITTED;
}
```
