/* Native PC only. One isolated process per scenario, no serial device. */
#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

typedef enum { HAL_OK, HAL_ERROR, HAL_BUSY, HAL_TIMEOUT } HAL_StatusTypeDef;
typedef enum { GPIO_PIN_RESET, GPIO_PIN_SET } GPIO_PinState;
typedef struct { void *Instance; uint32_t counter; } TIM_HandleTypeDef;
typedef struct { int busy; uint32_t RxState, ErrorCode, mock_rx_drains; } UART_HandleTypeDef;
enum { HAL_UART_ERROR_NONE = 0, HAL_UART_ERROR_PE = 1, HAL_UART_ERROR_NE = 2,
       HAL_UART_ERROR_FE = 4, HAL_UART_ERROR_ORE = 8, HAL_UART_STATE_BUSY_RX = 34 };
#define GPIO_PIN_10 10
static unsigned mock_rx_low, mock_arm_fail, mock_usb_fail;
#define __HAL_UART_CLEAR_OREFLAG(u) (++(u)->mock_rx_drains)
typedef struct { int busy, error; } I2C_HandleTypeDef;
enum { RESET, HAL_UART_STATE_READY = 0, HAL_I2C_STATE_READY = 0, HAL_I2C_ERROR_NONE = 0,
       I2C1_EV_IRQn = 1, I2C1_ER_IRQn = 2 };
#define GPIOA 1
#define GPIOB 2
#define GPIOC 3
#define GPIO_PIN_1 1
#define GPIO_PIN_5 5
#define GPIO_PIN_7 7
#define GPIO_PIN_8 8
#define GPIO_PIN_9 9
#define GPIO_PIN_13 13
#define TIM4 ((void *)4)
#define TIM_CHANNEL_1 1
#define TIM_CHANNEL_2 2
#define TIM_CHANNEL_ALL 3
#define __HAL_TIM_GET_AUTORELOAD(t) 999U
#define __HAL_TIM_SET_COMPARE(t,c,v) assert((v) == 0U)
#define __HAL_TIM_GET_COUNTER(t) ((t)->counter)
#define __HAL_TIM_SET_COUNTER(t,v) ((t)->counter = (v))
#define __HAL_I2C_GET_FLAG(i,flag) (bus_busy)
#define __get_PRIMASK() 0U
#define __disable_irq() ((void)0)
#define __set_PRIMASK(mask) ((void)(mask))
#define HAL_I2C_GetState(i) ((i)->busy)
#define HAL_I2C_GetError(i) ((i)->error)
#define HAL_UART_GetState(u) ((u)->busy)
#define HAL_I2C_EV_IRQHandler(i) ((void)(i))
#define HAL_I2C_ER_IRQHandler(i) ((void)(i))
#define HAL_NVIC_SetPriority(i,p,s) assert((p) == 1U && (s) == 0U)
#define HAL_NVIC_EnableIRQ(i) (irqs |= (i))
#define HAL_NVIC_DisableIRQ(i) (irqs &= ~(i))

#include "main.h"
static uint32_t ms, step, irqs;
static TIM_HandleTypeDef htim3, htim5;
static UART_HandleTypeDef huart1, huart2;
static I2C_HandleTypeDef hi2c1;
static const char *scenario;
static int running, bus_busy, no_packet, estop;
static uint8_t *rx, *incoming;
static const uint8_t *outgoing;
static char usb[8192], uart[16384], saved[256];
static unsigned pending, tx_size, tx_done, reads;
#define CASE(name) (strcmp(scenario, name) == 0)

#if TMR_K1_RUNTIME_ENABLED
#include "imu_c45/boot_hal.h"
#endif

