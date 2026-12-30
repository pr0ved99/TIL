/* Encoder simulation only. Signed PWM is read back through the real motor module. */
#define main old_main
#include "ground_hal.c"
#undef main
int main(void)
{
#if TMR_GROUND179_ENABLED
    /* One real speed sample from trial 177. This tests arithmetic only. */
    g179_axis_t l = {.cps=700}, r = {.cps=410};
    assert(g179_pi(&l,100,0)==64 && g179_pi(&r,100,0)==99);
    l.cps=90;
    r.cps=50;
    assert(g179_pi(&l,100,1)==100 && g179_pi(&r,100,1)==100);
    assert(!g179_pi(&l,99,2) && !g179_pi(&r,121,2));
    l.cps=0;
    r.cps=1000;
    assert(!g179_pi(&l,100,2) && !g179_pi(&r,100,2));
    scenario = "gd1";
#else
    scenario = "gd2";
#endif
    uart_mvp_init(&huart1);
    uart_mvp_start_rx();
    assert(motor_output_init(&htim4) == HAL_OK);
    k1_service_start();
    running = 1;
    char buf[400];
    int64_t count[2] = {0}, prev[2] = {0};
    int cps[2] = {0};
    while (fgets(buf, sizeof buf, stdin)) {
        int pos;
        assert(sscanf(buf,"%u %n",&ms,&pos)==1);
        char *op = buf + pos;
        /* A UART poll can fall between encoder reads. ':' keeps both the
         * timestamp and the ARM tag of the last actual sample. */
        const int keep_sample = *op == ':';
        if (keep_sample) ++op;
        if (*op == '?') {
            int n = air48_log(buf,sizeof buf);
            assert(n > 0 && (size_t)n < sizeof buf && !air48_log(buf,sizeof buf));
            fputs(buf,stdout);
            puts("END log");
            fflush(stdout);
            continue;
        }
        if (*op == '!') estop = 1;
        if (*op == 'u') ++link_usb_errors;
        if (*op == 'e') ++s_error_count;
        if (*op == 'g') link_error = "test";
        if (*op == 'r') --count[0];
        if (*op == 'o') ++count[1];
        if (*op == 'x') air48_channels_ok = false;
        if (*op == 'v') air48_high = false;
        if (*op == 'p') compare[2] = 12;
        if (*op == 'w') inject = 1;
        if (*op == 'b') stream.CR = 0;
        if (*op == 'c') feed("KEEP,GD");
#if TMR_TRACK183_ENABLED
        /* Split a real KEEP across a telemetry tick. The host explicitly
         * completes this one TEL transmission after delivering the suffix. */
        if (*op == '[') {
            scenario = "hold_tel";
            op[strcspn(op, "\n")] = 0;
            feed(op + 1);
        } else if (*op == ']') {
            assert(huart1.busy && s_line_len && g179.pending);
            feed(op + 1);
        } else if (*op == '~' || *op == '%') {
            /* DV1 (%) can apply or stop before this TX completes. */
            assert(huart1.busy);
            if (*op == '~') {
                assert(huart1.busy && dry44.pending && g179.pending && !s_line_len);
            }
            scenario = "gd2";
            huart1.busy = 0;
            HAL_UART_TxCpltCallback(&huart1);
        }
#endif
        if (*op == '#' && !stops) {
            uart_mvp_note_boot(11U);
            complete(ms/100U % 2U == 0, 215000, 150800, 215000);
            k1_service_poll();
        } else if (*op == '$') feed("\x18\nDISARM,seq=4167\n");
        else if (*op >= 'A' && *op <= 'Z') feed(op);
        if (*op == '.' || *op == '#') {
            int step[2] = {0};
            if (op[1] != '\n') assert(sscanf(op+1,"%d,%d",step,step+1)==2);
            for (unsigned i=0; i<2; ++i) {
                if (compare[i+1] || step[i] < 0) count[i] += i ? -step[i] : step[i];
                if (!(ms%100)) {
                    cps[i] = (int)(count[i]-prev[i])*10;
                    prev[i] = count[i];
                }
            }
        }
        if (!keep_sample) {
            air48_encoder_time(ms, ms-ms%100, ms-ms%100);
            uart_mvp_set_encoder_sample(cps[0],cps[1],count[0],count[1],ms,*op!='n');
        }
        air48_gyro_ms = ms;
        ++link_gyro_count;
        air48_preempt();
        for (int i=0; i<10; ++i) uart_mvp_process();
        fputs(uart,stdout);
        uart[0]=0;
        motor_output_applied_t out=motor_output_get_applied();
        printf("END %u %u %d %d %s %u %u\n", air48.phase, dry44.active,
               out.left_signed_permille, out.right_signed_permille,
               air48.reason ? air48.reason : "-", air48.on, air48.off);
        fflush(stdout);
    }
}
