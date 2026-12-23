/* Reuse the C-38 host's ESP32 implementation. Begin just after the DISARM ACK. */
#include "esp_core.inc"

int main(int argc, char **argv)
{
    assert(argc == 2);
    const char *fault = argv[1];
    dp.phase = DP_STOP_TEL;
    dp.waiting = dp.calculated = true;
    dp.base = 1;
    dp.last_ack_tick = 1000;
    dp.sent_at = 1000;
    assert(motor_bench_decode("MXULF090050143", &dp.plan.air));
    stm_telemetry_t t = {.valid=true, .encoder_valid=true, .state="DISARMED", .reason="DISARM",
                         .last_seq=4096, .t_ms=1100, .encoder_t_ms=1100, .rx_ms=1100};
    if (!strcmp(fault, "aborted")) dp.failure = "sensor";
    if (!strcmp(fault, "before_ack")) dp.phase = DP_STOP;
    accept_bench_telemetry(&t, 1100);
    assert(dp.phase != DP_PASS);
    t.rx_ms = t.encoder_t_ms = t.t_ms = 1200;
    if (!strcmp(fault, "moving")) ++t.left_count;
    if (!strcmp(fault, "opposite")) ++t.right_count;
    if (!strcmp(fault, "late")) t.encoder_t_ms = t.t_ms = 1201;
    if (!strcmp(fault, "seq")) --t.last_seq;
    if (!strcmp(fault, "encoder")) t.encoder_t_ms -= 21;
    if (!strcmp(fault, "uart")) ++t.err;
    if (!strcmp(fault, "speed")) ++t.left_cps;
    if (!strcmp(fault, "timeout")) check_bench_deadlines(1500);
    else accept_bench_telemetry(&t, 1200);
    puts(dp.phase==DP_PASS ? "pass" : dp.phase==DP_ABORTED ? "aborted" :
         dp.phase==DP_UNCONFIRMED ? "unconfirmed" : "waiting");
    return 0;
}
