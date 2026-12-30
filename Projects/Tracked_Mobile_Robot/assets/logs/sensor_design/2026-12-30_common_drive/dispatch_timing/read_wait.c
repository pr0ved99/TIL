/* PC only. Feed one chunk, then no data. Count requests to wait, not elapsed time. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef unsigned uart_port_t;
typedef unsigned TickType_t;
enum { pdTRUE=1, UART_NUM_MAX=1 };
static struct port { unsigned rx_buffered_len; } port, *p_uart_obj[]={&port};
static unsigned empty_wait_ticks, offset;
static uint8_t bytes[64];
#define ESP_RETURN_ON_FALSE(test,rc,...) do { if (!(test)) return rc; } while (0)
#define xSemaphoreTake(...) pdTRUE
#define xSemaphoreGive(...) ((void)0)
#define UART_ENTER_CRITICAL(...) ((void)0)
#define UART_EXIT_CRITICAL(...) ((void)0)
#define uart_pattern_queue_update(...) ((void)0)
#define vRingbufferReturnItem(...) ((void)0)
static int uart_check_buf_full(uart_port_t n) { (void)n; return 0; }
#define xRingbufferReceiveUpTo(ring, size, ticks, length) receive(size,ticks,length)

static void *receive(size_t *size, unsigned ticks, unsigned length)
{
    if (port.rx_buffered_len==0) {
        empty_wait_ticks+=ticks;
        return NULL;
    }
    unsigned start=offset;
    *size=length<port.rx_buffered_len ? length : port.rx_buffered_len;
    offset+=*size;
    return bytes+start;
}

#include "read.inc"

static unsigned probe(unsigned available, int split)
{
    port.rx_buffered_len=available;
    offset=empty_wait_ticks=0;
    uint8_t buf[64]={0};
    int n=uart_read_bytes(0,buf,split ? 1 : sizeof buf,2);
    assert(n>=0);
    if (split && n) n+=uart_read_bytes(0,buf+n,sizeof buf-n,0);
    assert((unsigned)n==available && memcmp(buf,bytes,available)==0);
    return empty_wait_ticks;
}

int main(void)
{
    assert(fread(bytes,1,63,stdin)==63 && bytes[62]=='\n');
    bytes[63]='T';
    for (unsigned n=0;n<=64;n++) {
        unsigned original=probe(n,0), first_byte=probe(n,1);
        assert(original==(n<64 ? 2U : 0U));
        assert(first_byte==(n ? 0U : 2U));
        if (n==0 || n>=63)
            printf("available %u: empty wait requested %u vs %u ticks\n",
                   n,original,first_byte);
    }
}
