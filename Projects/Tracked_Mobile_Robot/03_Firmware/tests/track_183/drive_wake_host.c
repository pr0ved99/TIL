/* Event ordering model, not a FreeRTOS latency measurement. */
#include <assert.h>
#include <stdint.h>
#include <string.h>

#ifdef SDK_READ
#include "sdk_read_host.inc"
#else
static struct { unsigned rx_buffered_len; } port;
static unsigned empty_wait_ticks, offset;
static uint8_t bytes[64];

static int uart_read_bytes(unsigned id, void *dst, unsigned size, unsigned wait)
{
    assert(id == 0 && !wait);
    unsigned n = size < port.rx_buffered_len ? size : port.rx_buffered_len;
    memcpy(dst, bytes + offset, n);
    offset += n;
    port.rx_buffered_len -= n;
    return (int)n;
}
#endif

#define STM_UART_PORT 0
#define pdMS_TO_TICKS(ms) ((ms)/10)
typedef void *QueueHandle_t;
typedef struct { enum { UART_DATA, UART_EVENT_MAX } type; } uart_event_t;
static unsigned events, waits, timeouts;
static void (*on_wait)(void);
static int xQueueSend(QueueHandle_t q, const uart_event_t *e, unsigned wait)
{
    assert(q == &events && e->type == UART_EVENT_MAX && !wait);
    if (events == 32) return 0;
    ++events;
    return 1;
}

static int xQueueReceive(QueueHandle_t q, uart_event_t *e, unsigned wait)
{
    assert(q == &events && e && wait == 2);
    ++waits;
    if (on_wait) on_wait();
    if (!events) {
        ++timeouts;
        return 0;
    }
    --events;
    return 1;
}

#include "bench/drive_wake.inc"

static void incoming(void)
{
    port.rx_buffered_len = 63;
    ++events;
}

int main(void)
{
    uint8_t buf[64];
    drive_wake_uart();
    assert(!events);
    s_stm_events = &events;
    for (unsigned i=0; i<sizeof bytes; ++i) bytes[i] = (uint8_t)i;
    for (unsigned n=1; n<=sizeof buf; ++n) {
        port.rx_buffered_len = n;
        offset = 0;
        assert(drive_uart_read(buf,sizeof buf) == (int)n);
        assert(!memcmp(buf,bytes,n) && !waits && !empty_wait_ticks);
    }
    /* No RX traffic. One wake queued before waiting, one during the wait. */
    drive_wake_uart();
    assert(events == 1 && !drive_uart_read(buf,sizeof buf) && !events);
    on_wait = drive_wake_uart;
    assert(!drive_uart_read(buf,sizeof buf) && !events && waits == 2 && !timeouts);

    /* One hardware event covers several reads. No second wait for byte 64. */
    offset = 0;
    on_wait = incoming;
    assert(drive_uart_read(buf,32) == 32);
    on_wait = NULL;
    assert(drive_uart_read(buf+32,32) == 31);
    assert(!memcmp(buf,bytes,63) && !empty_wait_ticks && waits == 3);
    /* A full event queue is already readable. Timeout still runs the pump. */
    events = 32;
    drive_wake_uart();
    assert(!drive_uart_read(buf,sizeof buf) && events == 31 && !timeouts);
    events = 0;
    assert(!drive_uart_read(buf,sizeof buf) && timeouts == 1);
    return 0;
}
