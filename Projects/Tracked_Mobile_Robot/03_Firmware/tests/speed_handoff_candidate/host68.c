#include <stdlib.h>

/* After publishing, before the controller sees a frame. */
static void faults68(unsigned elapsed)
{
    if (elapsed == 695 && CASE("before_skew")) --clocks68.tim5_ms;
    if (elapsed == 500 && CASE("apply_error")) {
        /* Real motor_output_set_signed will fail if there is no timer.
         * Test this at zero only, before either channel is enabled. */
        motor_timer = NULL;
    }
    if (elapsed == 850) {
        if (CASE("skew")) --clocks68.tim3_ms;
        if (CASE("missing_snapshot")) --snapshot68;
        if (CASE("untrusted")) s_encoder_sample.valid = false;
    }
    if (elapsed == 900 && CASE("bad_cps")) ++s_left_cps;
}

/* Simulated 1 ms foreground loop. Encoder counters come from an external
 * script, never from the requested CPS or the controller's returned duties. */
int main(int argc, char **argv)
{
    assert(argc == 4);
    scenario = argv[1];
    int dir = atoi(argv[2]);
    unsigned offset = (unsigned)atoi(argv[3]);
    assert((dir == 1 || dir == -1) && offset < 100U);
    ms = CASE("wrap") ? UINT32_MAX-825U : 1000U;
    #include "start.inc"
    running = 1;
    assert(motor_timer == &htim4);
    speed = (speed68_t){.enabled=!CASE("legacy"), .arm=10, .target=dir*320};
    if (CASE("wrong_grant")) speed.arm = 11;
    const uint32_t epoch = ms;
    unsigned seq = 12;
    char line[128];
    int prev_l = 0, prev_r = 0;
    unsigned first = 0, attach = 0, correction = 0, off = 0, closed = 0, updates = 0;
    bool sent_echo = false;
    unsigned last_cps = 0;
    unsigned result = 0, fault = 0, sides = 0, sent_ms = 0;
    for (step = 0; step < 2500; ++step, ++ms) {
        uint32_t elapsed = ms - epoch;
        if (elapsed == 851 && (CASE("gap20") || CASE("gap21"))) {
            ms += CASE("gap20") ? 19 : 20;
            elapsed = ms - epoch;
        }
        usb[0] = 0;
        progress();
        if (huart1.busy) {
            huart1.busy = 0;
            HAL_UART_TxCpltCallback(&huart1);
        }
        writes68[0] = writes68[1] = 0;
        if (elapsed == 10) feed("DUTY_LIFTED,seq=9,arm=10\n");
        if (elapsed == 30) feed("ARM,seq=10\n");
        if (elapsed == 45) feed("CMD,seq=11,vx_mmps=0,w_mradps=0,timeout_ms=300\n");
        if (elapsed == 100 + offset) {
            snprintf(line, sizeof line,
                "%s,seq=12,arm=10,mode=DOWN,dir=%c,lo=70,hi=%u,step=1\n",
                CASE("single") ? "DUTY_LEFT" : "DUTY_START",
                dir > 0 ? 'F' : 'R', CASE("range") ? 71U : 70U);
            feed(line);
        }
        unsigned renewal = 100U;
        if ((CASE("lease299") || CASE("lease300")) && elapsed > 800U && elapsed <= 1100U)
            renewal = CASE("lease299") ? 299U : 300U;
        if (CASE("timeout_start") && elapsed > 300) renewal = 500;
        if (CASE("timeout_p") && elapsed > 800) renewal = 500;
        if (preview.phase == PREVIEW_WAIT_KEEP && ms - s_last_cmd_ms >= renewal &&
            !(elapsed >= 1499 && CASE("pending_end")) &&
            !(elapsed >= 799 && CASE("partial"))) {
            if (quiet_sent && !sent_echo && !CASE("missing_echo")) {
                snprintf(line, sizeof line, "DUTY_KEEP,seq=%u,arm=10,quiet=%u,since=%u\n",
                    ++seq, bench_index, quiet_since);
                sent_echo = true;
            } else {
                snprintf(line, sizeof line, "DUTY_KEEP,seq=%u,arm=10\n", ++seq);
            }
            feed(line);
        }
        if ((CASE("estop_start") && elapsed == 600) ||
            (CASE("estop_attach") && elapsed == 700) ||
            (CASE("estop_correct") && elapsed == 800) ||
            (CASE("estop_p") && elapsed == 850)) estop = 1;
        if ((CASE("release_start") && elapsed == 600) ||
            (CASE("release_attach") && elapsed == 700) ||
            (CASE("release_correct") && elapsed == 800) ||
            (CASE("release_p") && elapsed == 850) ||
            (CASE("release_done") && elapsed == 2095))
            feed("DISARM,seq=73\n");
        if (elapsed == 799 && CASE("partial")) feed("DIS");
        if (elapsed == 1499 && CASE("pending_end")) feed("DIS");
        if (elapsed == 1501 && CASE("pending_end")) feed("ARM,seq=77\n");
        if (elapsed == 850) {
            if (CASE("cancel")) feed("\x18\n");
            if (CASE("stale_keep")) feed("DUTY_KEEP,seq=13,arm=10\n");
            if (CASE("wrong_arm")) ++s_encoder_arm_seq;
            if (CASE("uart")) uart_mvp_on_uart_error(&huart1);
            if (CASE("zero")) speed.target = 0;
            if (CASE("flip")) speed.target = -speed.target;
            if (CASE("bad_left")) ++motor_left_duty_permille;
            if (CASE("bad_right")) ++motor_right_duty_permille;
        }
        /* Obsolete traffic after close must never revive a run. */
        if (closed && elapsed == closed + 20) feed("DUTY_KEEP,seq=45,arm=10\n");
        if (closed && elapsed == closed + 40) feed("ARM,seq=10\n");
        if (prev_l || prev_r) {
            unsigned age = elapsed - first;
            int a = (int)(age*30U/100U), b = (int)(age*32U/100U);
            if (CASE("no_left")) a = 0;
            if (CASE("no_right")) b = 0;
            if (CASE("late_start")) b = age < 250 ? 0 : (int)((age-250U)*32U/100U);
            if (CASE("stall_left") && age >= 300) a = 90;
            if (CASE("stall_right") && age >= 300) b = 96;
            if (CASE("backward") && age >= 350) b = 100;
            if (CASE("cap") && age > 300) a = 90 + (int)((age-300U)/100U);
            if (CASE("change") && age > 300) {
                a = 90 + (int)((age-300U)*36U/100U);
                b = 96 + (int)((age-300U)*26U/100U);
            }
            htim3.counter = (32768U - (uint32_t)(dir*a)) & 65535U;
            htim5.counter = 0x80000000U + (uint32_t)(dir*b);
        }
        #include "step.inc"
        if (strstr(uart, "DUTY_RESULT,")) {
            assert(sent_echo && !result);
            result = 1;
            sent_ms = elapsed;
        }
        if (strstr(uart, "DUTY_ABORT,")) {
            assert(!fault && strstr(uart, ",code="));
            assert(sscanf(strstr(uart, ",code="), ",code=%u,sides=%u", &fault, &sides) == 2);
        }
        uart[0] = 0;
        motor_output_applied_t out = motor_output_get_applied();
        int l = out.left_signed_permille, r = out.right_signed_permille;
        assert(compare[0] == 4421U*(unsigned)abs(l)/1000U);
        assert(compare[1] == 4421U*(unsigned)abs(r)/1000U);
        assert(writes68[0] <= 1 && writes68[1] <= 1);
        assert(abs(l) <= 100 && abs(r) <= 100);
        assert((!l && !r) || (l*dir > 0 && r*dir > 0 && !estop &&
            s_state == ROBOT_ARMED && preview.phase == PREVIEW_WAIT_KEEP && !off));
        if (!first && l) first = elapsed;
        if (first && !l && !off) off = elapsed;
        if (!closed && preview.phase == PREVIEW_CLOSED) closed = elapsed;
        if (closed) assert(!l && !r && !speed.tracking && s_state != ROBOT_ARMED);
        const char *event = NULL;
        if (speed.tracking && !attach) {
            attach = elapsed;
            assert(speed.loop.result.status == P67_HOLD && !writes68[0] && !writes68[1]);
            assert(l == prev_l && r == prev_r && l == dir*70 && r == dir*70);
            assert(preview.trial.side[0].rolling && preview.trial.side[1].rolling);
            assert(snapshot68 == clocks68.tim3_ms && snapshot68 == clocks68.tim5_ms);
            last_cps = snapshot68;
            event = "attach";
        }
        if (speed.tracking && speed.loop.result.status == P67_COMPUTED) {
            assert(snapshot68 - last_cps >= 100U && snapshot68 == clocks68.tim3_ms &&
                   snapshot68 == clocks68.tim5_ms);
            last_cps = snapshot68;
            if (!correction) correction = elapsed;
            ++updates;
            event = "correct";
        }
        if (first && elapsed == first) event = "start";
        if (off && elapsed == off) event = "zero";
        if (closed && elapsed == closed) event = "closed";
        if (event) printf("%s,%u,%u,%d,%d,%d,%d,%u,%u,%u\n",
            event, elapsed, snapshot68-epoch, s_left_cps, s_right_cps, l, r,
            compare[0], compare[1], bench_index);
        if (writes68[0] || writes68[1]) {
            assert((l != prev_l || r != prev_r) && !closed);
            assert(elapsed == first || (event && !strcmp(event, "correct")));
        }
        if (closed && first) assert(off && off <= closed);
        prev_l = l;
        prev_r = r;
    }
    assert(!prev_l && !prev_r && closed && !(result && fault));
    assert(!s_tx_fault);
    printf("END,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u,%u\n", first, attach, correction, off,
           closed, updates, result, fault, sides, preview.trial.phase, s_reason, bench_index, sent_ms);
    return 0;
}
