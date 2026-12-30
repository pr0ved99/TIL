/* Only this scheduler test controls UART completions manually. The normal
 * drive tests exercise link44_poll and both peers without this wrapper. */
#define main fixture_main
#include "ground_hal.c"
#undef main

enum policy { GYRO_FIRST, K1_FIRST, PRODUCTION };
static enum policy policy;
static bool select_gyro(uint32_t tick)
{
    if (policy == GYRO_FIRST) return s_tx_gyro_len != 0;
    if (policy == K1_FIRST) return s_tx_gyro_len && !s_tx_k1_len;
    return uart_tx_select_gyro(tick);
}

#define uart_tx_select_gyro select_gyro
#define uart_tx_poll poll_slots
#define link44_poll(t) ((void)(t))
#include "poll.inc"
#undef link44_poll
#undef uart_tx_poll
#undef uart_tx_select_gyro

static void reset(uint32_t tick)
{
    ms = tick;
    huart1.busy = 0;
    uart[0] = 0;
    uart_mvp_init(&huart1);
    dry44.active = true;
    policy = PRODUCTION;
}

static void finish(unsigned dt)
{
    assert(huart1.busy);
    ms += dt;
    huart1.busy = 0;
    HAL_UART_TxCpltCallback(&huart1);
}

static char pick(void)
{
    size_t before = strlen(uart);
    poll_slots();
    assert(!s_tx_fault);
    return uart[before];
}

static void both(unsigned k_age, unsigned g_age, unsigned g_bytes)
{
    memset(s_tx_k1, 'K', 84);
    s_tx_k1_ms = ms - k_age;
    s_tx_k1_len = 84;
    assert(g_bytes < sizeof s_tx_gyro);
    memset(s_tx_gyro, 'G', g_bytes);
    s_tx_gyro_ms = ms - g_age;
    s_tx_gyro_len = g_bytes;
}

static void boundary(void)
{
    reset(12); /* Both queued timestamps wrap. */
    both(44, 46, 69);
    assert(pick() == 'G'); /* 5.99 ms still fits */
    finish(6);
    assert(pick() == 'K');
    reset(12);
    both(44, 46, 70);
    assert(pick() == 'K'); /* 6.08 ms no longer fits */
    reset(12);
    both(50, 51, 68);
    assert(pick() == 'K');
    finish(8);
    assert(!pick() && !s_tx_gyro_len);
    reset(12);
    both(51, 50, 68);
    assert(pick() == 'G');
    finish(6);
    assert(!pick() && !s_tx_k1_len);
    reset(12);
    both(51, 51, 68);
    assert(!pick() && !pick() && !s_tx_gyro_len && !s_tx_k1_len);
    reset(12);
    both(20, 20, 68);
    assert(pick() == 'K');
    reset(12);
    both(44, 18, 68);
    dry44.active = false;
    assert(pick() == 'G');
    reset(12);
    both(0, 20, 68);
    s_tx_k1_len = 0;
    assert(pick() == 'G');
    reset(12);
    both(20, 0, 68);
    s_tx_gyro_len = 0;
    assert(pick() == 'K');
}

/* Exercise the real TX selector with an incomplete line or unread IRQ data.
 * A zero target also reports OUTPUT_OFF, but does not end the session. */
static void dv1_off_first(bool unread, bool terminal, char kind)
{
    reset(2900);
    dry44.active = !terminal;
    dv.active = !terminal;
    dv.ending = terminal;
    dv.begin.session = (drive_session_id_t){DRIVE_OWNER_ROS2, 11, 22, 1};
    dv.begin.base = 100;
    dv.reply = (drive_feedback_frame_t){
        .report = {dv.begin.session, 2, 2, DRIVE_REPLY_OUTPUT_OFF,
                   terminal ? DRIVE_END_TIME_LIMIT : DRIVE_END_NONE},
        .request_tx = 102, .request_crc = 0xE249, .kind = kind
    };
    if (unread) assert(ring_buffer_push(&s_rx_rb, 'S'));
    else s_line[s_line_len++] = 'S';
    uart_tx_enqueue((const uint8_t *)"TEL\n", 4, true);
    uart_tx_enqueue((const uint8_t *)"STOP\n", 5, false);
    assert(pick() == 'S'); /* Existing response queue keeps priority. */
    assert(!pick() && dv_feedback_pending());
    finish(1);
    assert(pick() == (terminal ? 'F' : 'T'));
    assert(dv_feedback_pending() == !terminal);
    assert(s_line_len == !unread && ring_buffer_available(&s_rx_rb) == unread);
    finish(10);
    ring_buffer_discard_all(&s_rx_rb);
    s_line_len = 0;
    assert(pick() == (terminal ? 'T' : 'F'));
    assert(!dv_feedback_pending());
    finish(10);
    assert(!pick());
}

