# C-39 · STM32와 ESP32의 기동 통신 복구, UART 오류 분류, USB 센서 기록

**입력용 교체안** · 2026-12-24 · STM32 C-32와 ESP32 C-25가 기준이야. 지금은 아래 5개 파일만 편집하고 저장해. 보드 전원과 모터 B+선은 분리 상태를 유지해. 두 보드 빌드와 다운로드는 저장본 대조 후 별도로 진행해.

## 입력 순서

| 순서 | 보드와 파일 | 이번에 바꾸는 부분 |
|---|---|---|
| 1 | STM32 [uart_mvp_protocol.h](../../stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h) | 공통 출력 함수 선언 |
| 2~10 | STM32 [uart_mvp_protocol.c](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c) | 수신 핀 대기, 손상된 바이트 처리, 오류 원인 집계, 전압 기록 형식 공유 |
| 11~12 | STM32 [main.c](../../stm32_uart_mvp/Core/Src/main.c) | 같은 ADC 블록의 전압·전류·온도 기록을 USB로 송신 |
| 13~21 | ESP32 [wifi_link_main.c](../../esp32_wifi_link/main/wifi_link_main.c) | 늦게 기동한 상대 확인, 재시도 1회, 실패 사유 공개 |
| 22~23 | ESP32 [ui/k1_panel.inc](../../esp32_wifi_link/main/ui/k1_panel.inc) | 브라우저에 기동 단계·최근 사유·누적 오류 표시 |

**파일별로 아래쪽 줄부터 교체하도록 번호를 매겼어.** 1번부터 따라가면 아직 교체하지 않은 원본 줄 번호가 유지돼. 같은 문장이 여러 곳에 있으니 함수 이름과 앞뒤 코드도 같이 봐 줘. 코드 블록 안의 내용만 바꿔. 중간에 아직 입력하지 않은 선언 때문에 편집기에 오류가 표시될 수 있어. `k1_runtime.inc`와 타이머 설정은 그대로야.

## 무엇을 해결하는가

