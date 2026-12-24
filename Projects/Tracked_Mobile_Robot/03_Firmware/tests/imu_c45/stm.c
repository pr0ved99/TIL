/* Run the saved USER CODE initialization and scheduler on a PC. */
#include <stdlib.h>
#define main earlier_cases
#include "sensor_link_host_fixture.c"
#undef main

int main(int argc, char **argv)
{
    assert(argc == 6);
    scenario = argv[1];
    boot_script[0] = argv[2];
    boot_script[1] = argv[3];
    ready_ms[0] = (unsigned)strtoul(argv[4], NULL, 10);
    ready_ms[1] = (unsigned)strtoul(argv[5], NULL, 10);
    ms = CASE("wrap") ? UINT32_MAX - 48U : 100U;
    const uint32_t begin = ms;
    estop = 1;
    #include "start.inc"
    assert(rx && starts == 1 && !stops && rst == GPIO_PIN_SET);
    assert(configured && configured == pulses && releases == pulses && pulses <= 2);
    assert(ms - begin < 2500U && imu_start_count == pulses);
    printf("TEST pulses=%u reads=%u requests=%u elapsed=%u\n", pulses, boot_reads,
           feature_writes, (unsigned)(ms - begin));
    fputs(notes, stdout);
    puts("LOOP");
    running = 1;
    no_packet = CASE("silent");
    for (step = 0; step < 3550; ++step, ++ms) {
        progress();
        adc_progress();
        if (step == 15) feed("PING,seq=11\n");
        if (step == 30) feed("ARM,seq=12\n");
        if (step == 45) feed("DISARM,seq=13\n");
        #include "step.inc"
        assert(!motor_left_duty_permille && !motor_right_duty_permille);
        assert(!s_has_accepted_cmd && !s_encoder_arm_valid && !stops);
        if (step == 499) {
            assert(strstr(uart, "PONG,seq=11,") && strstr(uart, "ERR,seq=12,type=ARM,"));
            assert(strstr(uart, "ACK,seq=13,type=DISARM,"));
        }
        if (step % 500 == 499) uart[0] = 0;
        fputs(usb, stdout);
        usb[0] = 0;
    }
    assert(!link_usb_errors && !s_k1_stats.invalid_blocks && s_k1_stats.processed == 35);
    assert(link_poll_max_ms == 1 && link_enc_max_ms == 5);
    assert(link_error ? (!irqs && !link_gyro_count) : (irqs == 3 && link_gyro_count >= 34));
    printf("END %s\n", link_error ? link_error : "OK");
}