static void control_first(void)
{
    reset(54679);
    both(45, 19, 68);
    memset(s_tx_tel, 'T', 288);
    s_tx_tel_len = 288;
    s_tx_tel_ms = ms;
    memset(dry44.reply, 'A', 104);
    dry44.pending = 104;
    uart_tx_enqueue((const uint8_t *)"STOP\n", 5, false);
    assert(pick() == 'S');
    finish(1);
    assert(pick() == 'A');
    finish(10);
    assert(pick() == 'T');
    finish(25);
    /* Unavoidable expiry under overload. No stale data or deadline reset. */
    assert(!pick() && !pick() && !s_tx_k1_len && !s_tx_gyro_len);
}

/* Offset is gyro time minus ADC time. Observed offsets come from the three
 * browser PI captures. Sweep remaining queue delay, not the ADC period. */
static void phase_sweep(void)
{
    const int offsets[] = {-11, -10, -8, -7, 25, 26};
    unsigned totals[3][3] = {{0}};
    for (unsigned i = 0; i < sizeof offsets / sizeof *offsets; ++i) {
        for (int age = 30; age <= 50; ++age) {
            for (int p = GYRO_FIRST; p <= PRODUCTION; ++p) {
                reset(54634 + age);
                policy = p;
                both(age, age - offsets[i], 68);
                char first = pick();
                if (first) finish(first == 'K' ? 8 : 6);
                else ++ms; /* Return after expiring one slot. */
                char second = pick();
                bool k = first == 'K' || second == 'K';
                bool g = first == 'G' || second == 'G';
                totals[p][0] += k;
                totals[p][1] += g;
                totals[p][2] += k && g;
                if (p == PRODUCTION) {
                    assert(k);
                    assert(g == (age - offsets[i] <= 50));
                }
            }
        }
    }
    for (int p = GYRO_FIRST; p <= PRODUCTION; ++p)
        printf("126 cases, policy %d: K1 %u, gyro %u, both %u\n",
               p, totals[p][0], totals[p][1], totals[p][2]);
}

/* Replay the observed lengths of ACCEPTED, APPLIED, TEL, K1, gyro and
 * diagnostic frames. Queue another ACK or stop feedback at every tick in
 * the contention interval. UART output is non-preemptible within a line. */
static void burst(unsigned at, bool stop, unsigned tel_end)
{
    reset(54634);
    memset(dry44.reply, 'A', 104);
    dry44.pending = 104;
    assert(pick() == 'A');
    finish(10);
    memset(dry44.reply, 'E', 103);
    dry44.pending = 103;
    memset(s_tx_tel, 'T', 288);
    s_tx_tel_len = 288;
    s_tx_tel_ms = 54635;
    both(10, 0, 68);
    s_tx_gyro_len = 0;
    assert(pick() == 'E');
    finish(9);
    assert(pick() == 'T');
    finish(tel_end - 19);
    s_tx_gyro_ms = 54660;
    s_tx_gyro_len = 68;
    link_synced = true;
    memset(track_adc.data, 'D', 89);
    track_adc.len = 89;

    unsigned done = 0, wait = 0;
    bool seen = false;
    for (unsigned t = tel_end; t <= 95; ++t) {
        ms = 54634 + t;
        if (t == done) finish(0);
        if (t == at) {
            if (stop) uart_tx_enqueue((const uint8_t *)"STOP\n", 5, false);
            else {
                memset(dry44.reply, 'R', 104);
                dry44.pending = 104;
            }
            if (huart1.busy) wait = done - t;
        }
        char frame = pick();
        if (!frame) continue;
        if (t >= at && !seen) {
            assert(frame == (stop ? 'S' : 'R') && t == at + wait);
            seen = true;
        }
        if (frame == 'K') assert(t == tel_end);
        if (frame == 'G') assert(t >= tel_end + 8 && t - 26 <= 50);
        assert(frame != 'D' || (!s_tx_k1_len && !s_tx_gyro_len));
        unsigned n = frame == 'K' ? 84 : frame == 'G' ? 68 : frame == 'D' ? 89 :
                     frame == 'R' ? 104 : 5;
        done = t + (n * 10000 + 115199) / 115200;
    }
    assert(seen && wait <= 8 && strchr(uart, 'K') && strchr(uart, 'G') && strchr(uart, 'D'));
}

int main(void)
{
    scenario = "uart_busy";
    running = 1;
    boundary();
    control_first();
    for (unsigned i = 0; i < 8; ++i)
        dv1_off_first(i & 1U, i & 2U, i & 4U ? 'A' : 'E');
    phase_sweep();
    for (unsigned t = 44; t <= 45; ++t)
        for (unsigned at = t + 1; at <= t + 24; ++at) {
            burst(at, false, t);
            burst(at, true, t);
        }
    puts("96 contention cases: each queued control frame used the next free slot");
    return 0;
}