- **ESP32가 먼저 준비된 경우**　[C-36 첫 연결 응답](../../../assets/logs/pcb_design/2026-12-22_first_board/sensors_c36/status.jsonl#L3)에서 ESP32 기동 시각은 3,419 ms, STM32 시각은 283 ms였어. 첫 TEL을 받은 시점에 이미 `FAILED`였고 이후에도 유지됐어. 기존 코드는 동기화 후 DISARM 응답을 500 ms씩 최대 세 번 기다려. 상대가 그 뒤에 켜지면 TEL을 받아도 절차가 끝나 있어.
- **STM32가 먼저 준비된 경우**　[C-28 C 구간](../k1_voltage_c28/README.md)에서 통신은 `READY`였고 처음부터 `err=1198`이었어. 이전 기록에는 원인별 숫자가 없어. USB 인식 간격은 전원 투입 시각 차이를 확정하지 못해. PA10이 기동 중 LOW로 유지되는 경우는 PC에서 시험한 가설이야. 실제 발생 원인은 새 기록으로 구분해야 해.
- **USB 기록 누락**　[C-38 대조](../../../docs/verification/61_Sensor_Drive_C38_2026-12-24_ko.md)에서 전류 622블록 중 브라우저 조회 자료와 K1을 대조할 수 있던 블록은 414개였어. STM32가 J7·J8 전압, J3·J4 전류 센서 출력, J5·J6 온도 입력을 측정해. ESP32는 STM32가 보낸 전압과 상태를 화면에 표시해. 이제 PC는 STM32 USB에서 직접 같은 순번과 시각의 값을 받을 수 있어.

## 기동 상태와 구동 차단

정상 경로는 `SETTLE → SYNC_WAIT → WAIT_DISARM_ACK → WAIT_PONG → READY`야. 첫 응답 확인에서 시도를 소진하면 ESP32는 `WAIT_LINK`로 가. 여기서 별도 명령을 반복하지 않아.

1. 대기 진입 후 새로 받은 정상 TEL 두 건이 필요해. 상태는 DISARMED 또는 FAULT이고 엔코더가 유효해야 해. 명령 속도와 좌우 PWM·속도가 모두 0이어야 해. 두 건의 보드 시각과 수신 시각은 각각 전진하고 간격은 250 ms 미만이어야 해.
2. 조건을 만족하면 ESP32가 새 명령 번호로 기동 절차를 한 번만 다시 시작해. 해당 번호의 DISARM ACK와 PONG을 모두 받아야 READY야. 재시도까지 만료되거나 송수신 자체가 실패하면 FAILED에 머물러. 새 TEL이 없으면 WAIT_LINK에서 계속 기다려.
3. 통신이 복구되면 브라우저에 READY와 직전 실패 사유가 함께 남아. STM32의 누적 `err`도 보존해. **READY는 통신 확인 결과야.** 센서 전용 STM32는 기존대로 PWM 시작을 생략하고 ARM과 구동 명령을 거부해.


## 1. uart_mvp_protocol.h · K1 기록과 UART 진단 함수 선언

**역할**　ADC 수집부와 UART 처리부가 공유하는 함수 원형을 선언해.

**연결**　main.c는 USB용 문자열을 요청하고 uart_mvp_protocol.c가 두 함수를 정의해.

**변경**　기존 K1 전송 선언을 남기고, 같은 형식을 USB에도 쓰는 함수와 오류 내역을 읽는 함수를 추가해.

**교체 범위**　[uart_mvp_protocol.h 원본 10행](../../stm32_uart_mvp/Core/Inc/uart_mvp_protocol.h#L10-L10)의 `void uart_mvp_queue_k1(const k1_voltage_report_t *sample);` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `#include "k1_voltage.h"` / `#endif` 순서야.

```c
void uart_mvp_queue_k1(const k1_voltage_report_t *sample);
int uart_mvp_format_k1(char *out, unsigned size, const k1_voltage_report_t *sample);
int uart_mvp_format_diag(char *out, unsigned size, uint32_t now);
```

## 2. uart_mvp_protocol.c · uart_mvp_process()

**역할**　메인 루프에서 송수신, 정지 판단과 상태 전송을 처리해.

**연결**　main.c가 매 회차 호출하고 RX 대기 중일 때만 아래에서 정의할 link_rx_poll()이 동작해.

**변경**　송신 처리 앞에서 RX 핀 대기를 한 번 확인해. 기다리는 동안에도 기존 정지 검사와 TEL 전송을 진행해.

**교체 범위**　[uart_mvp_protocol.c 원본 2346~2347행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2346-L2347)의 `void uart_mvp_process(void){`부터 `uart_tx_poll();`까지 양 끝을 포함해 2줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `}` / `#if TMR_DUTY_BENCH_ENABLED` 순서야.

```c
void uart_mvp_process(void){
#if TMR_K1_RUNTIME_ENABLED
    link_rx_poll();
#endif
    uart_tx_poll();
```

## 3. uart_mvp_protocol.c · process_rx()

**역할**　수신한 바이트를 줄 단위로 조립하고 취소·오류·길이 초과를 구분해.

**연결**　uart_mvp_process()가 호출하며 기존 LINE_OVERFLOW 응답을 유지해.

**변경**　허용 길이를 넘긴 줄은 총 오류와 line 항목에 한 번씩 기록해.

**교체 범위**　[uart_mvp_protocol.c 원본 2322행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2322-L2322)의 `s_error_count++;` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `if(s_line_overflow){` / `uart_sendf("ERR,seq=0,type=RX,code=LINE_OVERFLOW\n");` 순서야.

```c
                link_count(LINK_LINE);
```

## 4. uart_mvp_protocol.c · uart_mvp_start_rx() · link_rx_poll() · 수신 콜백

**역할**　USART1에서 한 바이트씩 받고 손상된 입력은 다음 개행까지 폐기해.

**연결**　처음에는 main()이 수신을 요청해. 이후 RX 완료와 오류 콜백이 이어받고, 대기 중에는 메인 루프가 핀 상태를 확인해.

**변경**　센서 전용 기동 중 PA10이 LOW면 입력이 HIGH로 관측된 뒤 10 ms 동안 유지될 때까지 수신 시작만 보류해. 이는 초기 저레벨 반복을 줄이기 위한 후보값이야. HAL이 오류와 수신 완료를 함께 알릴 때는 손상된 바이트를 넣거나 먼저 재무장하지 않아. 오류 콜백이 원인을 보존한 뒤 처리해. 첫 정상 PING 또는 DISARM 이후에는 기동 대기가 개입하지 않아.

**교체 범위**　[uart_mvp_protocol.c 원본 2236~2264행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2236-L2264)의 `void uart_mvp_start_rx(void){`부터 `}`까지 양 끝을 포함해 29줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `}` / `static uint32_t process_rx(uint32_t budget){` 순서야.

```c
static void link_arm_rx(void)
{
    if (HAL_UART_Receive_IT(s_uart, &s_rx_byte, 1) != HAL_OK) {
        link_count(LINK_ARM_ERR);
        s_rx_desync_pending = 1U;
    }
}

#if TMR_K1_RUNTIME_ENABLED
static bool link_wait_low(void)
{
    if (link_synced || HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_10) == GPIO_PIN_SET)
        return false;
    link_waiting = true;
    link_high = false;
    ++link_waits;
    return true;
}

static void link_rx_poll(void)
{
    if (!link_waiting) return;
    uint32_t now = HAL_GetTick();
    if (HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_10) == GPIO_PIN_RESET) {
        link_high = false;
        return;
    }
    if (!link_high) {
        link_high = true;
        link_high_ms = now;
        return;
    }
    if (now - link_high_ms < 10U) return;
    /* Only while RX interrupts are unarmed. Drain a stale data register. */
    __HAL_UART_CLEAR_OREFLAG(s_uart);
    link_waiting = false;
    link_arm_rx();
}
#endif

void uart_mvp_start_rx(void)
{
    if (s_uart == NULL) return;
#if TMR_K1_RUNTIME_ENABLED
    if (link_wait_low()) return;
#endif
    link_arm_rx();
}

void uart_mvp_on_rx_complete(UART_HandleTypeDef *huart)
{
    if (huart != s_uart) return;
#if TMR_K1_RUNTIME_ENABLED
    /* HAL calls this before ErrorCallback when RXNE and error bits coexist. */
    if (huart->ErrorCode != HAL_UART_ERROR_NONE) return;
#endif
    if (!ring_buffer_push(&s_rx_rb, s_rx_byte)) {
        link_count(LINK_RING);
        s_rx_desync_pending = 1U;
    }
    link_arm_rx();
}

void uart_mvp_on_uart_error(UART_HandleTypeDef *huart)
{
    if (huart != s_uart) return;
    link_count(LINK_IRQ);
    s_rx_desync_pending = 1U;
#if TMR_K1_RUNTIME_ENABLED
    uint32_t flags = huart->ErrorCode;
    if (flags & HAL_UART_ERROR_FE) ++link_fe;
    if (flags & HAL_UART_ERROR_NE) ++link_ne;
    if (flags & HAL_UART_ERROR_ORE) ++link_ore;
    if (flags & HAL_UART_ERROR_PE) ++link_pe;
    if (huart->RxState == HAL_UART_STATE_BUSY_RX) return;
    if (link_wait_low()) return;
    link_arm_rx();
#else
    HAL_UART_Receive_IT(huart, &s_rx_byte, 1);
#endif
}
```

## 5. uart_mvp_protocol.c · uart_mvp_init()

**역할**　프로토콜의 시작 상태를 초기화해.

**연결**　main()이 USART1 수신을 시작하기 전에 한 번 실행해.

**변경**　시작 시점에만 분류 통계를 초기화해. 통신 복구 때는 초기화하지 않아.

**교체 범위**　[uart_mvp_protocol.c 원본 2190행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2190-L2190)의 `s_error_count = 0u;` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `s_last_tel_ms = 0u;` / `s_left_cps = 0;` 순서야.

```c
    s_error_count = 0U;
    for (unsigned i = 0; i < LINK_CAUSES; ++i) link_counts[i] = 0U;
#if TMR_K1_RUNTIME_ENABLED
    link_fe = link_ne = link_ore = link_pe = link_waits = 0U;
    link_synced = link_waiting = link_high = false;
#endif
```

## 6. uart_mvp_protocol.c · handle_line()

**역할**　파싱과 비상정지 검사를 마친 명령을 처리기로 넘겨.

**연결**　process_rx()가 호출하고 기존 switch가 명령별 응답을 결정해.

**변경**　유효한 첫 PING 또는 DISARM을 수신한 시점만 표시해. 이후의 수신 오류에도 구동 차단과 재동기화는 유지해.

**교체 범위**　[uart_mvp_protocol.c 원본 2119행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2119-L2119)의 `switch (frame.type) {` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `#endif` / `case UART_FRAME_TYPE_PING:` 순서야.

```c
#if TMR_K1_RUNTIME_ENABLED
    if (frame.type == UART_FRAME_TYPE_PING || frame.type == UART_FRAME_TYPE_DISARM)
        link_synced = true;
#endif
    switch (frame.type) {
```

## 7. uart_mvp_protocol.c · send_err()

**역할**　잘못된 요청과 거부된 명령의 오류 응답을 만들어.

**연결**　handle_line() 등에서 호출하고 기존 ERR 형식은 유지해.

**변경**　거부 응답 수를 reject로 구분해.

**교체 범위**　[uart_mvp_protocol.c 원본 456행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L456-L456)의 `s_error_count++;` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `static void send_err(uint32_t seq, const char *type, const char *code){` / `uart_sendf("ERR,seq=%lu,type=%s,code=%s,t_ms=%lu\n",` 순서야.

```c
    link_count(LINK_REJECT);
```

## 8. uart_mvp_protocol.c · uart_tx_force_safe()

**역할**　송신 실패 시 구동 출력을 정지시키고 오류 상태를 유지해.

**연결**　송신 대기열과 기한 검사에서 호출해.

**변경**　최초 송신 장애를 tx로 분류해. 정지 처리와 중복 방지 조건은 그대로야.

**교체 범위**　[uart_mvp_protocol.c 원본 321행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L321-L321)의 `s_error_count++;` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `if (s_tx_fault == 0U){` / `}` 순서야.

```c
        link_count(LINK_TX);
```

## 9. uart_mvp_protocol.c · uart_mvp_format_k1() · uart_mvp_queue_k1()

**역할**　K1 전압·상태·사유 한 줄을 만들고 USART1 송신 후보를 갱신해.

**연결**　k1_service_poll()과 USB 기록기가 같은 포맷 함수를 사용해.

**변경**　두 경로가 같은 전압 유효 조건을 적용해. USART1 송신 장애가 있어도 USB에서 원래 판정 결과를 확인할 수 있어.

**교체 범위**　[uart_mvp_protocol.c 원본 297~316행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L297-L316)의 `void uart_mvp_queue_k1(const k1_voltage_report_t *sample)`부터 `}`까지 양 끝을 포함해 20줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `static uint32_t s_tx_k1_ms;` / `#endif` 순서야.

```c
int uart_mvp_format_k1(char *out, unsigned size, const k1_voltage_report_t *sample)
{
    if (!out || !size || !sample || !sample->reason) return -1;
    const char *name = k1_voltage_state_name(sample->state);
    if (!name) return -1;
    const bool valid = sample->state != K1_INVALID && sample->state != K1_STALE &&
                       sample->state != K1_OUT_OF_RANGE &&
                       sample->j7_uv != UINT32_MAX && sample->j8_uv != UINT32_MAX;
    return snprintf(out, size,
        "K1,seq=%lu,ms=%lu,valid=%u,j7_uv=%lu,j8_uv=%lu,state=%s,reason=%s\r\n",
        (unsigned long)sample->seq, (unsigned long)sample->board_ms, valid ? 1U : 0U,
        (unsigned long)(valid ? sample->j7_uv : UINT32_MAX),
        (unsigned long)(valid ? sample->j8_uv : UINT32_MAX),
        name, sample->reason[0] ? sample->reason : "-");
}

void uart_mvp_queue_k1(const k1_voltage_report_t *sample)
{
    s_tx_k1_len = 0U;
    if (s_tx_fault) return;
    int n = uart_mvp_format_k1(s_tx_k1, sizeof s_tx_k1, sample);
    if (n > 0 && (size_t)n < sizeof s_tx_k1) {
        s_tx_k1_len = (uint16_t)n;
        s_tx_k1_ms = sample->board_ms;
    }
}
```

## 10. uart_mvp_protocol.c · link_count() · uart_mvp_format_diag()

**역할**　기존 TEL의 누적 err를 유지하고 원인별 증가량을 따로 보관해.

**연결**　인터럽트와 메인 루프가 같은 카운터를 사용해. USB 진단부는 짧게 복사한 뒤 인터럽트를 복구하고 문자열을 만들어.

**변경**　전체 err와 여섯 원인 합이 일치하도록 갱신해. 한 IRQ에서 여러 비트가 함께 발생할 수 있어 fe·ne·ore·pe는 보조 지표야. waits는 기동 중 저레벨 대기 횟수야.

**교체 범위**　[uart_mvp_protocol.c 원본 151행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L151-L151)의 `static uint32_t s_error_count;` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `static uint32_t s_last_tel_ms;` / `static int32_t s_left_cps;` 순서야.

```c
static volatile uint32_t s_error_count;
enum { LINK_TX, LINK_REJECT, LINK_RING, LINK_IRQ, LINK_LINE, LINK_ARM_ERR, LINK_CAUSES };
static volatile uint32_t link_counts[LINK_CAUSES];

static void link_count(unsigned cause)
{
    uint32_t mask = __get_PRIMASK();
    __disable_irq();
    ++s_error_count;
    ++link_counts[cause];
    __set_PRIMASK(mask);
}

#if TMR_K1_RUNTIME_ENABLED
static volatile uint32_t link_fe, link_ne, link_ore, link_pe, link_waits;
static volatile bool link_synced, link_waiting, link_high;
static uint32_t link_high_ms;

int uart_mvp_format_diag(char *out, unsigned size, uint32_t now)
{
    uint32_t mask = __get_PRIMASK();
    __disable_irq();
    unsigned long total = s_error_count, n[LINK_CAUSES];
    for (unsigned i = 0; i < LINK_CAUSES; ++i) n[i] = link_counts[i];
    unsigned long fe = link_fe, ne = link_ne, ore = link_ore, pe = link_pe, waits = link_waits;
    __set_PRIMASK(mask);
    return snprintf(out, size,
        "LINK_ERR,ms=%lu,err=%lu,tx=%lu,reject=%lu,ring=%lu,irq=%lu,line=%lu,"
        "armerr=%lu,fe=%lu,ne=%lu,ore=%lu,pe=%lu,waits=%lu\r\n",
        (unsigned long)now, total, n[LINK_TX], n[LINK_REJECT], n[LINK_RING],
        n[LINK_IRQ], n[LINK_LINE], n[LINK_ARM_ERR], fe, ne, ore, pe, waits);
}
#endif
```

## 11. main.c · link_diagnostics_process() 송신 순서

**역할**　기존 엔코더·자이로 우선순위를 유지하고 남는 송신 기회에 진단과 센서 묶음을 보내.

**연결**　같은 함수 앞에서 만든 큐를 읽고 huart2의 비동기 송신 함수로 넘겨.

**변경**　약 1초마다 원인별 누적치와 대기·누락 수를 남겨. 전류와 온도 다음으로 같은 블록의 전압을 보내. 송신 요청이 거절되면 센서 묶음을 유지하고 usb_err를 올려. 12번까지 한 번에 수정해.

**교체 범위**　[main.c 원본 790~802행](../../stm32_uart_mvp/Core/Src/main.c#L790-L802)의 `} else {`부터 `}`까지 양 끝을 포함해 13줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `(unsigned long)link_gyro_count, imu, (unsigned long)link_usb_errors);` / `#endif` 순서야.

```c
  } else {
#if TMR_K1_RUNTIME_ENABLED
    if (now - last_diag >= 1000U) {
      last_diag = now;
      n = uart_mvp_format_diag(line, sizeof line, now);
      if (n > 2 && (size_t)n < sizeof line) {
        int extra = snprintf(line + n - 2, sizeof line - (size_t)n + 2U,
            ",q=%u,lost=%lu\r\n", used, (unsigned long)lost);
        n = extra > 0 ? n - 2 + extra : -1;
      }
    } else if (used) {
      sensor_usb_t *item = &queue[head];
      n = voltage ? item->nk : item->na;
      memcpy(line, voltage ? item->k1 : item->adc, (size_t)n);
      if (HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
        ++link_usb_errors;
        return;
      }
      if (voltage) {
        head = (head + 1U) % USB_BLOCKS;
        --used;
      }
      voltage = !voltage;
      return;
    } else {
      return;
    }
#else
    return;
#endif
  }
  if (n <= 0 || (size_t)n >= sizeof line ||
      HAL_UART_Transmit_IT(&huart2, (uint8_t *)line, (uint16_t)n) != HAL_OK) {
    ++link_usb_errors;
  }
}
```

## 12. main.c · link_diagnostics_process() 블록 보관

**역할**　USB 송신이 바쁠 때도 완료된 측정값을 한 번만 인출해.

**연결**　메인 루프에서 k1_service_poll() 직후 실행해. current_adc_take()와 uart_mvp_format_k1()이 같은 회차의 순번과 시각을 사용해.

**변경**　센서 4묶음을 저장하고 별도의 송신 버퍼에 복사해. 대기열이 가득 차면 기존 기록을 보존하고 누락한 새 기록의 수를 세어. 기존 TEMP_AVG는 CURRENT_ADC와 붙여 둬. 1번부터 여기까지 입력하면 STM32 수정이 끝나.

**교체 범위**　[main.c 원본 740~747행](../../stm32_uart_mvp/Core/Src/main.c#L740-L747)의 `static void link_diagnostics_process(void)`부터 `}`까지 양 끝을 포함해 8줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `}` / `#if TMR_DUTY_BENCH_ENABLED` 순서야.

```c
static void link_diagnostics_process(void)
{
  static char line[256];
  static uint32_t last_enc_ms, seq;
  uint32_t now = HAL_GetTick();
#if TMR_K1_RUNTIME_ENABLED
  typedef struct {
    char adc[224], k1[128];
    int na, nk;
  } sensor_usb_t;
  enum { USB_BLOCKS = 4 };
  static sensor_usb_t queue[USB_BLOCKS];
  static unsigned head, used;
  static bool voltage;
  static uint32_t last_diag, lost;
  sensor_usb_t *slot = &queue[(head + used) % USB_BLOCKS];
  if (used == USB_BLOCKS) {
    if (current_adc_take(NULL, 0U, &link_usb_errors) != 0) {
      ++lost;
      ++link_usb_errors;
    }
  } else {
    int a = current_adc_take(slot->adc, sizeof slot->adc, &link_usb_errors);
    if (a != 0) {
      int k = uart_mvp_format_k1(slot->k1, sizeof slot->k1, &s_k1_monitor.last);
      if (a > 0 && (size_t)a < sizeof slot->adc && k > 0 && (size_t)k < sizeof slot->k1) {
        slot->na = a;
        slot->nk = k;
        ++used;
      } else {
        ++lost;
        ++link_usb_errors;
      }
    }
  }
#endif
  if (HAL_UART_GetState(&huart2) != HAL_UART_STATE_READY) {
    return;
  }
```

## 13. wifi_link_main.c · stm_startup_publish_status()

**역할**　UART 태스크의 기동 단계를 읽기 전용 상태로 공개해.

**연결**　status_json()과 웹 시험 준비 판정이 같은 잠금 안에서 이 상태를 읽어.

**변경**　첫 응답을 놓친 뒤의 대기 상태를 WAIT_LINK로 구분해. 실패 사유는 고정된 문자열만 사용하고, 재확인 성공 뒤에도 직전 사유를 보여 줘.

**교체 범위**　[wifi_link_main.c 원본 2518~2525행](../../esp32_wifi_link/main/wifi_link_main.c#L2518-L2525)의 `case STM_STARTUP_FAILED:`부터 `xSemaphoreGive(s_stm_lock);`까지 양 끝을 포함해 8줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `break;` / `}` 순서야.

```c
    case STM_STARTUP_WAIT_LINK:
        status = "WAIT_LINK";
        break;
    case STM_STARTUP_FAILED:
    default:
        break;
    }

    xSemaphoreTake(s_stm_lock, portMAX_DELAY);
    s_stm_startup_status = status;
    s_stm_startup_detail = s_stm_startup.failure ? s_stm_startup.failure : "-";
    xSemaphoreGive(s_stm_lock);
```

## 14. wifi_link_main.c · stm_startup_step()

**역할**　시각과 상태에 따라 기동 요청을 순서대로 처리해.

**연결**　UART 태스크가 수신 전후에 호출해. 기존 명령 번호 할당기로 새 DISARM과 PING 번호를 예약해.

**변경**　첫 기동 시간 초과 뒤 새로 받은 정지 TEL 두 건에서 보드 시각이 증가해야 통신 확인을 한 번 더 시작해. 응답 번호·종류 검사는 그대로야. READY 이후 장애와 재시도 실패 때는 자동 복구를 막아.

**교체 범위**　[wifi_link_main.c 원본 1364~1365행](../../esp32_wifi_link/main/wifi_link_main.c#L1364-L1365)의 `case STM_STARTUP_READY:`부터 `case STM_STARTUP_FAILED:`까지 양 끝을 포함해 2줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `break;` / `default:` 순서야.

```c
    case STM_STARTUP_WAIT_LINK: {
        const stm_telemetry_t *t = &s_stm_telemetry;
        if (!t->valid || t->rx_ms <= s_stm_startup.phase_ms ||
            now_ms < t->rx_ms || now_ms - t->rx_ms >= WIFI_CONTROL_TEL_MS ||
            !t->encoder_valid || t->left_pwm || t->right_pwm ||
            t->left_cps || t->right_cps || t->vx_mmps || t->w_mradps ||
            (strcmp(t->state, "DISARMED") && strcmp(t->state, "FAULT"))) {
            s_stm_startup.observed = false;
            break;
        }
        if (!s_stm_startup.observed ||
            (uint32_t)(t->t_ms - s_stm_startup.tick) >= WIFI_CONTROL_TEL_MS ||
            t->rx_ms - s_stm_startup.received >= WIFI_CONTROL_TEL_MS) {
            s_stm_startup.observed = true;
            s_stm_startup.tick = t->t_ms;
            s_stm_startup.received = t->rx_ms;
            break;
        }
        if (t->t_ms == s_stm_startup.tick || t->rx_ms == s_stm_startup.received) break;
        uint32_t d, p;
        if (!wifi_uart_allocate_seq(&d) || !wifi_uart_allocate_seq(&p)) {
            stm_startup_fail("no free sequence");
            break;
        }
        s_stm_startup = (stm_startup_t){
            .state = STM_STARTUP_SETTLE, .phase_ms = now_ms,
            .disarm_seq = d, .ping_seq = p, .retried = true,
            .failure = s_stm_startup.failure
        };
        break;
    }
    case STM_STARTUP_READY:
    case STM_STARTUP_FAILED:
```

## 15. wifi_link_main.c · stm_startup_retry()

**역할**　DISARM ACK와 PONG의 응답 기한 및 단계별 횟수를 검사해.

**연결**　stm_startup_step()이 일치하는 응답을 받지 못했을 때 호출해.

**변경**　현재 시험 설정에서 첫 시간 초과는 WAIT_LINK로 보내. 재검사에서도 실패하거나 기존 진단용 설정이면 FAILED를 유지해. 전송 오류나 읽기 오류는 즉시 실패해.

**교체 범위**　[wifi_link_main.c 원본 1291~1295행](../../esp32_wifi_link/main/wifi_link_main.c#L1291-L1295)의 `if (s_stm_startup.attempts >= STM_STARTUP_MAX_ATTEMPTS) {`부터 `}`까지 양 끝을 포함해 5줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `}` / `++s_stm_startup.attempts;` 순서야.

```c
    if (s_stm_startup.attempts >= STM_STARTUP_MAX_ATTEMPTS) {
        const char *why = ping ? "no matching PONG" : "no matching DISARM ACK";
#if TMR_ESP_DUTY_BENCH_ENABLED && WIFI_UART_PARTIAL_TEST_MODE == 0U
        if (!s_stm_startup.retried) {
            s_stm_startup.failure = why;
            s_stm_startup.state = STM_STARTUP_WAIT_LINK;
            s_stm_startup.phase_ms = now_ms;
            ESP_LOGW(TAG, "STARTUP waiting for stopped TEL (%s)", why);
            return;
        }
#endif
        stm_startup_fail(why);
        return;
    }
```

## 16. wifi_link_main.c · stm_startup_fail()

**역할**　복구 대상 이외의 실패를 종료 상태로 고정해.

**연결**　송수신 실패와 재확인 만료 사유를 상태 공개 함수로 넘겨.

**변경**　고정 문구 포인터를 함께 저장해. 외부 UART 문자열은 여기에 넣지 않아.

**교체 범위**　[wifi_link_main.c 원본 1224~1225행](../../esp32_wifi_link/main/wifi_link_main.c#L1224-L1225)의 `s_stm_startup.state = STM_STARTUP_FAILED;`부터 `ESP_LOGE(TAG, "STARTUP FAILED: %s", reason);`까지 양 끝을 포함해 2줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `}` / `}` 순서야.

```c
    s_stm_startup.state = STM_STARTUP_FAILED;
    s_stm_startup.failure = reason;
    ESP_LOGE(TAG, "STARTUP FAILED: %s", reason);
```

## 17. wifi_link_main.c · stm_startup_t · wifi_uart_allocate_seq() 선언

**역할**　기동 중 받은 응답과 현재 기동 시도의 번호를 관리해.

**연결**　UART 태스크만 구조체를 쓰고 재시도 번호는 뒤에 정의된 할당기가 발급해.

**변경**　두 정지 TEL을 구별할 시간과 재시도 여부, 실패 사유를 보관해. 새 기동 시 기존 초기화가 나머지 필드도 0으로 만들어.

**교체 범위**　[wifi_link_main.c 원본 1213~1216행](../../esp32_wifi_link/main/wifi_link_main.c#L1213-L1216)의 `bool pong;`부터 `static stm_startup_t s_stm_startup;`까지 양 끝을 포함해 4줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `bool disarm_ack;` / `static void stm_startup_fail(const char *reason)` 순서야.

```c
    bool pong;
    bool observed, retried;
    uint32_t tick;
    uint64_t received;
    const char *failure;
} stm_startup_t;

static stm_startup_t s_stm_startup;
static bool wifi_uart_allocate_seq(uint32_t *out);
```

## 18. wifi_link_main.c · stm_startup_state_t

**역할**　기동 상태의 가능한 값을 정의해.

**연결**　기동 태스크와 상태 공개 함수가 공유해.

**변경**　정지 TEL을 기다리는 단계와 최종 실패를 분리해. 이 대기 단계에서는 시험 준비를 승인하지 않아.

**교체 범위**　[wifi_link_main.c 원본 1201~1202행](../../esp32_wifi_link/main/wifi_link_main.c#L1201-L1202)의 `STM_STARTUP_READY,`부터 `STM_STARTUP_FAILED`까지 양 끝을 포함해 2줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `STM_STARTUP_WAIT_PONG,` / `} stm_startup_state_t;` 순서야.

```c
    STM_STARTUP_READY,
    STM_STARTUP_WAIT_LINK,
    STM_STARTUP_FAILED
```

## 19. wifi_link_main.c · status_json() 끝부분

**역할**　부팅 상태와 센서값을 HTTP와 WebSocket으로 내보내.

**연결**　먼저 상태 정보에 사유를 붙이고 기존 k1_append_json()에 이어서 넘겨.

**변경**　처음과 마지막 중괄호를 보존하고 길이가 넘치면 기존처럼 오류를 반환해. startup_reason은 마지막 기동 장애의 고정 문구야.

**교체 범위**　[wifi_link_main.c 원본 360~363행](../../esp32_wifi_link/main/wifi_link_main.c#L360-L363)의 `if (length < 0 || (size_t)length >= capacity) {`부터 `return k1_append_json(json, capacity, (size_t)length, &k1, uptime_ms, tel.t_ms, fresh);`까지 양 끝을 포함해 4줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `}` / `}` 순서야.

```c
    if (length <= 0 || (size_t)length >= capacity || json[length - 1] != '}') {
        return -1;
    }
    size_t offset = (size_t)length - 1U;
    int more = snprintf(json + offset, capacity - offset,
                        ",\"startup_reason\":\"%s\"}", startup_detail);
    if (more < 0 || (size_t)more >= capacity - offset) return -1;
    return k1_append_json(json, capacity, offset + (size_t)more, &k1, uptime_ms, tel.t_ms, fresh);
```

## 20. wifi_link_main.c · status_json() 상태 복사

**역할**　한 시점의 기동 정보와 센서 데이터를 복사해.

**연결**　s_stm_lock 안에서 공개된 두 문자열을 읽어.

**변경**　상태와 사유가 서로 다른 시점의 값으로 섞이지 않도록 함께 읽어.

**교체 범위**　[wifi_link_main.c 원본 283행](../../esp32_wifi_link/main/wifi_link_main.c#L283-L283)의 `startup_state = s_stm_startup_status;` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `tel_count = s_stm_tel_count;` / `xSemaphoreGive(s_stm_lock);` 순서야.

```c
    startup_state = s_stm_startup_status;
    const char *startup_detail = s_stm_startup_detail;
```

## 21. wifi_link_main.c · 기동 상태 공개 변수

**역할**　여러 태스크가 읽을 수 있는 최신 상태를 보관해.

**연결**　stm_startup_publish_status()가 쓰고 status_json()이 읽어.

**변경**　초기 사유는 대시 한 글자야.

**교체 범위**　[wifi_link_main.c 원본 129행](../../esp32_wifi_link/main/wifi_link_main.c#L129-L129)의 `static const char *s_stm_startup_status = "SETTLE";` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `/* RX task publishes a static string; s_stm_lock protects the pointer. */` / `/* WS 사용자 요청의 제한값 */` 순서야.

```c
static const char *s_stm_startup_status = "SETTLE";
static const char *s_stm_startup_detail = "-";
```

## 22. k1_panel.inc · k1Panel.update()

**역할**　수신한 상태에서 기동 결과와 K1 전압을 갱신해.

**연결**　기존 WebSocket이 새 상태를 넘겨. 전압 표본이 없을 때도 통신 진단은 볼 수 있어.

**변경**　구동 명령 없이 최근 기동 사유와 누적 err를 보여 줘. 상태가 끊기면 마지막 값을 현재 상태로 계속 보여주지 않아.

**교체 범위**　[k1_panel.inc 원본 43~44행](../../esp32_wifi_link/main/ui/k1_panel.inc#L43-L44)의 `"  function update(data){\n"`부터 `"    const k=data.k1;\n"`까지 양 끝을 포함해 2줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `"  }\n"` / `"    if(data.stm_connected!==true||data.stm_stale!==false||!k||!u32(data.boot_id)||!u32(k.seq)||!u32(k.ms)||\n"` 순서야.

```c
    "  const link=document.getElementById('k-link');\n"
    "  let linkTimer;\n"
    "  function update(data){\n"
    "    clearTimeout(linkTimer);\n"
    "    const startupWhy=data.startup_reason;\n"
    "    const err=data.stm_connected&&!data.stm_stale&&u32(data.err)?data.err:'—';\n"
    "    link.textContent='기동 '+(data.startup_state||'—')+' · err '+err+\n"
    "      (startupWhy&&startupWhy!=='-'?' · 최근 사유 '+startupWhy:'');\n"
    "    linkTimer=setTimeout(()=>{link.textContent='상태 갱신 대기'},1000);\n"
    "    const k=data.k1;\n"
```

## 23. k1_panel.inc · K1 패널 제목과 상태 표시

**역할**　기존 읽기 전용 전압 패널에 기동 정보를 표시해.

**연결**　k1Panel.update()가 k-link 요소를 갱신해.

**변경**　변경판 식별자와 기동 표시 영역을 추가해. 기존 전압·시험 버튼에는 변화가 없어.

**교체 범위**　[k1_panel.inc 원본 14행](../../esp32_wifi_link/main/ui/k1_panel.inc#L14-L14)의 `"<div class=\"k-top\"><strong>K1 전압 관측 · C-25</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"` 한 줄을 교체해. 바로 위와 아래의 코드는 그대로 둬. 경계 표시는 `"<div id=\"k1\" role=\"group\" aria-label=\"K1 전압 관측\">\n"` / `"<div class=\"k-grid\">\n"` 순서야.

```c
    "<div class=\"k-top\"><strong>K1 전압 관측 · C-39</strong><span>읽기 전용 · 구동 허가와 별개</span></div>\n"
    "<small id=\"k-link\" style=\"display:block;overflow-wrap:anywhere;margin-bottom:10px\">기동 상태 대기</small>\n"
```

## 저장 후 대조 기준

[검사기](check.py)는 미입력 상태에서는 위 코드 블록 23개를 임시 사본에 적용해. 다섯 파일을 저장한 뒤에는 그 파일을 임시 폴더에 복사해 검사해. 일부 파일만 입력했다면 중간 상태로 보고 멈춰. 프로젝트 폴더에서 아래 명령을 사용해. 보드 빌드나 장치 접근은 없어.

```sh
python3 -B 03_Firmware/tests/sensor_link_c39/check.py
```

- [STM32 모의 입력](stm.c)에서 초기 LOW 대기, 수신 오류, 버퍼 포화, 송신 실패와 명령 거부를 구분해. [ESP32 모의 UART](esp.c)에 정상 기동과 첫 TEL 지연 3,419 / 3,840 / 4,610 / 13,320 ms를 입력해. 각 경우 새 DISARM 응답과 PONG을 받아야 READY야. 이전 번호 응답, 속도·출력 잔존, 중복 시각, 엔코더 무효에서는 복구하지 않아야 해.
- [검사 목록](cases.py)에서 USB가 4블록 동안 바쁘면 기록 20묶음을 모두 복원하고, 5블록이 밀리면 1묶음 누락을 알려야 해. 수신 중단, 측정 중단, 누락이나 시각 불일치가 확인된 자료는 통합 판독기가 거부해. 송신 요청을 거절당한 기록은 재전송해도 `usb_err`를 남겨.
- 실제 보드에서 확인할 항목은 USB 단독 기동, 브라우저의 `K1 전압 관측 · C-39`와 기동 사유, 아래의 USB 두 기록이야. [12월 24일 USB 단독 실측](../../../assets/logs/pcb_design/2026-12-22_first_board/sensor_link_c39/README.md)에서 정상 기동과 통합 기록을 확인했어. 지연 후 재시도는 PC에서 확인했어. 초기 HIGH 관측 10 ms와 4블록 큐는 이번 교체안에서 정한 값이야. 메인 루프에서 핀을 간헐적으로 읽으므로 이 값만으로 실제 파형을 판정할 수 없어.

## 기록을 읽는 법

[PC 판독기](../../../04_PC_Serial_Control/tools/export_sensor_link.py)는 USB 원본 한 기동분을 읽어 새 파일을 만들어. 아래 파일명은 예시야. 이미 존재하는 CSV에는 덮어쓰지 않아.

```sh
python3 -B 04_PC_Serial_Control/tools/export_sensor_link.py raw.bin sensors.csv
python3 -B 04_PC_Serial_Control/tools/export_sensor_link.py --diag raw.bin uart.csv
```

- STM32가 100 ms마다 `CURRENT_ADC`와 `K1`을 같은 `seq`·`ms`로 보내. 10블록마다 `CURRENT_ADC` 바로 다음에 `TEMP_AVG`가 붙고 그 뒤에 `K1`이 와. 전압은 µV, 전류 센서 출력은 V로 남겨. 온도는 완전한 10블록 구간에서만 10 kΩ 기준 명목값을 계산해. ADC 끝값에는 온도를 붙이지 않아.
- `LINK_ERR`는 약 1초 간격의 누적 진단이야. `err = tx + reject + ring + irq + line + armerr`로 대조해. 순서대로 송신 장애, 오류 응답, 수신 버퍼 포화, UART 오류 콜백, 줄 초과, HAL 수신 재등록 실패야. `armerr`는 UART 수신에 관한 항목이야. `fe / ne / ore / pe`는 프레임·잡음·오버런·패리티 비트야. 한 콜백에서 여럿이 잡힐 수 있어. `waits`는 기동 저레벨로 대기한 횟수야.
- `q`는 진단 시점의 대기 묶음 수, `lost`는 누적 누락 수야. `SENSOR_LINK.usb_err`에는 송신 실패 등 USB 경로의 오류도 포함돼. 전원을 빼기 직전의 미전송 수는 마지막 진단만으로 확정할 수 없어. 도중 수신을 시작하면 첫 온도 구간의 관측 수만 남기고, 앞선 전압 판정 이력을 모르는 구간에서는 상태·사유의 허용 조합만 검사해. 첫 순번부터 받은 경우에는 상태 전환도 다시 계산해.
