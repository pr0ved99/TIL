/* Native adapters for the real RX task. Startup and preview share one wire. */
#define ESP_LOGD(...) ((void)0)
#undef ESP_LOGI
#define ESP_LOGI(tag, ...) ((void)sizeof(fprintf(stderr,__VA_ARGS__)))
#define pdMS_TO_TICKS(n) (n)
#define vTaskDelay(n) ((void)(n))
static uint32_t esp_random(void) { return 70U; }
static int uart_flush_input(int port) { CHECK(port==1); return ESP_OK; }
static const char *input_bytes;
static size_t input_count;
static const char *scenario;
#define IS(s) (strcmp(scenario,(s))==0)
static unsigned cutoff, revoked_at, stop_at, injected, normal_frames;
static bool after_commit;
static void at_boundary(bool committed);
static int preview_write(int port, const char *line, int n);
extern int pc_write(int port, const char *line, int n);

static int uart_read_bytes(int port, uint8_t *bytes, unsigned n, unsigned wait)
{
    CHECK(port==1 && wait==20 && input_count<=n && !mock_lock_depth);
    if (IS("rx_error") && mock_now_ms==990U) return -1;
    memcpy(bytes,input_bytes,input_count);
    return (int)input_count;
}

static int traced_write(int port, const char *line, int n)
{
    CHECK(!mock_lock_depth);
    if (s_stm_startup.state == STM_STARTUP_READY) {
        if (!strncmp(line,"\x18\nDISARM,",9)) {
            CHECK(!stop_at);
            stop_at=(unsigned)mock_now_ms;
        } else {
            CHECK(!revoked_at && !stop_at);
            ++normal_frames;
            at_boundary(true);
        }
    }
    return pc_write(port,line,n);
}
#define uart_write_bytes traced_write
