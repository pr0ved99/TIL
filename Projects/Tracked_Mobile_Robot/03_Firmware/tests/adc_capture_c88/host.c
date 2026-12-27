/* C-88. Native stub only. Use the real callbacks, scheduler and UART handlers.
 * The LED and motor mocks reject attempts to start PWM or set nonzero outputs. */
#include <time.h>
#include <stdlib.h>
#if TMR_ADC_CAPTURE88_ENABLED
static struct { unsigned LOAD, VAL; } systick = {83999U, 83999U};
#define SysTick (&systick)
#endif
#define HAL_DMA_GetError(handle) 0U
#define main previous_main
#include "sensor_link_host_fixture.c"
#undef main

static void echo(void)
{
    static unsigned round;
    const char *offer = strstr(uart, "S41,");
    if (offer && !CASE("unpaired") && !(CASE("timeout_peer") && step >= 34000)) {
        sensor41_t m;
        assert(sensor41_read(offer, SENSOR41_LEN, 'S', &m));
        m.esp = CASE("peer") && step >= 34000 ? 99U : 0x87654321U;
        m.round = ++round;
        char reply[SENSOR41_LEN+2];
        assert(sensor41_write(reply, sizeof reply, 'E', m) == SENSOR41_LEN+1);
        feed(reply);
    }
    uart[0] = 0;
}

static void block(unsigned seq)
{
    unsigned half = (seq-1U) & 1U;
    complete(half, 200, 150800, 200);
    uint16_t *p = samples + half * 1400U;
    for (unsigned i=0; i<200U; ++i) {
        unsigned j = seq*200U+i;
        p[i*7] = j%5;
        p[i*7+1] = 1506+j%5;
        p[i*7+2] = (j+2)%6;
        for (unsigned ch=3; ch<7; ++ch)
            p[i*7+ch] = (j*(ch+1)+seq+ch) % 4096U;
        if (CASE("voltage") && seq==340) p[i*7+2] = 2200;
    }
    if (seq==265 && CASE("range")) p[7*20+3] = 4096;
    if (seq==313 && CASE("bad_last")) p[1399] = 4096;
    if (seq==251 && CASE("pre_overwrite")) {
        scenario = "overwrite";
        counter_reads = 0;
    }
    if (seq==275 && CASE("dma")) stream.CR = 0;
}

#if TMR_ADC_CAPTURE88_ENABLED
/* CPU averages on the host only. Exclude printing and input generation. */
static void bench(void)
{
    enum { ITER = 20000 };
    char line[256];
    volatile unsigned sink = 0;
    assert(s_c88.state == C88_SUBMITTED);
    assert(capture88_format(line, C88_BYTES) < 0);
    memset(samples, 0, 2800U*sizeof *samples);
    clock_t begin = clock();
    for (unsigned i=0; i<ITER; ++i) {
        s_c88.count = 0;
        s_c88.state = C88_COPY;
        capture88_copy((k1_completion_t){C88_PRE, i, 0});
        sink += s_c88.words[i%1400U];
    }
    clock_t mid = clock();
    for (unsigned i=0; i<ITER; ++i) {
        s_c88.count = 1400;
        capture88_copy((k1_completion_t){C88_MID, i, 1});
        sink += s_c88.words[1400U + i%70U];
    }
    clock_t hash = clock();
    for (unsigned i=0; i<ITER; ++i) {
        s_c88.hashed = 0;
        capture88_hash();
        sink ^= s_c88.crc;
    }
    clock_t encode = clock();
    for (unsigned i=0; i<ITER; ++i) {
        s_c88.part = i%120U;
        assert(capture88_format(line, sizeof line) == 179);
        sink += line[173];
    }
    clock_t end = clock();
    double ns = 1e9/CLOCKS_PER_SEC/ITER;
    fprintf(stderr, "HOST_NS %.0f %.0f %.0f %.0f check=%u\n",
            (mid-begin)*ns, (hash-mid)*ns, (encode-hash)*ns, (end-encode)*ns, sink);
}
#endif