uint32_t HAL_GetTick(void) { return ms; }
void Error_Handler(void) { assert(0); }
void HAL_Delay(uint32_t delay)
{
    assert(!running);
    ms += delay;
    if (CASE("stop_pending")) bus_busy = 0;
}
GPIO_PinState HAL_GPIO_ReadPin(int port, int pin)
{
    if (port == GPIOA && pin == GPIO_PIN_10) return mock_rx_low ? GPIO_PIN_RESET : GPIO_PIN_SET;
    if (pin == ESTOP_SENSE_Pin) return estop ? GPIO_PIN_SET : GPIO_PIN_RESET;
#if TMR_K1_RUNTIME_ENABLED
    if (!running && configured) return mock_boot_pin(port, pin);
#endif
    assert(pin == IMU_INT_Pin);
    return no_packet ? GPIO_PIN_SET : GPIO_PIN_RESET;
}
void HAL_GPIO_WritePin(int port, int pin, GPIO_PinState level)
{
#if TMR_K1_RUNTIME_ENABLED
    if (port == GPIOC && pin == GPIO_PIN_4) { mock_reset(level); return; }
#endif
    assert(level == GPIO_PIN_RESET);
}
HAL_StatusTypeDef HAL_TIM_PWM_Start(TIM_HandleTypeDef *t, int ch) { assert(0); return HAL_ERROR; }
HAL_StatusTypeDef HAL_TIM_PWM_Stop(TIM_HandleTypeDef *t, int ch) { return HAL_OK; }
HAL_StatusTypeDef HAL_TIM_Encoder_Start(TIM_HandleTypeDef *t, int ch)
{ assert((t == &htim3 || t == &htim5) && ch == TIM_CHANNEL_ALL); return HAL_OK; }
HAL_StatusTypeDef HAL_UART_Receive_IT(UART_HandleTypeDef *u, uint8_t *p, unsigned count)
{
    assert(u == &huart1 && count == 1);
    if (mock_arm_fail) return HAL_ERROR;
    /* Align the original C-22 ADC timeline after the independent IMU startup. */
    if (!running && !rx && CASE("replay")) assert(scanf("%u", &ms) == 1);
    u->ErrorCode = HAL_UART_ERROR_NONE;
    rx = p;
    return HAL_OK;
}
HAL_StatusTypeDef HAL_UART_Transmit(UART_HandleTypeDef *u, uint8_t *p, unsigned n, unsigned limit)
{
    assert(!running && u == &huart2);
#if TMR_K1_RUNTIME_ENABLED
    assert(strlen(notes) + n < sizeof notes);
    strncat(notes, (const char *)p, n);
#endif
    return HAL_OK;
}
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *u);
HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *u, const uint8_t *p, unsigned n)
{
    assert(running && !u->busy);
    if (u == &huart2) {
        if (mock_usb_fail && n >= 12 &&
            (CASE("adcq_usb_fail") ? !memcmp(p, "ADCQ1,", 6) :
             CASE("adcr_usb_fail") ? !memcmp(p, "ADCR1,", 6) : !memcmp(p, "CURRENT_ADC,", 12))) {
            --mock_usb_fail;
            return HAL_ERROR;
        }
        assert(n < sizeof saved);
        memcpy(saved, p, n);
        tx_size = n;
        outgoing = p;
        tx_done = step + 1U + n / 11U;
        u->busy = 1;
    } else {
        assert(u == &huart1 && strlen(uart) + n < sizeof uart);
        strncat(uart, (const char *)p, n);
        if (CASE("uart_busy") || (CASE("hold_tel") && n >= 4 && !memcmp(p, "TEL,", 4))) {
            u->busy = 1;
        } else {
            HAL_UART_TxCpltCallback(u);
        }
    }
    return HAL_OK;
}
HAL_StatusTypeDef HAL_I2C_Master_Receive(I2C_HandleTypeDef *i, unsigned addr,
                                         uint8_t *p, unsigned n, unsigned limit)
{
    assert(!running && n == 276 && addr == 0x96);
    if (CASE("boot_fail")) return HAL_ERROR;
#if TMR_K1_RUNTIME_ENABLED
    if (pulses) return mock_boot_receive(i, p);
#endif
    p[0] = 14; p[2] = 3; p[4] = 2;
    return HAL_OK;
}
HAL_StatusTypeDef HAL_I2C_Master_Transmit(I2C_HandleTypeDef *i, unsigned addr,
                                          uint8_t *p, unsigned n, unsigned limit)
{
    assert(!running && addr == 0x96 && n == 21 && p[5] == 2);
#if TMR_K1_RUNTIME_ENABLED
    const uint8_t request[21] = {21,0,2,0,0xfd,2,0,0,0,0xa0,0x86,1};
    assert(!memcmp(p, request, n));
    ++feature_writes;
    if (CASE("stop_busy") || CASE("stop_pending")) bus_busy = 1;
    if (CASE("tx_fail") || (CASE("tx_retry") && pulses == 1)) {
        i->error = 4;
        return HAL_ERROR;
    }
#endif
    return HAL_OK;
}
HAL_StatusTypeDef HAL_I2C_Master_Receive_IT(I2C_HandleTypeDef *i, unsigned addr,
                                            uint8_t *p, unsigned n)
{
    assert(running && i == &hi2c1 && !i->busy && !bus_busy && irqs == 3 && addr == 0x96);
    pending = n;
    incoming = p;
    i->busy = 1;
    ++reads;
    return HAL_OK;
}

