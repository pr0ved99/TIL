# C-39 첫 저장본 수정 · uart_mvp_protocol.c

**이 파일 한 개만 아래 순서로 수정해.** 2026-12-24 첫 저장본 기준으로 아래쪽 줄부터 작업하도록 정렬했어. [기존 가이드](README.md)의 줄 번호는 입력 전 기준이야. 이미 수정한 뒤에는 함수명을 기준으로 확인해. STM32의 헤더와 main.c, ESP32의 두 파일은 첫 저장본과 기존 가이드가 일치했어.

| 순서 | 첫 저장본 줄 | 확인 결과 |
|---|---|---|
| 1 | 2267~2302 | 수신 보조 함수 3개 누락, 이전 수신 콜백 일부 남음 |
| 2 | 2216 | 검사기와 표기 통일만 필요 |
| 3 | 329~338 | K1 공통 출력 함수 정의 누락 |
| 4 | 169~182 | 출력 버퍼 이름 오타 |

## 1. 수신 시작과 콜백 3개 · 기존 4번

**역할**　STM32가 USART1 수신을 시작하고, 정상 바이트를 버퍼에 보관하며, 손상된 입력은 오류 처리 경로로 보내.

**연결**　main()이 uart_mvp_start_rx()를 호출해. uart_mvp_process()가 link_rx_poll()을 부르고, HAL 콜백은 link_arm_rx()로 다음 바이트 수신을 요청해.

**변경**　빠진 link_arm_rx(), link_wait_low(), link_rx_poll()을 추가해. 이전 수신 완료 함수에 남아 있던 s_error_count++도 link_count(LINK_RING)으로 교체해. 그래야 버퍼 포화가 총계와 원인별 기록에 함께 잡혀.

**교체 범위**　[uart_mvp_protocol.c 2267~2302행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2267-L2302)에서 `void uart_mvp_start_rx(void){`부터 `uart_mvp_on_uart_error()`의 마지막 `}`까지 교체해. 위 함수의 닫는 중괄호와 아래 `static uint32_t process_rx(uint32_t budget){`은 남겨. 새 블록은 `static void link_arm_rx(void)`로 시작해.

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

## 2. uart_mvp_init() · 기존 5번

**역할**　프로토콜을 처음 시작할 때 오류 누적값을 초기화해.

**연결**　main()이 초기화를 호출하고, 이후 link_count()가 같은 변수를 갱신해.

**변경**　0u와 0U의 동작은 같아. 원본 가이드와 문자열을 대조하는 검사에 맞춰 이 한 줄의 표기만 통일해.

**교체 범위**　[uart_mvp_protocol.c 2216행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L2216-L2216)에서 `s_error_count = 0u;` 한 줄만 교체해. 위의 `s_last_tel_ms = 0u;`와 아래의 for 문은 그대로 둬.

```c
    s_error_count = 0U;
```

## 3. uart_mvp_format_k1()과 uart_mvp_queue_k1() · 기존 9번

**역할**　STM32가 측정한 전단·후단 전압과 상태를 K1 한 줄로 만들고 ESP32에 보낼 값을 보관해.

**연결**　main.c의 USB 기록과 uart_mvp_queue_k1()이 같은 uart_mvp_format_k1()을 사용해.

**변경**　헤더 선언과 호출만 있던 uart_mvp_format_k1()의 본문을 추가해. 아래 코드는 이미 입력한 큐 함수까지 포함해.

**교체 범위**　[uart_mvp_protocol.c 329~338행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L329-L338)에서 `void uart_mvp_queue_k1(const k1_voltage_report_t *sample)`부터 그 함수의 마지막 `}`까지 통째로 교체해. 위 `static uint32_t s_tx_k1_ms;`와 아래 `#endif`는 남겨. 큐 함수가 두 번 들어가지 않게 해.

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

## 4. uart_mvp_format_diag() · 기존 10번

**역할**　UART의 누적 오류와 원인별 횟수를 LINK_ERR 한 줄로 출력해.

**연결**　main.c의 link_diagnostics_process()가 송신 버퍼를 넘기면 이 함수가 snprintf()로 기록을 만들어.

**변경**　매개변수 이름 our를 본문에서 사용하는 out으로 고쳐. 174행의 비교 연산자 다음 공백도 원본 가이드와 맞춰.

**교체 범위**　[uart_mvp_protocol.c 169~182행](../../stm32_uart_mvp/Core/Src/uart_mvp_protocol.c#L169-L182)에서 `int uart_mvp_format_diag(char *our, unsigned size, uint32_t now)`부터 함수 끝의 `}`까지 교체해. 위 `static uint32_t link_high_ms;`와 아래 `#endif`는 남겨.

```c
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
```

## 수정 후 확인

저장 후 [PC 검사기](check.py)가 `C-39 saved edits`로 시작하고 175건이 모두 통과해야 해. 확인 범위는 두 보드 통신, USB 기록, 오류 처리와 센서 전용 구동 차단이야. 실제 보드 빌드와 기동 검증은 별도로 진행해.
