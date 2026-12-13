/* Parts of the native STM32 fixture. Simulate only the initial I2C transactions.
 * The runtime gyro path uses the existing simulated HAL and the saved main loop. */
static const char *packets;
static uint32_t initial_ms, epoch, ready_at;
static unsigned resets, configures, starts, received;
static char notes[768];

static GPIO_PinState boot_pin(void)
{
    return (*packets && ms - epoch >= ready_at) ? GPIO_PIN_RESET : GPIO_PIN_SET;
}

static HAL_StatusTypeDef boot_log(const uint8_t *p, unsigned n)
{
    assert(strlen(notes) + n < sizeof notes);
    strncat(notes, (const char *)p, n);
    return HAL_OK;
}

HAL_StatusTypeDef HAL_I2C_Master_Receive(I2C_HandleTypeDef *i, unsigned addr,
                                         uint8_t *p, unsigned n, unsigned limit)
{
    assert(i == &hi2c1 && !running && !starts && addr == 0x96 && n == 276);
    assert(boot_pin() == GPIO_PIN_RESET && limit == 100);
    memset(p, 0, n);
    ms += 6;
    ++received;
    /* Synthetic buffers. A, I, R start with the recorded 12/12 boot prefixes. */
    switch (*packets++) {
        case 'A': memcpy(p, (uint8_t[]){20,1,0,0,0,1,4,0,0,0,0,128,6}, 13); break;
        case 'R': memcpy(p, (uint8_t[]){5,0,1,0,1}, 5); break;
        case 'I': case 'F':
            memcpy(p, (uint8_t[]){20,0,2,0,0xf1,0,0x84,0,0,0,1,0,0}, 13);
            p[9] = packets[-1] == 'F';
            break;
        case 'G': memcpy(p, (uint8_t[]){19,0,3,4,0xfb,0,0,0,0,2,7}, 11); break;
        /* 09: measured 4-byte header, synthetic payload. Deliberately resembles a gyro. */
        case 'C': memcpy(p, (uint8_t[]){192,128,3,1,0xfb,0,0,0,0,2,7}, 11); break;
        case 'N': memcpy(p, (uint8_t[]){24,0,3,2,0xfb,0,0,0,0,2,8}, 11); break;
        case 'K': memcpy(p, (uint8_t[]){192,128,2,1}, 4); break;
        case 'L': memcpy(p, (uint8_t[]){21,129,3,1}, 4); break;
        case 'T': memcpy(p, (uint8_t[]){3,128,3,1}, 4); break;
        case 'E': return HAL_ERROR;
        case 'M': p[0] = 3; break;
        case 'Z': break;
        default: assert(0);
    }
    return HAL_OK;
}

HAL_StatusTypeDef HAL_I2C_Master_Transmit(I2C_HandleTypeDef *i, unsigned addr,
                                          uint8_t *p, unsigned n, unsigned limit)
{
    assert(i == &hi2c1 && !running && !starts && addr == 0x96 && limit == 100);
    if (n == 5) {
        assert(!memcmp(p, (uint8_t[]){5,0,1,0,1}, 5));
        assert(!resets && !received && !configures && ms - initial_ms == 500U);
        ++resets;
        if (CASE("reset_nack")) return HAL_ERROR;
        if (CASE("bus_busy")) return HAL_BUSY;
        if (CASE("write_timeout")) { ms += 100; return HAL_TIMEOUT; }
        epoch = ms;
        ready_at = CASE("retry_edge") ? 500U : 140U;
    } else {
        const uint8_t set[21] = {21,0,2,0,0xfd,2,0,0,0,0xa0,0x86,1};
        assert(n == sizeof set && !memcmp(p, set, n) && !configures);
        ++configures;
        if (CASE("set_nack")) return HAL_ERROR;
    }
    return HAL_OK;
}

/* RUN */
int main(int argc, char **argv)
{
    assert(argc == 4);
    scenario = argv[1];
    packets = argv[2];
    ready_at = (uint32_t)strtoul(argv[3], NULL, 10);
    initial_ms = epoch = ms = CASE("wrap") ? UINT32_MAX - 240U : 0U;
    estop = 1;
    TIM_HandleTypeDef htim4 = {.Instance = TIM4};
    #include "start.inc"
    const uint32_t startup_ms = ms - initial_ms;
    assert(starts == 2 && rx && startup_ms <= 1700U);
    assert(!motor_left_duty_permille && !motor_right_duty_permille);
    assert(strstr(notes, "ENC_SELF_TEST,wrap=PASS,millirpm=PASS"));
    if (CASE("saved_header")) {
        assert(imu_boot_count && imu_boot_log[0].size == 4);
        assert(!memcmp(imu_boot_log[0].prefix, (uint8_t[]){192,128,3,1}, 4));
        assert(!strcmp(imu_boot_log[0].event, "ready_packet_format"));
    }
    if (CASE("skip_header")) {
        assert(strstr(notes, "IMU_SKIP,ch=3,len=192,seq=1\r\n"));
        assert(imu_boot_count && !strcmp(imu_boot_log[0].event, "skip_cont"));
        assert(imu_boot_log[0].size == 4);
        assert(!memcmp(imu_boot_log[0].prefix, (uint8_t[]){192,128,3,1}, 4));
    } else {
        assert(!strstr(notes, "IMU_SKIP,"));
    }
    assert((strstr(notes,"IMU_GYRO,TX_OK") != NULL) == gyro_stream_enabled);
    assert((strstr(notes,"IMU_RECOVERY,first_int_timeout,reset_tx_ok") != NULL)
            == (resets && !CASE("reset_nack") && !CASE("bus_busy") && !CASE("write_timeout")));
    if (wait_error) assert(strstr(notes, wait_error));
    running = 1;
    no_packet = 1;
    for (step = 0; step < 1300; ++step, ++ms) {
        progress();
        if (step == 10) feed("PING,seq=11\n");
        if (step == 20) feed("DISARM,seq=12\n");
        #include "step.inc"
        assert(s_state == ROBOT_FAULT && !s_has_accepted_cmd && !s_encoder_arm_valid);
        assert(!motor_left_duty_permille && !motor_right_duty_permille && !s_tx_fault);
    }
    assert(strstr(uart,"PONG,seq=11,") && strstr(uart,"ACK,seq=12,type=DISARM,"));
    assert(strstr(uart,"TEL,") && strstr(usb,"ENC,seq=") && !link_usb_errors);
    if (!link_error) assert(link_gyro_count >= 10);
    assert((strstr(uart, "IMU_GYRO,rx_ms=") != NULL) == (link_gyro_count != 0));
    assert((strstr(usb, "IMU_GYRO,rx_ms=") != NULL) == (link_gyro_count != 0));
    printf("%s %u %u %u %u %u\n", link_error ? link_error : "OK",
           resets, configures, (unsigned)link_gyro_count, received, (unsigned)startup_ms);
    return 0;
}