#include "uart_frame_parser.c"
#include "ring_buffer.c"
#include "distance_move.c"
#include "drive_command_mapper.c"
#include "motor_output.c"
#include "encoder_speed.c"
#include "uart_mvp_protocol.c"
#if TMR_K1_RUNTIME_ENABLED
#include "mock_adc.h"
#endif
#include "functions.inc"
#if TMR_K1_RUNTIME_ENABLED
#include "cases.inc"
#endif

static void feed(const char *line)
{
    while (*line) {
        *rx = (uint8_t)*line++;
        HAL_UART_RxCpltCallback(&huart1);
    }
}

static void progress(void)
{
    if (huart1.busy && step % 9U == 0U) {
        huart1.busy = 0;
        HAL_UART_TxCpltCallback(&huart1);
    }
    if (huart2.busy) {
        assert(!memcmp(saved, outgoing, tx_size));
        if (step == tx_done) {
            assert(strlen(usb) + tx_size < sizeof usb);
            strncat(usb, (const char *)outgoing, tx_size);
            huart2.busy = 0;
            HAL_UART_TxCpltCallback(&huart2);
        }
    }
    if (step % 100 == 0 && !CASE("silent")) no_packet = 0;
    bus_busy = CASE("busy") && step % 100 < 7;
    if (hi2c1.busy && !CASE("timeout") && irqs) {
        const uint8_t data[] = {19,0,3,4,0xfb,0,0,0,0, 2,7,3,0,0,2,0,254,0,1,
                                2,8,3,0,0,2,0,254,0,1};
        unsigned len = CASE("multi") ? 29U : 19U;
        assert(pending == 4U || pending == len);
        memcpy(incoming, data, pending);
        incoming[0] = len;
        if (CASE("oversize")) incoming[1] = 2;
        if (pending > 4) {
            if (CASE("mismatch")) incoming[2] = 2;
            no_packet = 1;
        }
        hi2c1.busy = 0;
        hi2c1.error = CASE("bus_error");
    }
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    scenario = argv[1];
    ms = CASE("wrap") ? UINT32_MAX - 1U : 100U;
    estop = CASE("estop");
    #include "start.inc"
    assert(rx != NULL);
    running = 1;
#if TMR_K1_RUNTIME_ENABLED
    if (CASE("replay")) {
        replay_capture();
        return 0;
    }
#endif
    no_packet = CASE("silent");
    for (step = 0; step < 1250; ++step, ++ms) {
        progress();
        if (step == 1) feed("PING,seq=11\n");
        if (step == 5) feed("DISARM,seq=12\n");
        if (step == 10) feed("ARM,seq=13\n");
        if (step == 15) feed("CMD,seq=14,vx_mmps=100,w_mradps=0,timeout_ms=300\n");
        if (step == 20) feed("ESTOP_RESET,seq=15\n");
        if (step == 25) feed("CMD,seq=16,vx_mmps=100,w_mradps=0,timeout_ms=300,distance_mm=50\n");
        if (step == 30) { --htim3.counter; htim5.counter += 2; }
        if (step == 250 && CASE("delayed")) ms += 20;
        if (step == 1100) feed("PING,seq=17\n");
#if TMR_K1_RUNTIME_ENABLED
        adc_progress();
        /* Try motion again with stable voltages or a latched acquisition fault. */
        if (step == 620) {
            if (CASE("both_high")) assert(s_k1_voltage.state == K1_BOTH_HIGH);
            feed("ARM,seq=18\n");
        }
        if (step == 640) feed("CMD,seq=19,vx_mmps=100,w_mradps=0,timeout_ms=300\n");
        if (CASE("both_high") && step == 700) estop = 1;
        if (CASE("both_high") && step == 720) feed("ARM,seq=20\n");
#endif
        #include "step.inc"
        assert(s_state == (estop ? ROBOT_FAULT : ROBOT_DISARMED));
        assert(!s_has_accepted_cmd && !s_encoder_arm_valid && !s_tx_fault);
        assert(motor_timer == NULL);
    }
    assert(strstr(uart, "PONG,seq=11,") && strstr(uart, "ACK,seq=12,type=DISARM,"));
    assert(strstr(uart, "ERR,seq=13,type=ARM,") && strstr(uart, "ERR,seq=14,type=CMD,"));
    assert(strstr(uart, "ERR,seq=15,type=ESTOP_RESET,code=SENSOR_LINK_ONLY,"));
    assert(strstr(uart, "ERR,seq=16,type=CMD,") && strstr(uart, "PONG,seq=17,"));
    assert(strstr(uart, CASE("estop") ? "type=ARM,code=ESTOP_LATCHED" : "type=ARM,code=SENSOR_LINK_ONLY"));
    assert(strstr(uart, "left_count=1,right_count=2,") && strstr(uart, "encoder_valid=1,"));
    assert(strstr(uart, "left_pwm=0,right_pwm=0,"));
    assert(strstr(usb, "ENC,seq=12,t_ms=") && strstr(usb, "tim3=32767,tim5=2147483650\r\n"));
    assert(strstr(usb, "usb_err=0\r\n"));
    assert(link_poll_max_ms == (CASE("delayed") ? 21 : CASE("late_first") ? 201 : 1));
    assert(link_enc_max_ms == (CASE("delayed") ? 25 : CASE("late_first") ? 205 : 5));
    const char *failure = CASE("timeout") ? "read_timeout" : CASE("oversize") ? "packet_size" :
        CASE("silent") ? "no_report_1s" : CASE("bus_error") ? "i2c_error" :
        CASE("mismatch") ? "header_mismatch" : CASE("boot_fail") ? "first_read_fail" : NULL;
    if (failure) {
        assert(link_error && strcmp(link_error, failure) == 0);
        assert(!irqs && !link_gyro_count && !strstr(usb, "IMU_GYRO,rx_ms="));
        assert(strstr(usb, failure) && reads <= 2);
    } else {
        assert(!link_error && irqs == 3 && strstr(usb, "imu=OK"));
        assert(strstr(usb, "seq=7,x_mrad_s=1000,y_mrad_s=-1000,z_mrad_s=500\r\n"));
        assert(link_gyro_count == (CASE("multi") ? 26 : 13));
        if (CASE("multi")) assert(strstr(usb, "seq=8,x_mrad_s="));
    }
#if TMR_K1_RUNTIME_ENABLED
    check_adc();
#endif
    printf("PASS sensor link PC mock %s\n", scenario);
    return 0;
}
