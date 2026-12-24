# C-41 · STM32와 ESP32의 기동 정보와 센서 전용 모드 확인

**펌웨어 입력 안내서** · 2026-12-24 · 기준 C-39 `9946aef5` · [C-40 설계](../../../docs/verification/62_Air_Sensor_C40_2026-12-24_ko.md) · [검사 기준](#check41)

**12/24 완료** · 사용자 저장본 9개 파일 21구간과 PC 검사 353건, 두 보드 빌드와 [USB 단독 대조](../../../assets/logs/pcb_design/2026-12-22_first_board/sensor_link_c41/README.md)를 확인했다. 소스는 `343b9fd0`이다. 아래는 C-39에서 진행했던 입력 절차다. 다시 입력하거나 다운로드할 필요가 없다. 모터 B+선은 분리·절연 상태를 유지한다.

## 입력 순서

아래 경로의 기준은 `03_Firmware`야. 공용 헤더 한 개만 새로 만들어. 나머지는 **C-39 원본의 줄 번호**야. 한 파일에서 아래쪽부터 위쪽으로 나열했으니 번호 순서대로 입력하면 다음 구간이 밀리지 않아. 전체 파일을 자동 정렬하기 전에 저장해 줘.

| 순서 | 파일 | 작업 |
|---|---|---|
| [1](#p41-1) | `shared/sensor_pair.h` | 새 파일에 공통 형식과 해석 함수 작성 |
| [2](#p41-2) | `stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h` | 표식 전달 함수 선언 |
| [3](#p41-3) | `stm32_uart_mvp/Core/Src/k1_runtime.inc` | 첫 ADC 블록으로 기동 표식 계산 |
| [4~8](#p41-4) | `stm32_uart_mvp/Core/Src/uart_mvp_protocol.c` | 초기화, 정지, 수신, 송신, 응답 대조 |
| [9~16](#p41-9) | `esp32_wifi_link/main/wifi_link_main.c` | 상대 확인, 기한 검사, 상태 JSON |
| [17](#p41-17) | `esp32_wifi_link/main/bench/bench_owner.inc` | 웹 요청의 시험 예약 차단 |
| [18](#p41-18) | `esp32_wifi_link/main/bench/bench_trial.inc` | UART 작업의 시험 시작 차단 |
| [19](#p41-19) | `esp32_wifi_link/main/bench/bench_web.inc` | 화면 준비 상태와 입력 티켓 차단 |
| [20~21](#p41-20) | `esp32_wifi_link/main/ui/k1_panel.inc` | 센서 전용·구동 차단과 기동 정보 표시 |

## 두 보드가 확인하는 내용

기존 `READY`는 ESP32가 DISARM 응답과 PONG을 받았다는 뜻이야. C-39 화면은 정지 조건이 맞으면 STM32가 센서 전용이어도 시험을 선택할 수 있었어. C-41은 센서 전용 모드를 나타내는 메시지를 따로 교환해. **정상 화면은 통신 READY, 양쪽 확인, 구동 차단, 시험 WAIT**야. 전압 측정은 계속 STM32가 맡아. `main.h`의 출력 설정, 기존 PING·DISARM, K1·TEL·USB 기록 형식은 유지해.

1. **STM32 → ESP32**　STM32는 첫 ADC 블록과 시각으로 32비트 기동 표식을 만든다. 기존 통신 동기화 후 여유가 있을 때 200 ms 간격으로 `S41,SENSOR`를 보낸다. 뒤의 네 필드는 STM32 기동 표식, STM32 송신 시각, 확인한 ESP32 기동 번호, 확인 번호 순서다. 처음에는 뒤의 두 필드가 0이다.
2. **ESP32 → STM32**　ESP32가 READY이고 최근 TEL과 시각이 맞으면 앞의 두 필드를 그대로 돌려준다. 뒤에는 자기 기동 번호와 매번 증가하는 확인 번호를 채워 `E41,SENSOR`를 보낸다. STM32는 자기 송신 시각으로부터 150 ms 미만인 응답 한 개만 소비한다.
3. **STM32 → ESP32**　다음 S41에서 앞의 표식이 그대로이고 시각은 전진하며 뒤의 두 번호가 일치해야 ESP32가 `MATCH`로 표시한다. 확인 번호는 구동 명령 순번과 분리했다. 각 필드는 8자리 대문자 16진수다. LF를 포함해 한 줄은 47바이트다.

기동 표식은 ADC 표본의 영향을 받으므로 같게 나올 수 있다. 시간 순서와 새 확인 번호도 함께 대조한다. 이 방법은 기동 변화를 알아채기 위한 관측용이며 기동마다 고유한 번호나 상대 인증을 보장하지 않는다. C-40의 향후 구동용 `AS1` 동작 합의·조작권 발급은 열지 않는다.

## 통신이 끊기거나 상대가 다르면

- 상대가 구버전이면 교환을 완료할 수 없다. 새 ESP32는 S41을 받기 전에 E41을 보내지 않는다. 새 STM32는 이전 시험 명령을 계속 거부한다.
- ESP32는 송신 대기 50 ms, TEL 나이와 보드 시각 차이 250 ms, 다음 응답 대기 300 ms에 이르면 해당 확인을 인정하지 않는다. STM32는 응답이 갱신되지 않으면 500 ms 이후 다음 공지에서 상대 번호를 지운다. 화면도 같은 공지로 확인 시간을 연장하지 않는다.
- `FORMAT`은 형식, `ORDER`는 중복·역행, `MISMATCH`는 상대나 확인 번호 불일치다. `STALE`은 기한 만료다. 수신을 회복해도 새 왕복을 마쳐야 다시 양쪽 확인이 뜬다. STM32 표식 변경이나 TEL 시각 역행으로 `RESTART`가 뜨면 해당 ESP32 기동 동안 확인을 잠근다.
- 기동 공지는 응답·TEL·자이로·K1보다 뒤에 보낸다. 이미 송신을 시작한 한 줄은 끝까지 보낸다. 수신 중인 줄이나 처리할 바이트가 있으면 다음 공지를 미루고, 정지 요청이 들어오면 예약한 회신을 취소한다. 통신 상태가 어떻든 구동 차단은 유지한다.

<a id="p41-1"></a>

## 1. sensor41_write · sensor41_read

**역할**　두 보드가 같은 순서와 크기로 기동 정보를 쓰고 읽는다.

**연결**　STM32의 S41과 ESP32의 E41은 STM32 기동 표식, STM32 송신 시각, ESP32 기동 번호, 확인 번호를 공유한다.

**변경**　한 줄의 길이와 필드 개수, 대문자 16진수, SENSOR 표기까지 일치해야 받아들인다. 초기 S41에서만 마지막 두 값이 함께 0일 수 있다.

**교체 범위**　[공용 폴더](../../shared/)에 `shared/sensor_pair.h` 새 파일을 만들고 1행부터 아래 전체를 넣어. 기존 헤더는 유지해.

```c
#ifndef TMR_SENSOR_PAIR_H
#define TMR_SENSOR_PAIR_H
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { SENSOR41_LEN = 46, SENSOR41_PERIOD = 200, SENSOR41_WAIT = 150,
       SENSOR41_ECHO = 300, SENSOR41_EXPIRY = 500 };

typedef struct {
    uint32_t stm, ms, esp, round;
} sensor41_t;

static inline int sensor41_write(char *out, size_t size, char from, sensor41_t m)
{
    int n = snprintf(out, size, "%c41,SENSOR,%08lX,%08lX,%08lX,%08lX\n",
                     from, (unsigned long)m.stm, (unsigned long)m.ms,
                     (unsigned long)m.esp, (unsigned long)m.round);
    return n == SENSOR41_LEN + 1 && (size_t)n < size ? n : 0;
}

static inline bool sensor41_read(const char *line, size_t len, char from, sensor41_t *out)
{
    if (len != SENSOR41_LEN || line[0] != from || memcmp(line + 1, "41,SENSOR,", 10))
        return false;
    uint32_t v[4] = {0};
    size_t at = 11;
    for (unsigned i = 0; i < 4; ++i) {
        if (i && line[at++] != ',') return false;
        for (unsigned j = 0; j < 8; ++j) {
            unsigned c = (unsigned char)line[at++];
            if (c >= '0' && c <= '9') c -= '0';
            else if (c >= 'A' && c <= 'F') c = c - 'A' + 10U;
            else return false;
            v[i] = v[i] * 16U + c;
        }
    }
    if (!v[0] || (!v[2] != !v[3]) || (from == 'E' && !v[2])) return false;
    *out = (sensor41_t){v[0], v[1], v[2], v[3]};
    return true;
}
#endif
```

<a id="p41-2"></a>

## 2. uart_mvp_note_boot 선언

**역할**　센서 전용 UART 모듈이 기동 표식을 한 번 받도록 선언한다.

**연결**　k1_service_poll이 검증을 마친 첫 블록에서 호출한다.

**변경**　기존 K1 함수와 같은 조건부 선언 안에 둔다.

**교체 범위**　[stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h 원본 10~10행](../../stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h#L10-L10). `void uart_mvp_queue_k1(const k1_voltage_report_t *sample);` 한 줄 교체해. 바로 위 9행과 아래 11행은 유지해.

```c
void uart_mvp_note_boot(uint32_t tag);
void uart_mvp_queue_k1(const k1_voltage_report_t *sample);
```

<a id="p41-3"></a>

## 3. k1_service_poll

**역할**　완료된 DMA 절반이 아직 읽을 수 있는 상태인지 확인하고 일곱 채널의 합계를 구한다.

**연결**　첫 블록의 기준 전압과 왼쪽 전류 원시 표본 32쌍을 섞어 UART에 표식을 한 번 전달한다.

**변경**　초기화 단서를 얻기 위해 첫 블록에서만 64개 값을 추가로 읽는다. 다시 읽기 가능 여부를 확인한 뒤 표식을 공개하며 기존 전압·전류·온도 합산 구간은 유지한다. 같은 표식이 다시 나올 수 있어 시각과 응답 번호도 검사한다.

**교체 범위**　[stm32_uart_mvp/Core/Src/k1_runtime.inc 원본 159~162행](../../stm32_uart_mvp/Core/Src/k1_runtime.inc#L159-L162). `if (!k1_half_readable(done)) {`부터 `}`까지 교체해. 바로 위 158행과 아래 163행은 유지해.

```c
  if (!k1_half_readable(done)) {
    k1_stop_sampling(done.seq, now, "block_changed");
    return;
  }
  if (done.seq == 1U) {
    uint32_t tag = 2166136261U ^ done.ms;
    uint32_t base = done.half * ADC_BENCH_HALF_SAMPLES;
    for (uint32_t j = 0; j < 32U && j < ADC_BENCH_SCANS_PER_HALF; ++j) {
      uint32_t i = base + j * ADC_BENCH_CHANNELS;
      uint32_t reference = s_adc_dma_raw[i + ADC_SLOT_VREFINT];
      uint32_t current = s_adc_dma_raw[i + ADC_SLOT_PC0];
      tag = (tag ^ (reference << 16) ^ current) * 16777619U;
    }
    if (k1_capture_error()) {
      k1_stop_sampling(done.seq, HAL_GetTick(), "adc_or_dma_error");
      return;
    }
    if (!k1_half_readable(done)) {
      k1_stop_sampling(done.seq, HAL_GetTick(), "block_changed");
      return;
    }
    uart_mvp_note_boot(tag);
  }
```

<a id="p41-4"></a>

## 4. uart_mvp_init

**역할**　STM32의 UART 상태와 송신 대기열을 초기화한다.

**연결**　메인 초기화에서 센서 수집을 시작하기 전에 호출한다.

**변경**　기동마다 이전 응답과 발행 시각을 폐기한다.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c 원본 2191~2193행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2191-L2193). `#if TMR_K1_RUNTIME_ENABLED`부터 `#endif`까지 교체해. 바로 위 2190행과 아래 2194행은 유지해.

```c
#if TMR_K1_RUNTIME_ENABLED
    memset(&pair41, 0, sizeof pair41);
    s_tx_k1_len = 0U;
#endif
```

<a id="p41-5"></a>

## 5. handle_line · DISARM

**역할**　정상 PING과 DISARM을 처리할 때 통신 동기 상태를 갱신한다.

**연결**　기존 switch의 handle_disarm이 뒤에서 정지 처리와 ACK를 담당한다.

**변경**　DISARM을 받으면 미완료 교환과 이전 ESP32 정보를 폐기한다. 기존 정지 경로를 끝까지 실행한다.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c 원본 2158~2159행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2158-L2159). `if (frame.type == UART_FRAME_TYPE_PING || frame.type == UART_FRAME_TYPE_DISARM)`부터 `link_synced = true;`까지 교체해. 바로 위 2157행과 아래 2160행은 유지해.

```c
    if (frame.type == UART_FRAME_TYPE_PING || frame.type == UART_FRAME_TYPE_DISARM)
        link_synced = true;
    if (frame.type == UART_FRAME_TYPE_DISARM) pair41_clear();
```

<a id="p41-6"></a>

## 6. handle_line · E41

**역할**　완성된 UART 한 줄을 종류별로 분기한다.

**연결**　센서 전용 구성에서만 기동 응답을 소비하고 나머지는 기존 프레임 파서로 넘긴다.

**변경**　기동 응답이 명령 순번, ARM, 구동 시간 제한을 변경하지 않게 분리한다.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c 원본 2121~2121행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2121-L2121). `parse_result = uart_frame_parse(line, line_len, &frame);` 한 줄 교체해. 바로 위 2120행과 아래 2122행은 유지해.

```c
#if TMR_K1_RUNTIME_ENABLED
    if (line_len >= 3U && !memcmp(line, "E41", 3U)) {
        pair41_receive(line, line_len, HAL_GetTick());
        return;
    }
#endif
    parse_result = uart_frame_parse(line, line_len, &frame);
```

<a id="p41-7"></a>

## 7. uart_tx_poll

**역할**　선로가 비면 응답, TEL, 자이로, K1 순서로 전송할 한 줄을 선택한다.

**연결**　기존 항목이 없을 때만 pair41_offer가 공용 송신 버퍼에 한 줄을 채운다.

**변경**　기동 교환이 정지 응답 자리를 차지하지 않게 한다. 송신 중인 한 줄은 기존 방식대로 마친다.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c 원본 454~458행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L454-L458). `}`부터 `}`까지 교체해. 바로 위 453행과 아래 459행은 유지해.

```c
    }
    else {
        length = pair41_offer((char *)s_tx_frame, sizeof s_tx_frame, now_ms);
        if (!length) return;
    }
#else
    else{
        return;
    }
#endif
```

<a id="p41-8"></a>

## 8. uart_mvp_note_boot · pair41_clear · pair41_offer · pair41_receive

**역할**　기동 표식과 최신 송신 시각, 확인한 ESP32 번호를 메인 루프에서 관리한다.

**연결**　ADC가 표식을 주고 송신기가 S41을 보낸다. 같은 표식과 시각을 되돌려 준 E41만 다음 S41에 반영한다.

**변경**　같은 요청은 한 번만 소비한다. 잘못된 응답, 지연, 번호 역행, 만료 시 이전 확인값을 폐기한다. 정지·모터·기존 명령 상태는 여기서 변경하지 않는다.

**교체 범위**　[stm32_uart_mvp/Core/Src/uart_mvp_protocol.c 원본 323~324행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L323-L324). `#if TMR_K1_RUNTIME_ENABLED`부터 `/* Main-loop producer and consumer. Only s_tx_frame is owned by the UART ISR. */`까지 교체해. 바로 위 322행과 아래 325행은 유지해.

```c
#if TMR_K1_RUNTIME_ENABLED
#include "../../../shared/sensor_pair.h"

static struct {
    sensor41_t msg;
    uint32_t confirmed_ms;
    bool pending, sent;
} pair41;

void uart_mvp_note_boot(uint32_t tag)
{
    if (!pair41.msg.stm) pair41.msg.stm = tag ? tag : 1U;
}

static void pair41_clear(void)
{
    pair41.msg.esp = pair41.msg.round = 0U;
    pair41.pending = false;
}

static uint16_t pair41_offer(char *out, size_t size, uint32_t now)
{
    sensor41_t *m = &pair41.msg;
    if (!link_synced || !m->stm || s_line_len || s_rx_desync_pending ||
        s_rx_line_mode != UART_RX_COLLECT || ring_buffer_available(&s_rx_rb) ||
        (pair41.sent && now - m->ms < SENSOR41_PERIOD)) return 0U;
    if (m->esp && now - pair41.confirmed_ms >= SENSOR41_EXPIRY) pair41_clear();
    m->ms = now;
    int length = sensor41_write(out, size, 'S', *m);
    pair41.sent = pair41.pending = length > 0;
    return (uint16_t)length;
}

static void pair41_receive(const char *line, size_t len, uint32_t now)
{
    sensor41_t echo;
    sensor41_t *m = &pair41.msg;
    if (!pair41.pending || now - m->ms >= SENSOR41_WAIT ||
        !sensor41_read(line, len, 'E', &echo) ||
        echo.stm != m->stm || echo.ms != m->ms ||
        (m->esp && (echo.esp != m->esp || echo.round <= m->round))) {
        pair41_clear();
        return;
    }
    pair41.pending = false;
    pair41.confirmed_ms = now;
    *m = echo;
}

/* Main-loop producer and consumer. Only s_tx_frame is owned by the UART ISR. */
```

<a id="p41-9"></a>

## 9. stm_uart_dispatch

**역할**　UART 소유 작업이 다음 전송을 결정한다.

**연결**　기존 preview_step이 중단을 먼저 처리한 뒤 기동 응답을 검토한다.

**변경**　정지 요청이 있거나 시험 처리 중이면 E41을 보내지 않는다.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c 원본 2588~2589행](../../esp32_wifi_link/main/wifi_link_main.c#L2588-L2589). `preview_step();`부터 `return;`까지 교체해. 바로 위 2587행과 아래 2590행은 유지해.

```c
    preview_step();
    pair41_send();
    return;
```

<a id="p41-10"></a>

## 10. stm_uart_handle_line · TEL 시각

**역할**　새 TEL을 저장하기 전에 STM32 보드 시각을 비교한다.

**연결**　기존 자이로·K1 무효화와 같은 잠금 안에서 기동 확인도 취소한다.

**변경**　정상적인 32비트 순환은 유지한다. 시각이 뒤로 가면 이전 표식과 응답을 재사용하지 않는다.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c 원본 2455~2459행](../../esp32_wifi_link/main/wifi_link_main.c#L2455-L2459). `if (s_stm_telemetry.valid &&`부터 `}`까지 교체해. 바로 위 2454행과 아래 2460행은 유지해.

```c
    if (s_stm_telemetry.valid &&
        (uint32_t)(parsed.t_ms - s_stm_telemetry.t_ms) > INT32_MAX) {
        pair41_drop_locked("RESTART");
        s_stm_gyro.valid = false;
        s_stm_k1 = (stm_k1_t){0};
    }
```

<a id="p41-11"></a>

## 11. pair41_accept · pair41_send · stm_uart_handle_line

**역할**　UART 수신 작업이 센서 전용 상대를 확인하고 다음 회신 한 줄을 예약한다.

**연결**　새 S41과 최근 TEL을 대조한 뒤 E41로 ESP32 기동 번호와 매번 증가하는 확인 번호를 보낸다. 다음 S41에서 두 번호가 모두 일치해야 확인된다.

**변경**　초기 공지 한 장으로 성공을 표시하지 않는다. 중복·만료·재기동·다른 상대·부분 송신을 구분한다. 실제 쓰기는 잠금 밖에서 하며 기존 명령 번호와 송신 대기열을 공유하지 않는다.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c 원본 2403~2406행](../../esp32_wifi_link/main/wifi_link_main.c#L2403-L2406). `#endif`부터 `{`까지 교체해. 바로 위 2402행과 아래 2407행은 유지해.

```c
static void pair41_accept(const char *line)
{
    sensor41_t in;
    bool ok = sensor41_read(line, strlen(line), 'S', &in);
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    uint64_t now = wifi_control_now();
    const stm_telemetry_t *t = &s_stm_telemetry;
    const char *reason = NULL;
    if (pair41.restart) reason = "RESTART";
    else if (!ok) reason = "FORMAT";
    else if (!s_boot_id || s_stm_startup.state != STM_STARTUP_READY) reason = "STARTUP";
    else if (!t->valid || now < t->rx_ms || now - t->rx_ms >= WIFI_CONTROL_TEL_MS ||
             (in.ms - t->t_ms >= 250U && t->t_ms - in.ms >= 250U)) reason = "STALE";
    else if (pair41.stm && in.stm != pair41.stm) reason = "RESTART";
    else if (pair41.stm && (in.ms == pair41.ms || in.ms - pair41.ms > INT32_MAX))
        reason = "ORDER";
    else if (in.esp && (in.esp != s_boot_id || !pair41.waiting || in.round != pair41.round))
        reason = "MISMATCH";
    else if (in.esp && (now < pair41.sent || now - pair41.sent >= SENSOR41_ECHO))
        reason = "STALE";
    else if (pair41.round == UINT32_MAX) reason = "EXHAUSTED";

    if (reason) {
        pair41_drop_locked(reason);
    } else {
        pair41.stm = in.stm;
        pair41.ms = in.ms;
        pair41.state = in.esp ? "MATCH" : "CHECK";
        pair41.received = now;
        pair41.waiting = false;
        pair41.queued = true;
    }
    xSemaphoreGive(s_stm_lock);
}

static void pair41_send(void)
{
    char line[SENSOR41_LEN + 2];
    int n = 0;
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    uint64_t now = wifi_control_now();
    if (pair41.queued) {
        pair41.queued = false;
        if (s_stm_startup.state != STM_STARTUP_READY || preview_owner.stop_requested ||
            bench_trial_active() || now < pair41.received ||
            now - pair41.received >= WIFI_CONTROL_QUEUE_MS) {
            pair41_drop_locked("CANCEL");
        } else {
            sensor41_t out = {pair41.stm, pair41.ms, s_boot_id, ++pair41.round};
            n = sensor41_write(line, sizeof line, 'E', out);
            if (n) {
                pair41.waiting = true;
                pair41.sent = now;
            } else {
                pair41_drop_locked("TX");
            }
        }
    }
    xSemaphoreGive(s_stm_lock);
    if (n && uart_write_bytes(STM_UART_PORT, line, (size_t)n) != n) {
        xSemaphoreTake(s_stm_lock, portMAX_DELAY);
        pair41_drop_locked("TX");
        xSemaphoreGive(s_stm_lock);
    }
}
#endif

static void stm_uart_handle_line(const char *line)
{
#if TMR_ESP_DUTY_BENCH_ENABLED
    if (!strncmp(line, "S41", 3U)) {
        pair41_accept(line);
        return;
    }
#endif
```

<a id="p41-12"></a>

## 12. k1_clear

**역할**　통신 오류가 생겼을 때 최근 K1 표본을 무효화한다.

**연결**　UART 수신 오류와 불완전한 줄 처리 경로에서 호출된다.

**변경**　전압을 지우면서 이전 기동 응답을 함께 폐기한다.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c 원본 2165~2167행](../../esp32_wifi_link/main/wifi_link_main.c#L2165-L2167). `xSemaphoreTake(s_stm_lock, portMAX_DELAY);`부터 `xSemaphoreGive(s_stm_lock);`까지 교체해. 바로 위 2164행과 아래 2168행은 유지해.

```c
    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    s_stm_k1 = (stm_k1_t){0};
    pair41_drop_locked("RX");
    xSemaphoreGive(s_stm_lock);
```

<a id="p41-13"></a>

## 13. status_json · 확인 결과

**역할**　상태 JSON의 끝에 기동 결과와 K1 전압을 넣는다.

**연결**　통신 기동 단계와 C-41 응답 결과를 분리해서 브라우저와 PC에 보낸다.

**변경**　최근 응답과 TEL이 오래되면 확인 상태를 지운다. 이전 운전 화면 구성을 위한 분기는 보존한다.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c 원본 365~369행](../../esp32_wifi_link/main/wifi_link_main.c#L365-L369). `size_t offset = (size_t)length - 1U;`부터 `return k1_append_json(json, capacity, offset + (size_t)more, &k1, uptime_ms, tel.t_ms, fresh);`까지 교체해. 바로 위 364행과 아래 370행은 유지해.

```c
    size_t offset = (size_t)length - 1U;
#if TMR_ESP_DUTY_BENCH_ENABLED
    const char *state = peer.state ? peer.state : "WAIT";
    uint64_t age = uptime_ms - peer.received;
    if (!strcmp(state, "MATCH") || !strcmp(state, "CHECK")) {
        if (strcmp(startup_state, "READY")) state = "STARTUP";
        else if (!fresh || age_ms >= WIFI_CONTROL_TEL_MS || age >= SENSOR41_ECHO)
            state = "STALE";
    }
    int more = snprintf(json + offset, capacity - offset,
        ",\"startup_reason\":\"%s\",\"pair41\":{\"mode\":\"SENSOR\",\"state\":\"%s\","
        "\"stm\":%" PRIu32 ",\"ms\":%" PRIu32 ",\"age_ms\":%" PRIu64 ",\"drive\":false}}",
        startup_detail, state, peer.stm, peer.ms, age);
#else
    int more = snprintf(json + offset, capacity - offset,
                        ",\"startup_reason\":\"%s\"}", startup_detail);
#endif
    if (more < 0 || (size_t)more >= capacity - offset) return -1;
    return k1_append_json(json, capacity, offset + (size_t)more, &k1, uptime_ms, tel.t_ms, fresh);
```

<a id="p41-14"></a>

## 14. status_json · 스냅샷

**역할**　HTTP와 WebSocket에 보낼 값을 같은 시점에 복사한다.

**연결**　UART 작업이 갱신하는 기동 정보와 기존 TEL·K1을 같은 잠금 아래 읽는다.

**변경**　잠금 해제 뒤 문자열을 만들 때 수신 중인 원본에 다시 접근하지 않는다.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c 원본 285~286행](../../esp32_wifi_link/main/wifi_link_main.c#L285-L286). `const char *startup_detail = s_stm_startup_detail;`부터 `xSemaphoreGive(s_stm_lock);`까지 교체해. 바로 위 284행과 아래 287행은 유지해.

```c
    const char *startup_detail = s_stm_startup_detail;
#if TMR_ESP_DUTY_BENCH_ENABLED
    const pair41_peer_t peer = pair41;
#endif
    xSemaphoreGive(s_stm_lock);
```

<a id="p41-15"></a>

## 15. pair41_peer_t · pair41_drop_locked

**역할**　ESP32가 받은 STM32 기동 표식과 마지막 송신 정보를 보관한다.

**연결**　수신 처리와 상태 JSON이 공유한다. drop 함수는 호출자가 s_stm_lock을 잡은 상태에서만 쓴다.

**변경**　실패한 응답과 예약은 버리고 확인 번호는 계속 증가시킨다. 재기동을 감지하면 이번 ESP32 기동 동안 재확인을 잠근다.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c 원본 262~262행](../../esp32_wifi_link/main/wifi_link_main.c#L262-L262). `#include "k1_telemetry.inc"` 한 줄 교체해. 바로 위 261행과 아래 263행은 유지해.

```c
#include "k1_telemetry.inc"
#include "../../shared/sensor_pair.h"

typedef struct {
    uint32_t stm, ms, round;
    uint64_t received, sent;
    const char *state;
    bool waiting, queued, restart;
} pair41_peer_t;
static pair41_peer_t pair41;

static void pair41_drop_locked(const char *reason)
{
    pair41.waiting = pair41.queued = false;
    if (!strcmp(reason, "RESTART")) pair41.restart = true;
    pair41.state = pair41.restart ? "RESTART" : reason;
}
```

<a id="p41-16"></a>

## 16. STATUS_JSON_SIZE · C-41 관측 전용 설정

**역할**　상태 메시지 버퍼 크기와 이번 시험의 출력 금지를 정한다.

**연결**　상태 전송과 공중 시험의 화면·입력·UART 선택부에서 사용한다.

**변경**　기동 정보를 넣을 공간을 추가한다. 관측 전용 설정에서 기존 운전 시험을 선택하지 못하게 한다.

**교체 범위**　[esp32_wifi_link/main/wifi_link_main.c 원본 45~45행](../../esp32_wifi_link/main/wifi_link_main.c#L45-L45). `#define STATUS_JSON_SIZE 1280U` 한 줄 교체해. 바로 위 44행과 아래 46행은 유지해.

```c
#define STATUS_JSON_SIZE 1408U
#define TMR_C41_SENSOR_ONLY 1U
```

<a id="p41-17"></a>

## 17. preview_select_locked

**역할**　버튼에서 온 요청의 조작권과 선택 순서를 검사한다.

**연결**　WebSocket에서 요청을 직접 보내도 소유권을 발급하기 전에 거부한다.

**변경**　현재 모드에서 시험 예약을 만들지 않는다. 기존 정지 경로는 유지한다.

**교체 범위**　[esp32_wifi_link/main/bench/bench_owner.inc 원본 52~52행](../../esp32_wifi_link/main/bench/bench_owner.inc#L52-L52). `if (preview_owner.used || !preview_session_locked(s, boot, session, request)) return false;` 한 줄 교체해. 바로 위 51행과 아래 53행은 유지해.

```c
    if (TMR_C41_SENSOR_ONLY || preview_owner.used ||
        !preview_session_locked(s, boot, session, request)) return false;
```

<a id="p41-18"></a>

## 18. begin_bench_trial

**역할**　UART 작업이 실행 직전 시험 계획과 상태를 대조한다.

**연결**　preview_step이 호출하며 성공해야 시험 순번을 확보한다.

**변경**　오래된 선택 요청이 남아 있어도 시험 번호를 할당하지 않는다.

**교체 범위**　[esp32_wifi_link/main/bench/bench_trial.inc 원본 110~110행](../../esp32_wifi_link/main/bench/bench_trial.inc#L110-L110). `if (!exclusive || dp.phase != DP_IDLE || s_stm_startup.state != STM_STARTUP_READY ||` 한 줄 교체해. 바로 위 109행과 아래 111행은 유지해.

```c
    if (TMR_C41_SENSOR_ONLY || !exclusive || dp.phase != DP_IDLE ||
        s_stm_startup.state != STM_STARTUP_READY ||
```

<a id="p41-19"></a>

## 19. pv_snapshot

**역할**　브라우저 준비 상태와 입력용 티켓 발급 조건을 계산한다.

**연결**　상태 전송 때 기동과 정지 상태를 읽어 화면의 준비 가능 여부를 결정한다.

**변경**　통신 READY와 전압 정상 여부에 관계없이 관측 전용 화면을 WAIT로 둔다.

**교체 범위**　[esp32_wifi_link/main/bench/bench_web.inc 원본 110~110행](../../esp32_wifi_link/main/bench/bench_web.inc#L110-L110). `const bool ready=fresh && t->encoder_valid && telemetry_is_stopped(t) && !strcmp(t->state,"DISARMED");` 한 줄 교체해. 바로 위 109행과 아래 111행은 유지해.

```c
    const bool ready=!TMR_C41_SENSOR_ONLY && fresh && t->encoder_valid &&
                     telemetry_is_stopped(t) && !strcmp(t->state,"DISARMED");
```

<a id="p41-20"></a>

## 20. k1Panel.update

**역할**　새 상태를 받을 때 기동 확인 결과와 두 보드 번호를 표시하고 화면 만료 시각을 정한다.

**연결**　status_json의 pair41과 기존 boot_id를 사용한다. 기존 K1 전압 표시 기한은 그대로 유지한다.

**변경**　서로 응답을 확인해도 구동 차단을 명시한다. 브라우저 수신이 멎으면 확인 문구를 지운다. 같은 공지를 다시 받아도 만료는 늦추지 않는다.

**교체 범위**　[esp32_wifi_link/main/ui/k1_panel.inc 원본 45~52행](../../esp32_wifi_link/main/ui/k1_panel.inc#L45-L52). `"  let linkTimer;\n"`부터 `"    linkTimer=setTimeout(()=>{link.textContent='상태 갱신 대기'},1000);\n"`까지 교체해. 바로 위 44행과 아래 53행은 유지해.

```c
    "  let linkTimer, pairId='', pairEnd=0;\n"
    "  function update(data){\n"
    "    clearTimeout(linkTimer);\n"
    "    const startupWhy=data.startup_reason;\n"
    "    const err=data.stm_connected&&!data.stm_stale&&u32(data.err)?data.err:'—';\n"
    "    link.textContent='기동 '+(data.startup_state||'—')+' · err '+err+\n"
    "      (startupWhy&&startupWhy!=='-'?' · 최근 사유 '+startupWhy:'');\n"
    "    const p=data.pair41;\n"
    "    let wait=1000;\n"
    "    if(p&&p.mode==='SENSOR'&&p.drive===false){\n"
    "      const labels={WAIT:'상대 공지 대기',CHECK:'회신 확인 중',MATCH:'양쪽 확인',\n"
    "        RESTART:'재기동 감지',ORDER:'순서 오류',STALE:'기한 만료',MISMATCH:'응답 불일치',\n"
    "        FORMAT:'형식 불일치',TX:'송신 오류',RX:'수신 오류',CANCEL:'취소',\n"
    "        STARTUP:'기동 확인 대기',EXHAUSTED:'번호 소진'};\n"
    "      let match=p.state==='MATCH'&&data.startup_state==='READY'&&data.stm_connected===true&&\n"
    "        data.stm_stale===false&&u32(p.ms)&&u32(p.stm)&&p.stm&&u32(data.boot_id)&&data.boot_id&&\n"
    "        u32(p.age_ms)&&p.age_ms<300&&u32(data.stm_age_ms)&&data.stm_age_ms<250;\n"
    "      if(match){\n"
    "        const id=[data.boot_id,p.stm,p.ms].join('/'), now=performance.now();\n"
    "        const until=now+Math.min(300-p.age_ms,250-data.stm_age_ms);\n"
    "        pairEnd=id===pairId?Math.min(pairEnd,until):until;pairId=id;\n"
    "        match=pairEnd>now;if(match)wait=pairEnd-now;\n"
    "      }\n"
    "      const name=p.state==='MATCH'&&!match?'STALE':p.state;\n"
    "      link.textContent+=' · 센서 전용 · 구동 차단 · '+(Object.hasOwn(labels,name)?labels[name]:'대기');\n"
    "      if(match)link.textContent+=' · STM '+p.stm+' / ESP '+data.boot_id;\n"
    "    }\n"
    "    linkTimer=setTimeout(()=>{link.textContent='상태 갱신 대기'},wait);\n"
```

<a id="p41-21"></a>

## 21. k1Panel 제목

**역할**　두 화면이 공유하는 전압 관측 영역의 제목이다.

**연결**　브라우저가 새 펌웨어 화면을 받았는지 사용자가 구분할 수 있다.

**변경**　C-41 표시를 추가한다. 측정 주체는 계속 STM32다.

**교체 범위**　[esp32_wifi_link/main/ui/k1_panel.inc 원본 14~14행](../../esp32_wifi_link/main/ui/k1_panel.inc#L14-L14). `"<div class=\"k-top\"><strong>K1 전압 관측 · C-39</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"` 한 줄 교체해. 바로 위 13행과 아래 15행은 유지해.

```c
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-41</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
```

<a id="check41"></a>

## 입력 후 확인

**여기까지 입력했으면 저장하고 멈춰 줘.** 새 파일 1개와 기존 파일 8개가 대상이야. `main.c`, `main.h`, 핀·타이머 설정과 차체 배선은 변경하지 않아. 확인 요청을 받으면 내가 실제 저장본을 다시 읽고 아래 검사를 진행할게.

[PC 검사기](check.py)는 변경 전이면 마크다운 21개 구간을 임시 복사본에만 적용해. 모두 입력했으면 저장된 내용으로 검사해. 파일 일부만 바뀌었거나 공백을 포함해 교체안과 다르면 해당 경로를 보고하고 멈춘다. 이때는 원본을 덮어쓰지 않고 내가 차이를 대조할게.

`03_Firmware`의 상위 프로젝트 폴더에서 실행할 명령이야.

```bash
python3 -B 03_Firmware/tests/sensor_link_c41/check.py
```

| 검사 | 통과 기준 |
|---|---|
| 코드 대조 | 21개 구간의 순서·원본 범위·최종 9개 파일 내용이 일치 |
| 센서와 정지 | 정상 K1·전류·온도 기록 유지, 모터 출력 차단, 기동 공지와 정지 명령이 겹칠 때 정지 응답 우선 |
| 기동 교환 | 정상 회신이 돌아올 때만 MATCH, 잘못된 입력·오래된 값·구버전·재기동은 확인 보류 |
| 브라우저 | 센서 전용·구동 차단·양쪽 확인, 새 공지가 끊기면 확인 표시 만료. 좌우 전압이 모두 높고 정지해 있어도 시험 선택 거부 |

**PC 결과**　마크다운을 적용한 임시 복사본에서 353건이 통과했어. 이전 299건에 [C-41 검사](test_c41.py) 54건을 더했어. C-38·40의 ESP32 선택 검사는 기존 설정과 C-41의 결과를 구분해. C-41에서는 과거 선택이 허용됐던 조건에서도 WAIT·IDLE이어야 해.

STM32와 ESP32의 UART 코드를 PC에서 실행해 메시지를 서로 전달하고 브라우저를 확인했어. 이후 USB 단독 시험에서 새 ESP32 기동의 응답 189건 모두 센서 전용 MATCH와 구동 차단이 확인됐어. 전원 순서별 UART 오류, 기동 표식 충돌 빈도, 최악 지연과 실제 부하 동작은 아직 미확인이야.
