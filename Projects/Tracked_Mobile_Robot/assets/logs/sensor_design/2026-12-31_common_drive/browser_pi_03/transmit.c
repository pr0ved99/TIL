/* PC only. Include the production poll function with synthetic completion
 * ticks. No physical I/O, no model of interrupt latency or of the PI loop. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define TMR_K1_RUNTIME_ENABLED 1
#define TMR_SENSOR_LINK_BENCH_ENABLED 1
#define TMR_DRIVE_LINK_ENABLED 1
#define TMR_GYRO_STREAM_ENABLED 1
#define TMR_TRACK183_ENABLED 1
#define UART_TX_BUFFER_SIZE 512
#define link44_poll(t) ((void)(t))
#define ring_buffer_available(rb) 0
#define pair41_offer(buf, size, now) 0
#define uart_tx_force_safe() assert(0)
#define HAL_OK 0
#define HAL_GetTick() now
#define HAL_UART_Transmit_IT(port, buf, n) record(buf, n)

static struct { unsigned pending; uint8_t reply[128]; } dry44;
static uint32_t now, s_line_len, s_rx_desync_pending, s_rx_line_mode;
enum { link_synced = 1, UART_RX_COLLECT = 0 };
static char sent[16];
static unsigned sent_count;
static int record(const uint8_t *buf, unsigned n)
{
    assert(n && sent_count < sizeof sent - 1);
    sent[sent_count++] = (char)buf[0];
    return HAL_OK;
}
static uint16_t track183_take_monitor(void);
#include "poll.inc"

static uint16_t track183_take_monitor(void)
{
    s_tx_frame[0] = 'D';
    return 89;
}

int main(void)
{
    /* Age is relative to ADC time. The source under test selects the next
     * slot. Mock ticks at each UART completion set up either boundary. */
    for (unsigned age = 50; age <= 51; age++) {
        sent_count = 0;
        memset(sent, 0, sizeof sent);
        s_tx_active = s_tx_completed = 0;
        now = 54634;
        dry44.pending = 104;
        dry44.reply[0] = 'A';
        uart_tx_poll();

        s_tx_k1[0] = 'K';
        s_tx_k1_len = 84;
        s_tx_k1_ms = now;
        s_tx_tel[0] = 'T';
        s_tx_tel_len = 288;
        s_tx_tel_ms = s_tx_k1_ms + 1;
        dry44.pending = 103;
        dry44.reply[0] = 'E';
        now += 10;
        s_tx_completed = 1;
        uart_tx_poll();
        now += 9;
        s_tx_completed = 1;
        uart_tx_poll();

        s_tx_gyro[0] = 'G';
        s_tx_gyro_len = 68;
        s_tx_gyro_ms = s_tx_k1_ms + 26;
        now = s_tx_k1_ms + age - 6;
        s_tx_completed = 1;
        uart_tx_poll();
#if PC_K1_FIRST
        assert(!strcmp(sent, "AETK") && !s_tx_k1_len);
        now += 8; /* 84 bytes at 115200 baud, rounded up to the next poll. */
        s_tx_completed = 1;
        uart_tx_poll();
        assert(!strcmp(sent, "AETKG") && !s_tx_gyro_len && !s_tx_fault);
        printf("PC candidate K1 age %u ms: %s, gyro age %u ms\n",
               age - 6, sent, now - s_tx_gyro_ms);
#else
        assert(!strcmp(sent, "AETG"));
        now += 6;
        s_tx_completed = 1;
        uart_tx_poll();
        assert(!s_tx_fault && !s_tx_k1_len);
        if (age == 50) {
            assert(s_tx_active && !strcmp(sent, "AETGK"));
        } else {
            assert(!s_tx_active && !strcmp(sent, "AETG"));
            uart_tx_poll();
            assert(s_tx_active && !strcmp(sent, "AETGD"));
        }
        printf("STM K1 age %u ms: %s, fault=%u\n", age, sent, s_tx_fault);
#endif
    }
}
