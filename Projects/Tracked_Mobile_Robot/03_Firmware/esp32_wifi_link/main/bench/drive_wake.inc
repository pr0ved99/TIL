/* Only stm_uart_rx_task reads the ring buffer and dispatches commands.
 * Both hardware and software events are hints, never a command or a byte count. */
static QueueHandle_t s_stm_events;

static void drive_wake_uart(void)
{
    if (!s_stm_events) return;
    const uart_event_t wake = {.type = UART_EVENT_MAX};
    /* A full queue already guarantees a wake. Never block the WS task. */
    (void)xQueueSend(s_stm_events, &wake, 0);
}

static int drive_uart_read(uint8_t *bytes, size_t capacity)
{
    /* A single RX event can cover multiple chunks. Check for leftovers first. */
    int count = uart_read_bytes(STM_UART_PORT, bytes, capacity, 0);
    if (count != 0) return count;

    uart_event_t event;
    (void)xQueueReceive(s_stm_events, &event, pdMS_TO_TICKS(20));
    /* Dispatch even on a timeout or a software wake with no RX bytes. */
    return uart_read_bytes(STM_UART_PORT, bytes, capacity, 0);
}
