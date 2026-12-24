/* PC-only BNO085 pins and blocking I2C. Runtime IT traffic uses the common mock. */
#define GPIO_PIN_4 4
enum { GPIO_MODE_OUTPUT_OD = 17, GPIO_PULLUP = 1, GPIO_SPEED_FREQ_LOW = 0 };
typedef struct { unsigned Pin, Mode, Pull, Speed; } GPIO_InitTypeDef;
static GPIO_PinState rst;
static unsigned configured, pulses, releases, feature_writes, boot_reads;
static uint32_t low_ms, release_ms;
static const char *boot_script[2] = {"ARI", "ARI"};
static const char *frames;
static unsigned ready_ms[2] = {95, 95};
static char notes[1536];

static void HAL_GPIO_Init(int port, GPIO_InitTypeDef *pin)
{
    assert(!running && port == GPIOC && pin->Pin == GPIO_PIN_4);
    assert(pin->Mode == GPIO_MODE_OUTPUT_OD && pin->Pull == GPIO_PULLUP);
    assert(rst == GPIO_PIN_SET);
    ++configured;
}

static void mock_reset(GPIO_PinState level)
{
    assert(!running && !irqs);
    if (level == GPIO_PIN_RESET) {
        assert(rst == GPIO_PIN_SET && configured == pulses + 1 && pulses < 2);
        low_ms = ms;
        ++pulses;
    } else if (pulses != releases) {
        assert(rst == GPIO_PIN_RESET && ms - low_ms >= 5);
        release_ms = ms;
        frames = boot_script[releases++];
    }
    rst = level;
}

static HAL_StatusTypeDef HAL_I2C_Init(I2C_HandleTypeDef *i)
{
    assert(!running && !irqs && i == &hi2c1 && rst == GPIO_PIN_RESET);
    i->error = 0;
    bus_busy = CASE("stuck_busy") || (CASE("once_busy") && pulses == 1);
    return CASE("init_error") ? HAL_ERROR : HAL_OK;
}

static GPIO_PinState mock_boot_pin(int port, int pin)
{
    if (port == GPIOC && pin == GPIO_PIN_4)
        return CASE("rst_high") ? GPIO_PIN_SET : CASE("rst_low") ? GPIO_PIN_RESET : rst;
    assert(port == GPIOB);
    if (pin == GPIO_PIN_8) return CASE("scl_low") ? GPIO_PIN_RESET : GPIO_PIN_SET;
    if (pin == GPIO_PIN_9) return CASE("sda_low") ? GPIO_PIN_RESET : GPIO_PIN_SET;
    assert(pin == IMU_INT_Pin && releases && rst == GPIO_PIN_SET);
    uint32_t elapsed = ms - release_ms;
    /* Simulate a spurious active INT during initialization. */
    return (elapsed < 90 || (*frames && elapsed >= ready_ms[releases-1])) ?
        GPIO_PIN_RESET : GPIO_PIN_SET;
}

static HAL_StatusTypeDef mock_boot_receive(I2C_HandleTypeDef *i, uint8_t *p)
{
    assert(!running && !irqs && !bus_busy && rst == GPIO_PIN_SET && frames && *frames);
    assert(ms - release_ms >= 90 && mock_boot_pin(GPIOB, IMU_INT_Pin) == GPIO_PIN_RESET);
    ++boot_reads;
    memset(p, 0, 276);
    ms += 25;
    /* Only the prefix is significant for startup. No sample is fabricated as runtime telemetry. */
    switch (*frames++) {
    case 'A': memcpy(p, (uint8_t[]){20,1,0,0,0,1,4,0,0,0,0,128,6}, 13); break;
    case 'R': memcpy(p, (uint8_t[]){5,0,1,0,1}, 5); break;
    case 'I': case 'F':
        memcpy(p, (uint8_t[]){20,0,2,0,0xf1,0,0x84,0,0,0,1}, 11);
        p[9] = frames[-1] == 'F';
        break;
    case 'G': memcpy(p, (uint8_t[]){14,0,3,4,2,7}, 6); break;
    case 'C': memcpy(p, (uint8_t[]){19,128,3,4,2,7}, 6); break;
    case 'X': p[0] = 21; p[1] = 1; break;
    case 'M': p[0] = 3; break;
    case 'Z': break;
    case 'E': i->error = 4; return HAL_ERROR;
    case 'B': return HAL_BUSY;
    case 'T': ms += 75; return HAL_TIMEOUT;
    default: assert(0);
    }
    return HAL_OK;
}