int main(int argc, char **argv)
{
    assert(argc == 2);
    scenario = argv[1];
    ms = 100;
    estop = 1;
    #include "start.inc"
    assert(rx && !motor_timer);
    running = 1;
#if TMR_ADC_CAPTURE88_ENABLED
    systick.VAL = 41999;
    assert(capture88_us() == ms*1000U+500U);
    systick.VAL = 83999;
    assert(s_k1_last_ms == ms);
    assert(capture88_room(ms+79U) && !capture88_room(ms+80U));
    assert(!capture88_room(ms+99U));
    uint32_t peak = 0;
    capture88_peak(ms*1000U-31U, &peak);
    assert(peak == 31U);
#endif
    unsigned max_age=0, current=0, ack=0;
    for (step=0; step<46100; ++step, ++ms) {
        /* The shared short fixture always supplies gyro sequence 7. Advance
         * the sample number in this mock so the 46-second trace is valid. */
        int gyro = hi2c1.busy && pending == 19;
        progress();
        if (gyro) incoming[10] = (uint8_t)(step/100U);

        if (usb[0]) {
            if (!strncmp(usb, "DRAW1,", 6) || !strncmp(usb,"DSTAT1,",7))
                fprintf(stderr, "PACKET %u %u\n", step-1U-tx_size/11U, tx_size);
            fputs(usb, stdout);
            usb[0] = 0;
        }
        if (step==1U) feed("PING,seq=1\n");
        if (step==700U) feed("ARM,seq=2\n");
        if (step==800U) feed("CMD,seq=3,vx_mmps=100,w_mradps=0,timeout_ms=300\n");
        if (step==34005U && CASE("release")) estop = 0;
        if (step==34005U && CASE("encoder")) --htim3.counter;
        if (step==34005U && CASE("usb_error")) ++link_usb_errors;
        if (step==26500U && CASE("early_stop")) feed("DISARM,seq=88\n");
        if (step==33970U && CASE("stop")) {
#if TMR_ADC_CAPTURE88_ENABLED
            assert(huart2.busy && !memcmp(saved,"DRAW1,",6));
#endif
            feed("DISARM,seq=88\n");
        }
        if (step==43510U && CASE("no_end")) feed("DISARM,seq=88\n");
        if (step && step%100U==0 && !stops) block(step/100U);
        int busy = huart2.busy;
        int stalled = CASE("outage") && step>=34000U && step<34700U;
        if (stalled) huart2.busy=1;
        #include "step.inc"
        if (stalled) huart2.busy=busy;
        assert(!motor_timer && s_state==ROBOT_FAULT && s_estop_latched);
        assert(!s_has_accepted_cmd && !s_encoder_arm_valid && !s_tx_fault);
        assert(!strstr(uart, "DRAW1") && !strstr(uart, "DSTAT1"));
        if (step==34005U && CASE("release")) assert(s_reason == ROBOT_REASON_ESTOP_LATCHED);
        if (strstr(uart, "ACK,seq=88,type=DISARM,")) ack=step;
        if (step==700U) assert(strstr(uart,"ERR,seq=2,type=ARM,code=ESTOP_LATCHED"));
        if (step==800U) assert(strstr(uart,"ERR,seq=3,type=CMD,code=ESTOP_LATCHED"));
        echo();
        if (!busy && huart2.busy && !memcmp(saved,"CURRENT_ADC,",12)) {
            char copy[256];
            unsigned acquired;
            memcpy(copy,saved,tx_size);
            copy[tx_size]=0;
            assert(sscanf(copy,"CURRENT_ADC,seq=%*u,ms=%u,", &acquired)==1);
            if (ms-acquired>max_age) max_age=ms-acquired;
            ++current;
        }
        /* Poison both halves after every poll. A deferred DMA pointer cannot work. */
        if (step && step%100U==0) memset(samples,0xa5,2800U*sizeof *samples);
    }
    assert(link_poll_max_ms == 1 && link_enc_max_ms == 5);
    assert(!CASE("stop") || ack == 33970U);
    assert(!CASE("early_stop") || ack == 26500U);
    assert(!CASE("no_end") || ack == 43510U);
    fprintf(stderr, "SUMMARY %u %u %u %u %u %u %u %u\n", current, max_age, link_poll_max_ms,
            link_enc_max_ms, link_usb_errors, s_adcq_dropped, s_k1_stats.processed, ack);
#if TMR_ADC_CAPTURE88_ENABLED
    fprintf(stderr, "C88 %zu %u %u %u\n", sizeof s_c88, s_c88.count, s_c88.part, s_c88.state);
    if (CASE("bench")) bench();
#endif
    return 0;
}
