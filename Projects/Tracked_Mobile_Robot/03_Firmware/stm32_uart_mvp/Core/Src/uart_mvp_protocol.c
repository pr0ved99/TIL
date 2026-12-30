#include "uart_mvp_protocol.h"

#include "drive_command_mapper.h"
#include "distance_move.h"
#include "motor_output.h"
#include "ring_buffer.h"
#include "uart_frame_parser.h"

#include <inttypes.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>

#define CMD_TIMEOUT_DEFAULT_MS 300u
#define CMD_TIMEOUT_MIN_MS      50u
#define CMD_TIMEOUT_MAX_MS     500u

#define VX_MIN_MMPS  -100
#define VX_MAX_MMPS   100
#define W_MIN_MRADPS -500
#define W_MAX_MRADPS  500

/*
 * Supervised drivetrain test:
 * normal commands: up to 15%, pure rotation: up to 20%.
 */
#define CMD_OUTPUT_DUTY_CAP_PERMILLE       150U
#define CMD_TURN_OUTPUT_DUTY_CAP_PERMILLE  200U
#define UART_FRAME_MAX_LEN              127u
#define UART_LINE_BUFFER_SIZE           (UART_FRAME_MAX_LEN + 2u)
#define UART_TX_BUFFER_SIZE             512u
#define TEL_PERIOD_MS                   100u
#define COMMAND_AGE_INVALID_MS          0xFFFFFFFFu

#define UART_MVP_OUTPUT_TEST_ENABLED                        0U
#define UART_MVP_OUTPUT_TEST_DUTY_PERMILLE                  100U
#define UART_MVP_STALE_DISARM_ACK_ONCE_TEST_ENABLED         0U
#define UART_MVP_WRONG_DISARM_ACK_TYPE_ONCE_TEST_ENABLED    0U
#define UART_MVP_DUPLICATE_DISARM_ACK_SEQ_ONCE_TEST_ENABLED 0U
#define UART_MVP_TRAILING_COMMA_DISARM_ACK_ONCE_TEST_ENABLED 0U
#define UART_MVP_OVERFLOW_DISARM_ACK_SEQ_ONCE_TEST_ENABLED  0U
#define UART_MVP_PARTIAL_FRAME_NAME_DISARM_ACK_ONCE_TEST_ENABLED 0U
#define UART_MVP_EMBEDDED_CR_DISARM_ACK_ONCE_TEST_ENABLED   0U
#define UART_MVP_CONTROL_BYTE_DISARM_ACK_ONCE_TEST_ENABLED  0U
#define UART_MVP_OVERLONG_DISARM_ACK_ONCE_TEST_ENABLED  0U
#define UART_MVP_STALE_PONG_ONCE_TEST_ENABLED           0U
#define UART_MVP_SUPPRESS_PONG_TEST_ENABLED             0U

/* Bench only: stop immediately; delay one eligible DISARM ACK. */
#define UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED 0U
#define UART_MVP_DELAY_DISARM_ACK_MS             500U

#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED > 1U
#error "Delayed DISARM ACK test mode must be 0 or 1"
#endif
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED && ( \
    UART_MVP_OUTPUT_TEST_ENABLED || \
    UART_MVP_STALE_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_WRONG_DISARM_ACK_TYPE_ONCE_TEST_ENABLED || \
    UART_MVP_DUPLICATE_DISARM_ACK_SEQ_ONCE_TEST_ENABLED || \
    UART_MVP_TRAILING_COMMA_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_OVERFLOW_DISARM_ACK_SEQ_ONCE_TEST_ENABLED || \
    UART_MVP_PARTIAL_FRAME_NAME_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_EMBEDDED_CR_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_CONTROL_BYTE_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_OVERLONG_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_STALE_PONG_ONCE_TEST_ENABLED || UART_MVP_SUPPRESS_PONG_TEST_ENABLED)
#error "Do not combine delayed ACK with another bench fault/output mode"
#endif

/* Bench only: omit the tenth eligible zero CMD ACK once per STM boot. */
#define UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED 0U

#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED > 1U
#error "CMD ACK drop test mode must be 0 or 1"
#endif
#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED && ( \
    UART_MVP_OUTPUT_TEST_ENABLED || \
    UART_MVP_STALE_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_WRONG_DISARM_ACK_TYPE_ONCE_TEST_ENABLED || \
    UART_MVP_DUPLICATE_DISARM_ACK_SEQ_ONCE_TEST_ENABLED || \
    UART_MVP_TRAILING_COMMA_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_OVERFLOW_DISARM_ACK_SEQ_ONCE_TEST_ENABLED || \
    UART_MVP_PARTIAL_FRAME_NAME_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_EMBEDDED_CR_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_CONTROL_BYTE_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_OVERLONG_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_STALE_PONG_ONCE_TEST_ENABLED || \
    UART_MVP_SUPPRESS_PONG_TEST_ENABLED || \
    UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED)
#error "Do not combine CMD ACK drop with another bench fault/output mode"
#endif

#include "../../../shared/air48.h"
#if TMR_DRIVE_LINK_ENABLED
#include "air48_port.h"
#if !TMR_K1_RUNTIME_ENABLED || !TMR_SENSOR_LINK_BENCH_ENABLED || TMR_DUTY_BENCH_ENABLED || \
    !TMR_GYRO_STREAM_ENABLED || !TMR_LINK_DIAGNOSTICS_ENABLED || \
    UART_MVP_OUTPUT_TEST_ENABLED || \
    UART_MVP_STALE_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_WRONG_DISARM_ACK_TYPE_ONCE_TEST_ENABLED || \
    UART_MVP_DUPLICATE_DISARM_ACK_SEQ_ONCE_TEST_ENABLED || \
    UART_MVP_TRAILING_COMMA_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_OVERFLOW_DISARM_ACK_SEQ_ONCE_TEST_ENABLED || \
    UART_MVP_PARTIAL_FRAME_NAME_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_EMBEDDED_CR_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_CONTROL_BYTE_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_OVERLONG_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_STALE_PONG_ONCE_TEST_ENABLED || \
    UART_MVP_SUPPRESS_PONG_TEST_ENABLED || \
    UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED || \
    UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
#error "AS1 cannot share legacy motor, injection or non-sensor modes"
#endif
#endif

typedef enum{
    ROBOT_DISARMED = 0,
    ROBOT_ARMED,
    ROBOT_FAULT
} robot_state_t;

typedef enum {
    ROBOT_REASON_BOOT = 0,
    ROBOT_REASON_NONE,
    ROBOT_REASON_DISARM,
    ROBOT_REASON_CMD_TIMEOUT,
    ROBOT_REASON_ESTOP_ACTIVE,
    ROBOT_REASON_ESTOP_LATCHED,
    ROBOT_REASON_ESTOP_RESET,
    ROBOT_REASON_OUTPUT_ERROR,
    ROBOT_REASON_DISTANCE_RUNNING,
    ROBOT_REASON_DISTANCE_REACHED,
    ROBOT_REASON_DISTANCE_ABORTED
} robot_reason_t;

static UART_HandleTypeDef *s_uart;
static uint8_t s_rx_byte;
static ring_buffer_t s_rx_rb;

static char s_line[UART_LINE_BUFFER_SIZE];
static uint16_t s_line_len;
static uint8_t s_line_overflow;
static volatile uint8_t s_rx_desync_pending;
typedef enum {
    UART_RX_COLLECT = 0,
    UART_RX_DISCARD_ERROR,
    UART_RX_DISCARD_CANCEL
} uart_rx_line_mode_t;

static uart_rx_line_mode_t s_rx_line_mode;

static robot_reason_t s_reason = ROBOT_REASON_BOOT;
static uint8_t s_has_accepted_cmd;
static uint32_t s_last_accepted_cmd_ms;
static robot_state_t s_state = ROBOT_DISARMED;
static uint8_t s_estop_latched;
static uint32_t s_last_seq;
static uint8_t s_stale_disarm_ack_sent;
static uint8_t s_duplicate_disarm_ack_seq_sent;
static uint8_t s_trailing_comma_disarm_ack_sent;
static uint8_t s_overflow_disarm_ack_seq_sent;
static uint8_t s_partial_frame_name_disarm_ack_sent;
static uint8_t s_wrong_disarm_ack_type_sent;
static uint8_t s_embedded_cr_disarm_ack_sent;
static uint8_t s_control_byte_disarm_ack_sent;
static uint8_t s_overlong_disarm_ack_sent;
static uint8_t s_stale_pong_sent;
static int32_t s_vx_mmps;
static int32_t s_w_mradps;
static uint32_t s_cmd_timeout_ms;
static uint32_t s_last_cmd_ms;
static uint32_t s_last_tel_ms;
static volatile uint32_t s_error_count;
enum { LINK_TX, LINK_REJECT, LINK_RING, LINK_IRQ, LINK_LINE, LINK_ARM_ERR, LINK_CAUSES };
static volatile uint32_t link_counts[LINK_CAUSES];

static void link_count(unsigned cause)
{
    uint32_t mask = __get_PRIMASK();
    __disable_irq();
    ++s_error_count;
    ++link_counts[cause];
    __set_PRIMASK(mask);
}

#if TMR_K1_RUNTIME_ENABLED
static volatile uint32_t link_fe, link_ne, link_ore, link_pe, link_waits;
static volatile bool link_synced, link_waiting, link_high;
static uint32_t link_high_ms;

int uart_mvp_format_diag(char *out, unsigned size, uint32_t now)
{
    uint32_t mask = __get_PRIMASK();
    __disable_irq();
    unsigned long total = s_error_count, n[LINK_CAUSES];
    for (unsigned i = 0; i < LINK_CAUSES; ++i) n[i] = link_counts[i];
    unsigned long fe = link_fe, ne = link_ne, ore = link_ore, pe = link_pe, waits = link_waits;
    __set_PRIMASK(mask);
    return snprintf(out, size,
        "LINK_ERR,ms=%lu,err=%lu,tx=%lu,reject=%lu,ring=%lu,irq=%lu,line=%lu,"
        "armerr=%lu,fe=%lu,ne=%lu,ore=%lu,pe=%lu,waits=%lu\r\n",
        (unsigned long)now, total, n[LINK_TX], n[LINK_REJECT], n[LINK_RING],
        n[LINK_IRQ], n[LINK_LINE], n[LINK_ARM_ERR], fe, ne, ore, pe, waits);
}
#endif
static int32_t s_left_cps;
static int32_t s_right_cps;

typedef struct {
    int64_t left_count;
    int64_t right_count;
    uint32_t sample_ms;
    uint32_t arm_seq;
    bool valid;
    bool arm_valid;
} encoder_sample_t;

static encoder_sample_t s_encoder_sample;
static uint32_t s_encoder_arm_seq;
static bool s_encoder_arm_valid;
static distance_move_t s_distance_move;
static uint32_t s_distance_mm;
static uint32_t s_distance_still_since_ms;

#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
static uint8_t s_cmd_ack_drop_used;
static uint8_t s_cmd_ack_drop_zero_count;
#endif

#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
typedef struct {
    uint8_t used;
    uint8_t pending;
    uint8_t zero_cmd_seen;
    uint32_t seq;
    uint32_t processed_ms;
} delayed_disarm_ack_t;

static delayed_disarm_ack_t s_delayed_disarm_ack;
#endif

static const char *state_name(robot_state_t state){
    switch (state){
        case ROBOT_ARMED:
            return "ARMED";

        case ROBOT_FAULT:
            return "FAULT";
        case ROBOT_DISARMED:
        default:
            return "DISARMED";
    }
}

static const char *distance_abort_name(void){
    switch (s_distance_move.reason){
        case DISTANCE_MOVE_REASON_CANCELLED: return "DISTANCE_CANCELLED";
        case DISTANCE_MOVE_REASON_NOT_PERMITTED: return "DISTANCE_NOT_PERMITTED";
        case DISTANCE_MOVE_REASON_BAD_SAMPLE: return "DISTANCE_BAD_SAMPLE";
        case DISTANCE_MOVE_REASON_STALE_SAMPLE: return "DISTANCE_STALE_SAMPLE";
        case DISTANCE_MOVE_REASON_POLL_GAP: return "DISTANCE_POLL_GAP";
        case DISTANCE_MOVE_REASON_COUNT_REVERSED: return "DISTANCE_REVERSED";
        case DISTANCE_MOVE_REASON_COUNT_RANGE: return "DISTANCE_COUNT_RANGE";
        case DISTANCE_MOVE_REASON_RUN_TIMEOUT: return "DISTANCE_RUN_TIMEOUT";
        case DISTANCE_MOVE_REASON_NO_PROGRESS: return "DISTANCE_NO_PROGRESS";
        case DISTANCE_MOVE_REASON_BAD_TARGET: return "DISTANCE_BAD_TARGET";
        case DISTANCE_MOVE_REASON_NONE:
        default: return "DISTANCE_ABORTED";
    }
}

static const char *reason_name(robot_reason_t reason){
    switch (reason){
        case ROBOT_REASON_BOOT:
            return "BOOT";
        case ROBOT_REASON_NONE:
            return "NONE";
        case ROBOT_REASON_DISARM:
            return "DISARM";
        case ROBOT_REASON_CMD_TIMEOUT:
            return "CMD_TIMEOUT";
        case ROBOT_REASON_ESTOP_ACTIVE:
            return "ESTOP_ACTIVE";
        case ROBOT_REASON_ESTOP_LATCHED:
            return "ESTOP_LATCHED";
        case ROBOT_REASON_ESTOP_RESET:
            return "ESTOP_RESET";
        case ROBOT_REASON_OUTPUT_ERROR:
            return "OUTPUT_ERROR";
        case ROBOT_REASON_DISTANCE_RUNNING:
            return "DISTANCE_RUNNING";
        case ROBOT_REASON_DISTANCE_REACHED:
            return "DISTANCE_REACHED";
        case ROBOT_REASON_DISTANCE_ABORTED:
            return distance_abort_name();

        default:
            return "UNKNOWN";
    }
}

static uint32_t command_age_ms(uint32_t now_ms){
    if(s_has_accepted_cmd == 0U){
        return COMMAND_AGE_INVALID_MS;
    }

    return now_ms - s_last_accepted_cmd_ms;
}

/* One in-flight frame, four FIFO responses, one coalesced pending TEL. */
#define UART_TX_RESPONSE_SLOTS 4U
#define UART_TX_DEADLINE_MS 100U
#define UART_TX_SAMPLE_MAX_MS 50U
#define UART_RX_POLL_BYTE_BUDGET 64U
static uint8_t s_tx_frame[UART_TX_BUFFER_SIZE];
static uint8_t s_tx_responses[UART_TX_RESPONSE_SLOTS][UART_TX_BUFFER_SIZE];
static uint16_t s_tx_response_len[UART_TX_RESPONSE_SLOTS];
static uint8_t s_tx_head;
static uint8_t s_tx_count;
static uint8_t s_tx_tel[UART_TX_BUFFER_SIZE];
static uint16_t s_tx_tel_len;
static uint32_t s_tx_tel_ms;
static uint32_t s_tx_started_ms;
static volatile uint8_t s_tx_active;
static uint8_t s_tx_fault;
static volatile uint8_t s_tx_completed;

#if TMR_GYRO_STREAM_ENABLED
static uint8_t s_tx_gyro[112];
static uint16_t s_tx_gyro_len;
static uint32_t s_tx_gyro_ms;

void uart_mvp_queue_gyro(const char *line, uint16_t length, uint32_t rx_ms) {
    if (s_tx_fault || !line || length < 11U || length >= sizeof s_tx_gyro ||
        memcmp(line, "IMU_GYRO,", 9u) != 0 ||
        line[length - 2U] != '\r' || line[length - 1U] != '\n' ||
        memchr(line, '\n', length - 1U) != NULL) {
        return;
    }
    memcpy(s_tx_gyro, line, length);
    s_tx_gyro_ms = rx_ms;
    s_tx_gyro_len = length;
}
#endif

#if TMR_K1_RUNTIME_ENABLED
#include "../../../shared/sensor_pair.h"

static struct {
    sensor41_t msg;
    uint32_t confirmed_ms;
    bool pending, sent;
} pair41;

#if TMR_SENSOR_LINK_BENCH_ENABLED
#include "../../../shared/link44.h"
static struct {
    link44_id_t id;
    uint32_t bound_esp, last_session, last_seq, last_offer, low_ms, stamp, errors, drops;
    int64_t left, right;
    unsigned index;
    char reply[LINK44_SIZE];
    uint16_t pending;
    bool active, low;
} dry44;
static void link44_poll(uint32_t now);
#if TMR_TRACK183_ENABLED
static bool dv_feedback_ready(void);
static uint16_t dv_prepare_feedback(char *out, size_t size);
static void dv_finish_feedback(bool started, uint32_t tx_ms);
#endif
#if TMR_DRIVE_LINK_ENABLED
static bool air48_high;
static uint32_t air48_seq, air48_ms;
#endif
#endif

void uart_mvp_note_boot(uint32_t tag)
{
    if (!pair41.msg.stm) pair41.msg.stm = tag ? tag : 1U;
}

static void pair41_clear(void)
{
    pair41.msg.esp = pair41.msg.round = 0U;
    pair41.pending = false;
}

static uint16_t pair41_offer(char *out, size_t size, uint32_t now)
{
    sensor41_t *m = &pair41.msg;
#if TMR_SENSOR_LINK_BENCH_ENABLED
    if (dry44.active) return 0U;
#endif
    if (!link_synced || !m->stm || s_line_len || s_rx_desync_pending ||
        s_rx_line_mode != UART_RX_COLLECT || ring_buffer_available(&s_rx_rb) ||
        (pair41.sent && now - m->ms < SENSOR41_PERIOD)) return 0U;
    if (m->esp && now - pair41.confirmed_ms >= SENSOR41_EXPIRY) pair41_clear();
    m->ms = now;
    int length = sensor41_write(out, size, 'S', *m);
#if TMR_TRACK183_ENABLED
    if (length > 0 && size >= SENSOR41_LEN + 6U) {
        memcpy(out + SENSOR41_LEN, ",DV1\n", 6);
        length += 4;
    }
#endif
    pair41.sent = pair41.pending = length > 0;
    return (uint16_t)length;
}

static void pair41_receive(const char *line, size_t len, uint32_t now)
{
    sensor41_t echo;
    sensor41_t *m = &pair41.msg;
    if (!pair41.pending || now - m->ms >= SENSOR41_WAIT ||
        !sensor41_read(line, len, 'E', &echo) ||
        echo.stm != m->stm || echo.ms != m->ms ||
        (m->esp && (echo.esp != m->esp || echo.round <= m->round))) {
        pair41_clear();
        return;
    }
    pair41.pending = false;
    pair41.confirmed_ms = now;
    *m = echo;
}

/* Main-loop producer and consumer. Only s_tx_frame is owned by the UART ISR. */
static char s_tx_k1[128];
static uint16_t s_tx_k1_len;
static uint32_t s_tx_k1_ms;

#if TMR_TRACK183_ENABLED
#include "track183_tx.inc"
#endif

int uart_mvp_format_k1(char *out, unsigned size, const k1_voltage_report_t *sample)
{
    if (!out || !size || !sample || !sample->reason) return -1;
    const char *name = k1_voltage_state_name(sample->state);
    if (!name) return -1;
    const bool valid = sample->state != K1_INVALID && sample->state != K1_STALE &&
                       sample->state != K1_OUT_OF_RANGE &&
                       sample->j7_uv != UINT32_MAX && sample->j8_uv != UINT32_MAX;
    return snprintf(out, size,
        "K1,seq=%lu,ms=%lu,valid=%u,j7_uv=%lu,j8_uv=%lu,state=%s,reason=%s\r\n",
        (unsigned long)sample->seq, (unsigned long)sample->board_ms, valid ? 1U : 0U,
        (unsigned long)(valid ? sample->j7_uv : UINT32_MAX),
        (unsigned long)(valid ? sample->j8_uv : UINT32_MAX),
        name, sample->reason[0] ? sample->reason : "-");
}

void uart_mvp_queue_k1(const k1_voltage_report_t *sample)
{
#if TMR_SENSOR_LINK_BENCH_ENABLED
#if TMR_DRIVE_LINK_ENABLED
    const bool high = sample && sample->state == K1_BOTH_HIGH &&
        air48_voltage(sample->j7_uv, sample->j8_uv);
    if (dry44.active) {
        const bool gap = sample && (sample->seq - air48_seq != 1U ||
                                    sample->board_ms - air48_ms != 100U);
        if (sample && (sample->state == K1_INVALID || sample->state == K1_STALE))
            air48_trip(gap ? "adc_gap" : "adc_invalid");
        else if (!high) air48_trip("voltage");
        else if (gap) air48_trip("adc_gap");
    }
    air48_high = high;
    if (sample) {
        air48_seq = sample->seq;
        air48_ms = sample->board_ms;
    }
#endif
    dry44.low = sample && sample->state == K1_BOTH_LOW &&
        sample->j7_uv <= 60000U && sample->j8_uv <= 60000U;
    if (dry44.low) dry44.low_ms = sample->board_ms;
#endif
    s_tx_k1_len = 0U;
    if (s_tx_fault) return;
    int n = uart_mvp_format_k1(s_tx_k1, sizeof s_tx_k1, sample);
    if (n > 0 && (size_t)n < sizeof s_tx_k1) {
        s_tx_k1_len = (uint16_t)n;
        s_tx_k1_ms = sample->board_ms;
    }
}
#endif

static void uart_tx_force_safe(void){
    if (s_tx_fault == 0U){
        link_count(LINK_TX);
    }
    s_tx_fault = 1U;
    distance_move_cancel(&s_distance_move);
    motor_output_stop_all();
    s_vx_mmps = 0;
    s_w_mradps = 0;
    if (s_estop_latched == 0U){
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_OUTPUT_ERROR;
    }
}

void uart_mvp_on_tx_complete(UART_HandleTypeDef *huart){
    if (huart == s_uart && s_tx_active != 0U){
        /* ISR only publishes completion; queue and motor state belong to main. */
        s_tx_completed = 1U;
    }
}

static void uart_tx_enqueue(const uint8_t *data, uint16_t length, bool telemetry){
    uint8_t slot;
    if (s_tx_fault != 0U){
        uart_tx_force_safe();
        return;
    }
    if (data == NULL || length == 0U || length >= UART_TX_BUFFER_SIZE){
        uart_tx_force_safe();
        return;
    }
    if (telemetry){
        memcpy(s_tx_tel, data, length);
        s_tx_tel_len = length;
        s_tx_tel_ms = HAL_GetTick();
        return;
    }
    if (s_tx_count >= UART_TX_RESPONSE_SLOTS){
        /* A missing control response must not leave motion enabled. */
        uart_tx_force_safe();
        return;
    }
    slot = (uint8_t)((s_tx_head + s_tx_count) % UART_TX_RESPONSE_SLOTS);
    memcpy(s_tx_responses[slot], data, length);
    s_tx_response_len[slot] = length;
    s_tx_count++;
}

#if TMR_GYRO_STREAM_ENABLED
static bool uart_tx_select_gyro(uint32_t now_ms)
{
    if (!s_tx_gyro_len) return false;
#if TMR_TRACK183_ENABLED
    if (!dry44.active || !s_tx_k1_len) return true;

    const uint32_t k1_age = now_ms - s_tx_k1_ms;
    const uint32_t gyro_age = now_ms - s_tx_gyro_ms;
    if (k1_age > UART_TX_SAMPLE_MAX_MS) return true;
    if (gyro_age > UART_TX_SAMPLE_MAX_MS || k1_age >= gyro_age) return false;

    /* An older gyro may lead only if K1 can still start on time.
     * USART1 8N1: ten bits per byte. Round wire time up to whole ticks. */
    const uint32_t baud = 115200U;
    const uint32_t gyro_ms = (s_tx_gyro_len * 10U * 1000U + baud - 1U) / baud;
    return k1_age + gyro_ms <= UART_TX_SAMPLE_MAX_MS;
#else
    (void)now_ms;
    return true;
#endif
}
#endif

static void uart_tx_poll(void){
    uint16_t length;
    uint32_t now_ms = HAL_GetTick();
#if TMR_TRACK183_ENABLED
    bool dv_selected = false;
#endif
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
    link44_poll(now_ms);
#if TMR_DRIVE_LINK_ENABLED
    /* The guard can publish a newly completed K1 block. */
    now_ms = HAL_GetTick();
#endif
#endif
    if (s_tx_fault != 0U){
        uart_tx_force_safe();
        return;
    }
    if (s_tx_active != 0U){
        if (s_tx_completed == 0U){
            if ((uint32_t)(now_ms - s_tx_started_ms) >= UART_TX_DEADLINE_MS){
                uart_tx_force_safe();
            }
            return;
        }
        s_tx_active = 0U;
        s_tx_completed = 0U;
    }
    if (s_tx_count != 0U){
        length = s_tx_response_len[s_tx_head];
        memcpy(s_tx_frame, s_tx_responses[s_tx_head], length);
        s_tx_head = (uint8_t)((s_tx_head + 1U) % UART_TX_RESPONSE_SLOTS);
        s_tx_count--;
    }
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
#if TMR_TRACK183_ENABLED
    /* Only serialize a DV1 report when USART1 can actually start it. */
    else if (dv_feedback_ready()) {
        length = dv_prepare_feedback((char *)s_tx_frame, sizeof s_tx_frame);
        if (!length) return;
        dv_selected = true;
    }
#endif
    else if (dry44.pending && !s_line_len && !ring_buffer_available(&s_rx_rb)) {
        length = dry44.pending;
        dry44.pending = 0;
        memcpy(s_tx_frame, dry44.reply, length);
    }
#endif
    else if (s_tx_tel_len != 0U){
        length = s_tx_tel_len;
        s_tx_tel_len = 0U;
        /* Do not transmit a TEL that aged behind a response burst. */
        if ((uint32_t)(now_ms - s_tx_tel_ms) > UART_TX_SAMPLE_MAX_MS){
            return;
        }
        memcpy(s_tx_frame, s_tx_tel, length);
    }
#if TMR_GYRO_STREAM_ENABLED
    else if (uart_tx_select_gyro(now_ms)) {
        length = s_tx_gyro_len;
        s_tx_gyro_len = 0U;
        if ((uint32_t)(now_ms - s_tx_gyro_ms) > UART_TX_SAMPLE_MAX_MS) {
            return;
        }
        memcpy(s_tx_frame, s_tx_gyro, length);
    }
#endif
#if TMR_K1_RUNTIME_ENABLED
    else if (s_tx_k1_len != 0U) {
        length = s_tx_k1_len;
        s_tx_k1_len = 0U;
        if (now_ms - s_tx_k1_ms > UART_TX_SAMPLE_MAX_MS) return;
        memcpy(s_tx_frame, s_tx_k1, length);
    }
    else {
        length = pair41_offer((char *)s_tx_frame, sizeof s_tx_frame, now_ms);
#if TMR_TRACK183_ENABLED
        /* Monitoring never reserves a response slot or delays a queued control frame. */
        if (!length && link_synced && !s_rx_desync_pending &&
            s_rx_line_mode == UART_RX_COLLECT && !s_line_len && !ring_buffer_available(&s_rx_rb))
            length = track183_take_monitor();
#endif
        if (!length) return;
    }
#else
    else{
        return;
    }
#endif
    s_tx_started_ms = now_ms;
    s_tx_completed = 0U;
    s_tx_active = 1U;
#if TMR_TRACK183_ENABLED
    /* Sample before HAL so the bound includes startup and serialization.
     * Leave the existing UART watchdog timestamp unchanged. */
    if (dv_selected) now_ms = HAL_GetTick();
#endif
    bool started = HAL_UART_Transmit_IT(s_uart, s_tx_frame, length) == HAL_OK;
    if (!started) uart_tx_force_safe();
#if TMR_TRACK183_ENABLED
    if (dv_selected) dv_finish_feedback(started, now_ms);
#endif
}

static void uart_sendf(const char *fmt, ...){
    char tx[UART_TX_BUFFER_SIZE];
    va_list args;
    int len;
    if (s_uart == NULL){
        return;
    }
    va_start(args, fmt);
    len = vsnprintf(tx, sizeof(tx), fmt, args);
    va_end(args);
    if (len <= 0 || (size_t)len >= sizeof(tx)){
        uart_tx_force_safe();
        return;
    }
    uart_tx_enqueue((const uint8_t *)tx, (uint16_t)len,
        strncmp(tx, "TEL,", 4U) == 0);
}


static void send_ack(uint32_t seq, const char *type){
    uart_sendf("ACK,seq=%lu,type=%s,t_ms=%lu\n",
                (unsigned long)seq,
                type,
                (unsigned long)HAL_GetTick());
}

static void send_err(uint32_t seq, const char *type, const char *code){
    link_count(LINK_REJECT);

    uart_sendf("ERR,seq=%lu,type=%s,code=%s,t_ms=%lu\n",
                (unsigned long)seq,
                type,
                code,
                (unsigned long)HAL_GetTick());
}

/* int64 needs at most 20 decimal characters, including its sign. */
static void i64_to_decimal(int64_t value, char out[21])
{
    char reversed[20];
    unsigned int digits = 0U;
    unsigned int pos = 0U;
    const bool negative = value < 0;
    uint64_t magnitude = negative
        ? (uint64_t)(-(value + 1)) + 1U
        : (uint64_t)value;

    do {
        reversed[digits++] = (char)('0' + magnitude % 10U);
        magnitude /= 10U;
    } while (magnitude != 0U);

    if (negative) {
        out[pos++] = '-';
    }
    while (digits != 0U) {
        out[pos++] = reversed[--digits];
    }
    out[pos] = '\0';
}

static void send_tel(encoder_sample_t sample){
    uint32_t now_ms = HAL_GetTick();
    s_last_tel_ms = now_ms;
    motor_output_applied_t applied =
        motor_output_get_applied();

    char left_count[21];
    char right_count[21];
    i64_to_decimal(sample.left_count, left_count);
    i64_to_decimal(sample.right_count, right_count);

    uart_sendf("TEL,t_ms=%lu,state=%s,reason=%s,"
               "command_age_ms=%lu,last_seq=%lu,"
               "vx_mmps=%ld,w_mradps=%ld,"
               "left_pwm=%ld,right_pwm=%ld,"
               "left_cps=%ld,right_cps=%ld,"
               "encoder_valid=%u,encoder_t_ms=%lu,"
               "left_count=%s,right_count=%s,"
               "encoder_arm_valid=%u,encoder_arm_seq=%lu,"
               "batt_mv=0,drop=%lu,err=%lu\n",
                (unsigned long)now_ms,
                state_name(s_state),
                reason_name(s_reason),
                (unsigned long)command_age_ms(now_ms),
                (unsigned long)s_last_seq,
                (long)s_vx_mmps,
                (long)s_w_mradps,
                (long)applied.left_signed_permille,
                (long)applied.right_signed_permille,
                (long)s_left_cps,
                (long)s_right_cps,
                sample.valid ? 1U : 0U,
                (unsigned long)sample.sample_ms,
                left_count,
                right_count,
                sample.arm_valid ? 1U : 0U,
                (unsigned long)sample.arm_seq,
                (unsigned long)ring_buffer_dropped(&s_rx_rb),
                (unsigned long)s_error_count);
}

static const char *parse_error_code(uart_frame_parse_result_t result){
    switch(result){
        case UART_FRAME_PARSE_MISSING_SEQ:
        case UART_FRAME_PARSE_INVALID_SEQ:
            return "MISSING_SEQ";

        case UART_FRAME_PARSE_MISSING_FIELD:
        case UART_FRAME_PARSE_BAD_FIELD_ORDER:
        case UART_FRAME_PARSE_INVALID_NUMBER:
        case UART_FRAME_PARSE_EXTRA_DATA:
            return "MISSING_FIELD";

        case UART_FRAME_PARSE_VELOCITY_OUT_OF_RANGE:
            return "OUT_OF_RANGE";

        case UART_FRAME_PARSE_TIMEOUT_OUT_OF_RANGE:
            return "TIMEOUT_OUT_OF_RANGE";
        case UART_FRAME_PARSE_DISTANCE_OUT_OF_RANGE:
            return "DISTANCE_OUT_OF_RANGE";

        case UART_FRAME_PARSE_NULL_ARGUMENT:
        case UART_FRAME_PARSE_EMPTY:
        case UART_FRAME_PARSE_BAD_TYPE:
        case UART_FRAME_PARSE_OK:
        default:
            return "BAD_TYPE";
    }
}

static void begin_rx_resynchronization(void){
    uint32_t primask = __get_PRIMASK();

    __disable_irq();
    s_rx_desync_pending = 0u;
    ring_buffer_discard_all(&s_rx_rb);
    __set_PRIMASK(primask);

    s_line_len = 0u;
    s_line_overflow = 0u;
    s_rx_line_mode = UART_RX_DISCARD_ERROR;
}

static uint8_t estop_input_active(void) {
    return (HAL_GPIO_ReadPin(
        ESTOP_SENSE_GPIO_Port,
        ESTOP_SENSE_Pin
        ) == GPIO_PIN_SET) ? 1U : 0U;
}

static void estop_latch_and_force_safe(void) {
    uint8_t input_active = estop_input_active();

    distance_move_cancel(&s_distance_move);
    motor_output_stop_all();
    s_vx_mmps = 0;
    s_w_mradps = 0;
    s_estop_latched = 1U;
    s_state = ROBOT_FAULT;
    s_reason = (input_active != 0U)
        ? ROBOT_REASON_ESTOP_ACTIVE
        : ROBOT_REASON_ESTOP_LATCHED;
}

static uint8_t estop_enforce_latch(void) {
    if ((estop_input_active() != 0U) ||
        (s_estop_latched != 0U)) {
        estop_latch_and_force_safe();
        return 1U;
    }

    return 0U;
}

static void command_timeout_enforce(void) {
    if(s_state != ROBOT_ARMED){
        return;
    }

    if((HAL_GetTick() - s_last_cmd_ms) < s_cmd_timeout_ms){
        return;
    }

    distance_move_cancel(&s_distance_move);
    motor_output_stop_all();
    s_vx_mmps = 0;
    s_w_mradps = 0;
    s_state = ROBOT_DISARMED;
    s_reason = ROBOT_REASON_CMD_TIMEOUT;
}

#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
static uint8_t drop_cmd_ack_once(uint32_t seq)
{
    const motor_output_applied_t applied = motor_output_get_applied();
    if (s_cmd_ack_drop_used != 0U) {
        return 0U;
    }
    if (s_state != ROBOT_ARMED || s_estop_latched != 0U ||
        estop_input_active() != 0U || s_vx_mmps != 0 || s_w_mradps != 0 ||
        applied.left_signed_permille != 0 || applied.right_signed_permille != 0 ||
        s_left_cps != 0 || s_right_cps != 0) {
        s_cmd_ack_drop_zero_count = 0U;
        return 0U;
    }
    if (++s_cmd_ack_drop_zero_count < 10U) {
        return 0U;
    }
    s_cmd_ack_drop_used = 1U;
    uart_sendf("TEST_CMD_ACK_DROP,seq=%lu,t_ms=%lu,zero_count=%lu\n",
        (unsigned long)seq,
        (unsigned long)HAL_GetTick(),
        (unsigned long)s_cmd_ack_drop_zero_count);
    return 1U;
}
#endif

static distance_move_sample_t distance_sample_now(void){
    distance_move_sample_t sample = {
        .left_count = s_encoder_sample.left_count,
        .right_count = s_encoder_sample.right_count,
        .sample_ms = s_encoder_sample.sample_ms,
        .valid = s_encoder_sample.valid && s_encoder_sample.arm_valid &&
            s_encoder_arm_valid && s_encoder_sample.arm_seq == s_encoder_arm_seq
    };
    return sample;
}

static void distance_abort_output(void){
    distance_move_cancel(&s_distance_move);
    motor_output_stop_all();
    s_vx_mmps = 0;
    s_w_mradps = 0;
    s_state = ROBOT_DISARMED;
    s_reason = ROBOT_REASON_DISTANCE_ABORTED;
}

static void distance_motion_enforce(void){
    drive_command_request_t request;
    distance_move_sample_t sample;
    distance_move_output_t gate;
    uint32_t now_ms;
    if (s_distance_mm == 0U){
        return;
    }
    /* Preserve the E-stop/timeout/transport reason after their immediate stop. */
    if (s_state != ROBOT_ARMED || s_estop_latched != 0U || s_tx_fault != 0U){
        distance_move_cancel(&s_distance_move);
        motor_output_stop_all();
        return;
    }
    now_ms = HAL_GetTick();
    sample = distance_sample_now();
    distance_move_update(&s_distance_move, &sample, now_ms,
        (uint32_t)(now_ms - s_last_cmd_ms) < s_cmd_timeout_ms);
    if (s_distance_move.phase == DISTANCE_MOVE_ABORTED){
        if (s_distance_move.reason == DISTANCE_MOVE_REASON_CANCELLED){
            motor_output_stop_all();
            s_vx_mmps = 0;
            s_w_mradps = 0;
            s_reason = ROBOT_REASON_DISTANCE_ABORTED;
            return;
        }
        distance_abort_output();
        return;
    }
    if (s_distance_move.phase == DISTANCE_MOVE_TARGET_REACHED){
        motor_output_stop_all();
        s_vx_mmps = 0;
        s_w_mradps = 0;
        s_reason = ROBOT_REASON_DISTANCE_REACHED;
        return;
    }
    if (s_distance_move.phase != DISTANCE_MOVE_RUNNING ||
        !drive_command_map(100, 0, CMD_OUTPUT_DUTY_CAP_PERMILLE, &request)){
        distance_abort_output();
        return;
    }
    gate = distance_move_output(&s_distance_move);
    if (!gate.left_run){ request.left_signed_permille = 0; }
    if (!gate.right_run){ request.right_signed_permille = 0; }
    if (estop_enforce_latch() != 0U){
        return;
    }
    const motor_output_applied_t applied = motor_output_get_applied();
    if ((applied.left_signed_permille != request.left_signed_permille ||
         applied.right_signed_permille != request.right_signed_permille) &&
        motor_output_set_signed(request.left_signed_permille,
                                request.right_signed_permille) != HAL_OK){
        distance_abort_output();
        s_reason = ROBOT_REASON_OUTPUT_ERROR;
        return;
    }
    if (estop_enforce_latch() != 0U){
        return;
    }
    s_vx_mmps = 100;
    s_w_mradps = 0;
    s_reason = ROBOT_REASON_DISTANCE_RUNNING;
}

/* handle_cmd already checked ranges, ARM and E-stop before entering here. */
static void handle_distance_cmd(const uart_frame_t *frame){
    const uint32_t now_ms = HAL_GetTick();
    const bool zero = frame->vx_mmps == 0 && frame->w_mradps == 0;
    distance_move_sample_t sample = distance_sample_now();
    if (UART_MVP_OUTPUT_TEST_ENABLED != 0U){
        distance_abort_output();
        send_err(frame->seq, "CMD", "DISTANCE_TEST_MODE");
        return;
    }
    if (s_distance_mm != 0U && zero && frame->distance_mm == 0U){
        distance_move_cancel(&s_distance_move);
        motor_output_stop_all();
        s_vx_mmps = 0;
        s_w_mradps = 0;
        s_reason = s_distance_move.phase == DISTANCE_MOVE_TARGET_REACHED
            ? ROBOT_REASON_DISTANCE_REACHED : ROBOT_REASON_DISTANCE_ABORTED;
        /* Keep ARM for the stop ACK; nonzero commands stay locked this epoch. */
    }
    else{
        if (frame->distance_mm == 0U || frame->vx_mmps != 100 ||
            frame->w_mradps != 0 ||
            (s_distance_mm != 0U && frame->distance_mm != s_distance_mm)){
            distance_abort_output();
            send_err(frame->seq, "CMD", "DISTANCE_LOCKED");
            return;
        }
        if (s_distance_mm == 0U){
            const motor_output_applied_t applied = motor_output_get_applied();
            if (!sample.valid ||
                (uint32_t)(now_ms - sample.sample_ms) > DISTANCE_MOVE_MAX_SAMPLE_AGE_MS ||
                (uint32_t)(now_ms - s_distance_still_since_ms) < 100U ||
                s_left_cps != 0 || s_right_cps != 0 ||
                s_vx_mmps != 0 || s_w_mradps != 0 ||
                applied.left_signed_permille != 0 || applied.right_signed_permille != 0){
                distance_abort_output();
                send_err(frame->seq, "CMD", "DISTANCE_NOT_STILL");
                return;
            }
            s_distance_mm = frame->distance_mm;
            if (!distance_move_start(&s_distance_move, frame->distance_mm,
                                     &sample, now_ms, true)){
                distance_abort_output();
                send_err(frame->seq, "CMD", "DISTANCE_START_FAILED");
                return;
            }
        }
        else if (s_distance_move.phase == DISTANCE_MOVE_ABORTED){
            distance_abort_output();
            send_err(frame->seq, "CMD", "DISTANCE_REARM_REQUIRED");
            return;
        }
    }
    s_last_seq = frame->seq;
    s_cmd_timeout_ms = frame->timeout_ms;
    s_last_cmd_ms = now_ms;
    s_last_accepted_cmd_ms = now_ms;
    s_has_accepted_cmd = 1U;
    if (s_distance_move.phase != DISTANCE_MOVE_ABORTED){
        distance_motion_enforce();
    }
    if (s_state != ROBOT_ARMED){
        send_err(frame->seq, "CMD", "DISTANCE_STOPPED");
        return;
    }
    send_ack(frame->seq, "CMD");
}

static void handle_cmd(const uart_frame_t *frame){
    drive_command_request_t request;
    if(frame->vx_mmps < VX_MIN_MMPS || frame->vx_mmps > VX_MAX_MMPS ||
       frame->w_mradps < W_MIN_MRADPS || frame->w_mradps > W_MAX_MRADPS){
        send_err(frame->seq, "CMD", "OUT_OF_RANGE");
        return;
    }

    if(frame->timeout_ms < CMD_TIMEOUT_MIN_MS ||
       frame->timeout_ms > CMD_TIMEOUT_MAX_MS){
        send_err(frame->seq, "CMD", "TIMEOUT_OUT_OF_RANGE");
        return;
    }

    if(s_state != ROBOT_ARMED){
        send_err(frame->seq, "CMD", "NOT_ARMED");
        return;
    }

    if (estop_enforce_latch() != 0U) {
        send_err(frame->seq, "CMD", "ESTOP_LATCHED");
        return;
    }

    if (frame->distance_mm != 0U || s_distance_mm != 0U){
        handle_distance_cmd(frame);
        return;
    }

    const uint16_t duty_cap_permille =
        (frame->vx_mmps == 0 && frame->w_mradps != 0)
        ? CMD_TURN_OUTPUT_DUTY_CAP_PERMILLE
        : CMD_OUTPUT_DUTY_CAP_PERMILLE;

    if(!drive_command_map(
        frame->vx_mmps,
        frame->w_mradps,
        duty_cap_permille,
        &request
    )){
        motor_output_stop_all();
        s_vx_mmps = 0;
        s_w_mradps = 0;
        s_reason = ROBOT_REASON_OUTPUT_ERROR;
        send_err(frame->seq, "CMD", "MAPPER_FAILED");
        return;
    }

    if (estop_enforce_latch() != 0U) {
        send_err(frame->seq, "CMD", "ESTOP_LATCHED");
        return;
    }

    if(UART_MVP_OUTPUT_TEST_ENABLED != 0U){
        if((frame->vx_mmps == 50) && (frame->w_mradps == 0)){
            if(motor_output_set_raw(
                UART_MVP_OUTPUT_TEST_DUTY_PERMILLE,
                GPIO_PIN_RESET,
                UART_MVP_OUTPUT_TEST_DUTY_PERMILLE,
                GPIO_PIN_RESET
            ) != HAL_OK){
                motor_output_stop_all();
                s_vx_mmps = 0;
                s_w_mradps = 0;
                s_reason = ROBOT_REASON_OUTPUT_ERROR;
                send_err(frame->seq, "CMD", "MOTOR_OUTPUT_FAILED");
                return;
            }
        }
        else{
            motor_output_stop_all();
        }
    }
    else if(motor_output_set_signed(
        request.left_signed_permille,
        request.right_signed_permille
    ) != HAL_OK){
        motor_output_stop_all();
        s_vx_mmps = 0;
        s_w_mradps = 0;
        s_reason = ROBOT_REASON_OUTPUT_ERROR;
        send_err(frame->seq, "CMD", "MOTOR_OUTPUT_FAILED");
        return;
    }

    if (estop_enforce_latch() != 0U) {
        send_err(frame->seq, "CMD", "ESTOP_LATCHED");
        return;
    }
    s_last_seq = frame->seq;
    s_vx_mmps = frame->vx_mmps;
    s_w_mradps = frame->w_mradps;
    s_cmd_timeout_ms = frame->timeout_ms;
    s_last_cmd_ms = HAL_GetTick();
    s_last_accepted_cmd_ms = s_last_cmd_ms;
    s_has_accepted_cmd = 1U;
    s_reason = ROBOT_REASON_NONE;

#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    s_delayed_disarm_ack.zero_cmd_seen =
        (uint8_t)(s_vx_mmps == 0 && s_w_mradps == 0);
#endif
#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
    if (drop_cmd_ack_once(frame->seq) != 0U) {
        return;
    }
#endif
    send_ack(frame->seq, "CMD");
}

#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
static uint8_t delayed_disarm_ack_eligible(void)
{
    const motor_output_applied_t applied = motor_output_get_applied();
    return (uint8_t)(s_delayed_disarm_ack.used == 0U &&
        s_delayed_disarm_ack.zero_cmd_seen != 0U &&
        s_state == ROBOT_ARMED && s_estop_latched == 0U &&
        estop_input_active() == 0U && s_vx_mmps == 0 && s_w_mradps == 0 &&
        applied.left_signed_permille == 0 && applied.right_signed_permille == 0 &&
        s_left_cps == 0 && s_right_cps == 0);
}

static void delayed_disarm_ack_schedule(uint32_t seq)
{
    s_delayed_disarm_ack.used = 1U;
    s_delayed_disarm_ack.pending = 1U;
    s_delayed_disarm_ack.seq = seq;
    s_delayed_disarm_ack.processed_ms = HAL_GetTick();
    uart_sendf("TEST_ACK_DELAY,seq=%lu,t_ms=%lu,delay_ms=%lu\n",
        (unsigned long)seq,
        (unsigned long)s_delayed_disarm_ack.processed_ms,
        (unsigned long)UART_MVP_DELAY_DISARM_ACK_MS);
}

static void delayed_disarm_ack_poll(void)
{
    if (s_delayed_disarm_ack.pending == 0U ||
        (uint32_t)(HAL_GetTick() - s_delayed_disarm_ack.processed_ms) <
            UART_MVP_DELAY_DISARM_ACK_MS) {
        return;
    }
    s_delayed_disarm_ack.pending = 0U;
    /* Original processing time: this is an old response, not a new stop. */
    uart_sendf("ACK,seq=%lu,type=DISARM,t_ms=%lu\n",
        (unsigned long)s_delayed_disarm_ack.seq,
        (unsigned long)s_delayed_disarm_ack.processed_ms);
}
#endif

/* 공중 시험 전용. 기존 구동 요청과 첫 계산용 DUTY_SELECT는 거부한다. */
#if TMR_DUTY_BENCH_ENABLED
#include "duty_uart.h"

#if TMR_SENSOR_LINK_BENCH_ENABLED || UART_MVP_OUTPUT_TEST_ENABLED || \
    UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED || UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
#error "Use a dedicated duty preview build"
#endif

typedef enum {
    PREVIEW_IDLE, PREVIEW_WAIT_ARM, PREVIEW_WAIT_ZERO,
    PREVIEW_WAIT_START, PREVIEW_WAIT_KEEP, PREVIEW_CLOSED
} preview_phase_t;

static struct {
    preview_phase_t phase;
    uint32_t arm, seq, selected_ms, errors, drops;
    duty_trial_t trial;
    unsigned track_pair;
} preview;

/* F5 = forward 120 permille for 5 s. Reject the old 1 s tag "12". */
enum { PAIR_FORWARD_12 = 5, FORWARD_12_PM = 120 };

static const char *track_pair_code(unsigned id)
{
    static const char *const allowed[] = {"", "FF", "RR", "RF", "FR", "F5"};
    return id <= PAIR_FORWARD_12 ? allowed[id] : "";
}

static bool tracks_opposed(unsigned id)
{
    return id == 3U || id == 4U;
}

static int left_track_sign(unsigned id)
{
    return id == 1U || id == 4U || id == PAIR_FORWARD_12 ? 1 : -1;
}

static uint16_t track_pair_permille(unsigned id)
{
    if (id == PAIR_FORWARD_12) return FORWARD_12_PM;
    return id >= 1U && id <= 4U ? 90U : 0U;
}

static int16_t right_track_pwm(int16_t level)
{
    return tracks_opposed(preview.track_pair) ? (int16_t)-level : level;
}
/* 첫 적용값을 최종 결과 프레임과 대조한다. */
static volatile int16_t preview_first_permille;

#include "speed_controller.h"
#include "../../../shared/ground_pi.h"
#include "../../../shared/motor_bench.h"

static motor_bench_t air_plan;
static int16_t air_pwm[2];

typedef struct {
    bool enabled, tracking;
    uint32_t arm;
    int32_t target;
    speed_loop_t loop;
    speed_control_t ctl;
    uint32_t waiting_keep;
    bool held, keep_ready;
    speed_result_t pending_output;
    speed_control_t pending_ctl;
    encoder_sample_t window_sample;
    int64_t origin[2];
} speed_trial_t;

static speed_trial_t speed;
static speed_clock_t encoder_clocks;
static uint32_t encoder_snapshot_ms;

/* Called by the same foreground code as uart_mvp_set_encoder_sample.
 * Capture both timestamps with this counter snapshot, before polling UART. */
void uart_mvp_speed_snapshot(uint32_t sample, uint32_t tim3, uint32_t tim5)
{
    encoder_snapshot_ms = sample;
    encoder_clocks = (speed_clock_t){tim3, tim5};
}

/* Freeze the physical direction at SELECT through the terminal reply. */
static ground_profile_t trial_profile;

static inline int16_t expected_track_pwm(const duty_trial_t *t, const speed_trial_t *s, unsigned side)
{
    if (air_plan.tag[0]) return air_pwm[side];
    const int16_t level = s->tracking ? s->loop.result.pm[side] :
                          duty_trial_output(t, side);
    if (s->enabled) return (int16_t)(ground_sign(trial_profile, side) * level);
    return side == 1U ? right_track_pwm(level) : level;
}
static void preview_close(void)
{
    if (preview.phase == PREVIEW_IDLE || preview.phase == PREVIEW_CLOSED) return;
    preview.phase = PREVIEW_CLOSED;
    air_pwm[0] = air_pwm[1] = 0;
    duty_trial_cancel(&preview.trial);
    speed = (speed_trial_t){0};
    motor_output_stop_all();
    if (s_state == ROBOT_ARMED) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
}

/* 선택 대기 중과 ARM 이후의 조건을 분리한다. */
static bool preview_ready(void)
{
    const motor_output_applied_t out = motor_output_get_applied();
    return !s_tx_fault && !s_estop_latched && !estop_input_active() &&
        !s_rx_desync_pending && s_rx_line_mode == UART_RX_COLLECT &&
        !s_line_overflow && !s_distance_mm && !s_vx_mmps && !s_w_mradps &&
        out.left_signed_permille==expected_track_pwm(&preview.trial, &speed, 0) &&
        out.right_signed_permille==expected_track_pwm(&preview.trial, &speed, 1);
}

static bool preview_live(uint32_t now)
{
    if (!preview_ready() || s_error_count != preview.errors ||
        ring_buffer_dropped(&s_rx_rb) != preview.drops) return false;
    if (preview.phase == PREVIEW_WAIT_ARM)
        return s_state == ROBOT_DISARMED &&
            now - preview.selected_ms < CMD_TIMEOUT_DEFAULT_MS;
    return s_state == ROBOT_ARMED && s_encoder_arm_valid &&
        s_encoder_arm_seq == preview.arm && s_cmd_timeout_ms == CMD_TIMEOUT_DEFAULT_MS &&
        now - s_last_cmd_ms < CMD_TIMEOUT_DEFAULT_MS;
}

static duty_input_t preview_input(uint32_t now)
{
    const motor_output_applied_t out = motor_output_get_applied();
    duty_input_t sample = {
        .count = {s_encoder_sample.left_count, s_encoder_sample.right_count},
        .cps = {s_left_cps, s_right_cps},
        .applied = {out.left_signed_permille, out.right_signed_permille},
        .sample_ms = s_encoder_sample.sample_ms, .arm_seq = s_encoder_sample.arm_seq,
        .last_cmd_ms = s_last_cmd_ms,
        .valid = s_encoder_sample.valid && s_encoder_sample.arm_valid &&
                 s_encoder_sample.arm_seq == preview.arm,
        .permitted = preview_live(now)
    };
    /* Only normalize the controller's private sample. Wrong-way motion
     * remains negative. TEL, DRIVE and the stored encoder sample stay physical. */
    if (speed.enabled && trial_profile.turn) {
        const unsigned i = ground_sign(trial_profile, 0) < 0 ? 0U : 1U;
        const int max_pm = trial_profile.start_pm > GROUND_PI_MAX_PM ?
            (int)trial_profile.start_pm : GROUND_PI_MAX_PM;
        if (!ground_valid(trial_profile) || sample.count[i] == INT64_MIN ||
            sample.cps[i] == INT32_MIN || sample.applied[i] < -max_pm || sample.applied[i] > max_pm) {
            sample.valid = false;
        } else {
            sample.count[i] = -sample.count[i];
            sample.cps[i] = -sample.cps[i];
            sample.applied[i] = (int16_t)-sample.applied[i];
        }
    } else if (tracks_opposed(preview.track_pair)) {
        if (sample.count[1] == INT64_MIN || sample.cps[1] == INT32_MIN ||
            sample.applied[1] < -90 || sample.applied[1] > 90) {
            sample.valid = false;
        } else {
            sample.count[1] = -sample.count[1];
            sample.cps[1] = -sample.cps[1];
            sample.applied[1] = right_track_pwm(sample.applied[1]);
        }
    }
    return sample;
}

/* Keep the report count available after preview_close clears the loop. */
static unsigned speed_report_count;

static void send_trial_reply(const char *fmt, ...)
{
    char text[160];
    va_list args;
    va_start(args, fmt);
    int n = vsnprintf(text, sizeof text, fmt, args);
    va_end(args);
    if (n <= 0 || (size_t)n >= sizeof text) {
        uart_tx_force_safe();
        return;
    }
    if (air_plan.tag[0]) uart_sendf("%s,%s",air_plan.tag,text);
    else if (preview.track_pair) uart_sendf("B1%s,%s", track_pair_code(preview.track_pair), text);
    else if (trial_profile.cps) uart_sendf(GROUND_TRIAL_TAG "%u,%s",
            GROUND_TRIAL_ARGS(trial_profile), speed_report_count, text);
    else uart_sendf("%s", text);
}

static void send_trial_ack(uint32_t seq, const char *type)
{
    if ((!trial_profile.cps && !preview.track_pair && !air_plan.tag[0]) || !strcmp(type, "CMD")) send_ack(seq, type);
    else send_trial_reply("ACK,seq=%lu,type=%s,t_ms=%lu\n",
                (unsigned long)seq, type, (unsigned long)HAL_GetTick());
}

/* Called once after the actual signed output has been applied and checked.
 * Increment even when two successive corrections happen to be identical. */
static void send_speed_report(uint32_t now)
{
    if (!speed.tracking || speed.loop.result.status != SPEED_LOOP_COMPUTED) return;
    motor_output_applied_t a = motor_output_get_applied();
    /* DRIVE t_ms identifies the encoder window, not UART send time. */
    ++speed_report_count;
    /* If a periodic TEL already used this tick, schedule the new snapshot
     * for the next tick. Never delay the control loop or invent a timestamp. */
    const uint32_t defer_ms = (s_last_tel_ms == now) ? 1U : 0U;
    s_last_tel_ms = now - TEL_PERIOD_MS + defer_ms;
    send_trial_reply("DRIVE,arm=%lu,lc=%ld,rc=%ld,lp=%d,rp=%d,at=%lu,t_ms=%lu\n",
            (unsigned long)preview.arm, (long)s_left_cps, (long)s_right_cps,
            a.left_signed_permille, a.right_signed_permille,
            (unsigned long)HAL_GetTick(), (unsigned long)speed.loop.window_ms);
}
static void preview_ack(uint32_t seq, const char *type, uint32_t now)
{
    preview.seq = s_last_seq = seq;
    s_last_accepted_cmd_ms = s_last_cmd_ms = now;
    s_has_accepted_cmd = 1U;
    send_trial_ack(seq, type);
}

/* A stop resets PWM immediately. The next step is possible only after
 * a fresh sample, a quiet interval and an echo bound to this run. */
static unsigned bench_index;
static bool quiet_sent, quiet_echoed;
static uint32_t quiet_since;

static bool bench_echo(const char *line, size_t len, duty_msg_t *m)
{
    if (!quiet_sent || quiet_echoed || preview.trial.phase!=DUTY_REST ||
        preview.phase!=PREVIEW_WAIT_KEEP || preview.seq==UINT32_MAX) return false;
    char expected[96];
    int n=snprintf(expected,sizeof expected,
        "DUTY_KEEP,seq=%lu,arm=%lu,quiet=%u,since=%lu",
        (unsigned long)preview.seq+1UL,(unsigned long)preview.arm,bench_index,
        (unsigned long)quiet_since);
    if (n<=0 || (size_t)n>=sizeof expected || (size_t)n!=len || memcmp(line,expected,len)) return false;
    *m=(duty_msg_t){.type=DUTY_MSG_KEEP,.seq=preview.seq+1U,.arm_seq=preview.arm};
    quiet_echoed=true;
    return true;
}

enum { OUTPUT_FAULT_CHECK = 1, OUTPUT_FAULT_RANGE, OUTPUT_FAULT_TIME, OUTPUT_FAULT_LIVE, OUTPUT_FAULT_WRITE };

static void abort_on_output_fault(unsigned site, int16_t left, int16_t right,
                            const duty_input_t *before, uint32_t now)
{
    /* The diagnostic uses the physical PWM just before the attempted update. */
    int applied[2] = {before->applied[0], before->applied[1]};
    for (unsigned i = 0; i < 2; ++i) {
        if (applied[i] >= -MOTOR_OUTPUT_MAX_DUTY_PERMILLE && applied[i] <= MOTOR_OUTPUT_MAX_DUTY_PERMILLE)
            applied[i] *= ground_sign(trial_profile, i);
    }
    preview_close();
    send_trial_reply("DUTY_ABORT,arm=%lu,seq=%lu,code=%u,sides=0,t_ms=%lu,"
            "site=%u,ql=%d,qr=%d,al=%d,ar=%d\n",
            (unsigned long)preview.arm, (unsigned long)preview.seq,
            (unsigned)DUTY_OUTPUT, (unsigned long)now, site,
            (int)left, (int)right, applied[0], applied[1]);
}

static void bench_fault(duty_reason_t reason, unsigned sides, uint32_t now)
{
    if (reason == DUTY_OUTPUT && speed.enabled) {
        const duty_input_t before = preview_input(now);
        abort_on_output_fault(OUTPUT_FAULT_CHECK, expected_track_pwm(&preview.trial, &speed, 0),
                        expected_track_pwm(&preview.trial, &speed, 1), &before, now);
        return;
    }
    preview_close();
    send_trial_reply("DUTY_ABORT,arm=%lu,seq=%lu,code=%u,sides=%u,t_ms=%lu\n",
               (unsigned long)preview.arm,(unsigned long)preview.seq,
               (unsigned)reason,sides,(unsigned long)now);
}

/* Use the measured encoder, CPS, and actual signed PWM. Never substitute
 * expected movement. The 300 ms lease also applies during a start search. */
static int16_t bench_update(duty_trial_t *t, duty_input_t *in, uint32_t now)
{
    if (bench_index && t->phase==DUTY_REST && now-t->phase_ms<2000U &&
        !quiet_echoed && now-t->still_ms>=400U) in->permitted=false;
    int16_t value=duty_trial_update(t,in,now);
    if (quiet_sent && t->phase==DUTY_REST && t->still_ms!=quiet_since) {
        duty_trial_cancel(t);
        return 0;
    }
    return value;
}

/* START 응답에 선택한 쪽을 그대로 돌려준다. ESP32는 일치해야 KEEP을 보낸다. */
static const char *bench_start_name(duty_target_t target)
{
    return target==DUTY_LEFT ? "DUTY_LEFT" : target==DUTY_RIGHT ? "DUTY_RIGHT" : "DUTY_START";
}

static bool speed_plan_ok(const duty_msg_t *m)
{
    const duty_plan_t *p = &m->plan;
    return !speed.enabled || (speed.arm == m->arm_seq && speed_mode_name(speed.ctl.mode) && speed.loop.result.status == SPEED_LOOP_IDLE &&
        p->target == DUTY_BOTH && p->mode == DUTY_DOWN &&
        p->high == ground_level_pm(trial_profile) &&
        p->low == p->high && p->step == 1U && speed.ctl.mode == SPEED_MODE_PI &&
        speed.target == trial_profile.cps && ground_valid(trial_profile) &&
        (speed.target > 0 ? 1 : -1) == p->direction);
}

static duty_reason_t speed_failure(speed_status_t status)
{
    switch (status) {
    case SPEED_LOOP_ZERO: case SPEED_LOOP_PERMISSION: return DUTY_PERMISSION;
    case SPEED_LOOP_TIMEOUT: return DUTY_TIMEOUT;
    case SPEED_LOOP_POLL_GAP: return DUTY_POLL_GAP;
    case SPEED_LOOP_SAMPLE: return DUTY_SAMPLE;
    case SPEED_LOOP_DIRECTION: return DUTY_REVERSE;
    case SPEED_LOOP_NO_START: return DUTY_NO_START;
    case SPEED_LOOP_LOST_MOTION: return DUTY_STOPPED;
    default: return DUTY_OUTPUT;
    }
}

static void reject_speed(duty_trial_t *t, duty_reason_t reason)
{
    duty_trial_cancel(t);
    t->reason = reason;
}

static duty_reason_t check_ground_limits(const speed_trial_t *s, const duty_input_t *in,
                                     unsigned *sides)
{
    unsigned reverse = 0, fast = 0, far = 0;
    uint64_t delta[2];
    for (unsigned i = 0; i < 2; ++i) {
        if (in->count[i] < s->origin[i] || in->cps[i] < 0) reverse |= 1U << i;
        if (in->cps[i] >= 1000) fast |= 1U << i;
        delta[i] = (uint64_t)in->count[i] - (uint64_t)s->origin[i];
        if (delta[i] >= trial_profile.limit) far |= 1U << i;
    }
    if ((*sides = reverse)) return DUTY_REVERSE;
    if ((*sides = fast)) return DUTY_GROUND_SPEED;
    if ((*sides = far)) return DUTY_GROUND_DISTANCE;
    unsigned lead = delta[0] > delta[1] ? 0U : 1U;
    if (delta[lead] - delta[1U - lead] >= 100U) {
        *sides = 1U << lead;
        return DUTY_GROUND_SKEW;
    }
    return DUTY_OK;
}

static void enter_final_rest(duty_trial_t *t, speed_trial_t *s,
                             const duty_input_t *in, uint32_t now)
{
    s->tracking = false;
    s->waiting_keep = 0U;
    s->held = s->keep_ready = false;
    s->loop = (speed_loop_t){0};
    s->ctl = (speed_control_t){0};
    t->request = 0;
    t->phase = DUTY_REST;
    t->final_rest = true;
    t->phase_ms = t->still_ms = t->poll_ms = now;
    t->prev = *in;
}

/* Only modifies the proposed states. A KEEP validates copies using the OLD
 * command time. No output, point count or window is committed by the parser. */
static void predict_trial_state(duty_trial_t *t, speed_trial_t *s, duty_input_t *in, uint32_t now)
{
    if (!s->enabled || t->final_rest) {
        (void)bench_update(t, in, now);
        return;
    }
    if (s->arm != in->arm_seq || !ground_valid(trial_profile) || s->target != trial_profile.cps ||
        s->ctl.mode != SPEED_MODE_PI || (s->target > 0 ? 1 : -1) != t->plan.direction) {
        reject_speed(t, DUTY_PERMISSION);
        return;
    }
    if (encoder_snapshot_ms != in->sample_ms || encoder_clocks.tim3_ms != encoder_clocks.tim5_ms ||
        in->sample_ms - encoder_clocks.tim3_ms >= 100U) {
        reject_speed(t, DUTY_SAMPLE);
        return;
    }

    if (!s->tracking) {
        const bool starting = t->phase == DUTY_REST;
        (void)bench_update(t, in, now);
        if (t->phase == DUTY_ABORT) return;
        if (t->phase == DUTY_RUN) {
            if (starting) {
                s->origin[0] = in->count[0];
                s->origin[1] = in->count[1];
            }
            unsigned sides;
            duty_reason_t why = check_ground_limits(s, in, &sides);
            if (why != DUTY_OK) {
                reject_speed(t, why);
                t->fault_sides = sides;
                return;
            }
        }
        if (t->final_rest) {
            reject_speed(t, DUTY_UNCONFIRMED);
            return;
        }
        if (t->phase != DUTY_RUN) return;
        /* Preserve the original handoff limit even in the longer trial. */
        if (now - t->phase_ms >= 1000U) {
            reject_speed(t, DUTY_UNCONFIRMED);
            return;
        }
        if (!t->side[0].rolling || !t->side[1].rolling ||
            t->side[0].good < 2U || t->side[1].good < 2U ||
            in->sample_ms != encoder_clocks.tim3_ms) return;

        const speed_loop_config_t cfg = {.arm_seq=s->arm, .kp_milli=speed_kp_milli(s->ctl.mode), .cap_pm=GROUND_PI_MAX_PM};
        speed_result_t first = trial_profile.start_pm ?
            speed_loop_attach_pivot(&s->loop, cfg, trial_profile.start_pm, in, encoder_clocks, now) :
            speed_loop_attach(&s->loop, cfg, s->target, true, in, encoder_clocks, now);
        if (first.status != SPEED_LOOP_HOLD) {
            reject_speed(t, speed_failure(first.status));
            return;
        }
        s->tracking = true;
        return;
    }

    /* Independent outputs replace the equal-output startup check. Keep
     * phase_ms anchored to the first PWM write across the handoff. */
    speed_result_t out = update_speed_control(&s->loop, &s->ctl, s->target, in, encoder_clocks, now);
    if (out.status != SPEED_LOOP_HOLD && out.status != SPEED_LOOP_COMPUTED) {

        reject_speed(t, speed_failure(out.status));
        for (unsigned i=0; i<2; ++i) {
            if (out.status == SPEED_LOOP_LOST_MOTION &&
                (!in->cps[i] || in->count[i] == s->loop.baseline[i]))
                t->fault_sides |= 1U<<i;
            if (out.status == SPEED_LOOP_DIRECTION && (t->plan.direction>0 ?
                in->cps[i]<0 || in->count[i]<s->loop.last.count[i] :
                in->cps[i]>0 || in->count[i]>s->loop.last.count[i]))
                t->fault_sides |= 1U<<i;
        }
        return;
    }
    unsigned sides;
    duty_reason_t why = check_ground_limits(s, in, &sides);
    if (why != DUTY_OK) {
        reject_speed(t, why);
        t->fault_sides = sides;
        return;
    }
    if (now - t->phase_ms >= ground_ms(trial_profile)) {
        enter_final_rest(t, s, in, now);
    }
}

/* Foreground only. Keep the decision inputs until USB is ready. */
#if TMR_LINK_DIAGNOSTICS_ENABLED
static struct {
    const char *why;
    uint32_t arm, tick, age, waiting;
    unsigned reports, len, queued, held;
} rx_fault_trace;

uint16_t uart_mvp_take_rx_trace(char *line, uint16_t capacity)
{
    if (!rx_fault_trace.why || s_state == ROBOT_ARMED || !line || !capacity) return 0U;
    int n = snprintf(line, capacity,
        "RX_UPDATE,arm=%lu,t_ms=%lu,reports=%u,why=%s,len=%u,queued=%u,"
        "age_ms=%lu,held=%u,waiting=%lu\r\n",
        (unsigned long)rx_fault_trace.arm, (unsigned long)rx_fault_trace.tick, rx_fault_trace.reports,
        rx_fault_trace.why, rx_fault_trace.len, rx_fault_trace.queued, (unsigned long)rx_fault_trace.age,
        rx_fault_trace.held, (unsigned long)rx_fault_trace.waiting);
    if (n <= 0 || n >= capacity) return 0U;
    rx_fault_trace.why = NULL;
    return (uint16_t)n;
}
#endif

static bool abort_rx_update(uint32_t now, const char *why, unsigned queued, uint32_t age)
{
#if TMR_LINK_DIAGNOSTICS_ENABLED
    rx_fault_trace.why = why;
    rx_fault_trace.arm = preview.arm;
    rx_fault_trace.tick = now;
    rx_fault_trace.age = age;
    rx_fault_trace.waiting = speed.waiting_keep;
    rx_fault_trace.reports = speed_report_count;
    rx_fault_trace.len = s_line_len;
    rx_fault_trace.queued = queued;
    rx_fault_trace.held = speed.held;
#else
    (void)why;
    (void)queued;
    (void)age;
#endif
    bench_fault(DUTY_RX_UPDATE, 0U, now);
    return false;
}

/* A partial line can veto a write. It can never authorize one. */
static const char *check_keep_prefix(unsigned queued)
{
    if (preview.seq == UINT32_MAX) return "seq_limit";
    char expected[64];
    int n = air_plan.tag[0] ?
        snprintf(expected, sizeof expected, "%s,DUTY_KEEP,seq=%lu,arm=%lu\n",
                 air_plan.tag, (unsigned long)preview.seq + 1UL, (unsigned long)preview.arm) :
        snprintf(expected, sizeof expected, GROUND_TRIAL_TAG "DUTY_KEEP,seq=%lu,arm=%lu\n",
                     GROUND_TRIAL_ARGS(trial_profile), (unsigned long)preview.seq + 1UL, (unsigned long)preview.arm);
    if (n <= 0 || (size_t)n >= sizeof expected || s_line_len + queued > (size_t)n ||
        memcmp(s_line, expected, s_line_len)) return "prefix";
    /* The ISR only appends. Leave all bytes for the normal parser. */
    unsigned tail = s_rx_rb.tail;
    for (unsigned i = 0; i < queued; ++i) {
        if (s_rx_rb.buffer[(tail + i) % RING_BUFFER_SIZE] !=
            (uint8_t)expected[s_line_len + i]) return "prefix";
    }
    return NULL;
}

/* A single slot belongs to the current 100 ms encoder window. While the
 * next KEEP is incomplete, advance the window but not PWM or the integrator. */
static bool apply_motor_output(duty_trial_t next, speed_trial_t proposed, uint32_t now, bool *retry_rx)
{
    /* Check the original PWM edge before any fragmented KEEP can defer a write. */
    if (trial_profile.start_pm > GROUND_PI_MAX_PM && !speed_report_count &&
        preview.trial.phase == DUTY_RUN && now - preview.trial.phase_ms >= GROUND_BOOST_MS) {
        bench_fault(DUTY_LAUNCH_TIMEOUT, 0U, now);
        return false;
    }
    bool update = speed.tracking && proposed.tracking &&
                  proposed.loop.result.status == SPEED_LOOP_COMPUTED;
    if (update) proposed.window_sample = s_encoder_sample;
    if (speed.waiting_keep && proposed.tracking &&
        (speed.loop.last.cps[0] != (int64_t)s_left_cps * ground_sign(trial_profile, 0) ||
         speed.loop.last.cps[1] != (int64_t)s_right_cps * ground_sign(trial_profile, 1))) {
        bench_fault(DUTY_SAMPLE, 0U, now);
        return false;
    }
    if (proposed.tracking && (update || speed.waiting_keep)) {
        unsigned queued = ring_buffer_available(&s_rx_rb);
        uint32_t age = HAL_GetTick() - proposed.loop.window_ms;
        if (speed.waiting_keep || queued || s_line_len) {
            if (age > 5U || (speed.waiting_keep && update))
                return abort_rx_update(now, "timeout", queued, age);
            if (queued && retry_rx) {
                *retry_rx = true;
                return false;
            }
            if (speed.keep_ready) {
                if (queued || s_line_len || !speed.waiting_keep ||
                    speed.waiting_keep != preview.seq + 1U)
                    return abort_rx_update(now, "extra", queued, age);
                proposed.loop.result = speed.pending_output;
                proposed.ctl = speed.pending_ctl;
                proposed.waiting_keep = 0U;
                proposed.held = false;
            } else {
                const char *why = check_keep_prefix(queued);
                if (why) return abort_rx_update(now, why, queued, age);
                if (update) {
                    proposed.pending_output = proposed.loop.result;
                    proposed.pending_ctl = proposed.ctl;
                    proposed.loop.result = speed.loop.result;
                    proposed.loop.result.status = SPEED_LOOP_HOLD;
                    proposed.ctl = speed.ctl;
                    proposed.waiting_keep = preview.seq + 1U;
                    proposed.held = true;
                }
            }
        }
    }

    const int16_t left = expected_track_pwm(&next, &proposed, 0);
    const int16_t right = expected_track_pwm(&next, &proposed, 1);
    const bool changed = left != expected_track_pwm(&preview.trial, &speed, 0) ||
                         right != expected_track_pwm(&preview.trial, &speed, 1);
    if (!left && !right) {
        if (changed) motor_output_stop_all();
        if (next.phase == DUTY_DONE && (s_line_len || ring_buffer_available(&s_rx_rb)))
            return false;
    } else {
        const uint32_t tick = HAL_GetTick();
        const duty_input_t check = preview_input(tick);
        unsigned sides;
        if (!check.permitted || !check.valid || tick - check.sample_ms > 20U) {
            bench_fault(check.permitted ? DUTY_SAMPLE : DUTY_PERMISSION, 0U, tick);
            return false;
        }
        duty_reason_t why = check_ground_limits(&proposed, &check, &sides);
        if (why != DUTY_OK) {
            bench_fault(why, sides, tick);
            return false;
        }
        const int along_left = ground_sign(trial_profile, 0) * left;
        const int along_right = ground_sign(trial_profile, 1) * right;
        const bool elevated = along_left > GROUND_PI_MAX_PM || along_right > GROUND_PI_MAX_PM;
        const bool launching = !speed_report_count &&
            (!proposed.tracking || proposed.loop.result.status == SPEED_LOOP_HOLD);
        if (next.phase != DUTY_RUN || !ground_valid(trial_profile) ||
            along_left <= 0 || along_right <= 0 ||
            (elevated && (!launching || along_left != (int)trial_profile.start_pm ||
                          along_right != (int)trial_profile.start_pm))) {
            abort_on_output_fault(OUTPUT_FAULT_RANGE, left, right, &check, tick);
            return false;
        }
        if ((changed || proposed.tracking != speed.tracking) && !speed.tracking &&
            (s_line_len || ring_buffer_available(&s_rx_rb))) {
            bench_fault(proposed.tracking ? DUTY_RX_ATTACH : DUTY_RX_START, 0U, tick);
            return false;
        }
        const uint32_t at = HAL_GetTick();
        if (at - check.sample_ms > 20U) {
            bench_fault(DUTY_SAMPLE, 0U, at);
            return false;
        }
        if (!preview_live(at)) {
            abort_on_output_fault(OUTPUT_FAULT_LIVE, left, right, &check, at);
            return false;
        }
        /* A KEEP or an attach cannot restart the launch interval. */
        if (trial_profile.start_pm > GROUND_PI_MAX_PM && !speed_report_count &&
            at - next.phase_ms >= GROUND_BOOST_MS) {
            bench_fault(DUTY_LAUNCH_TIMEOUT, 0U, at);
            return false;
        }
        if (at - next.phase_ms >= ground_ms(trial_profile)) {
            if (at - next.phase_ms != ground_ms(trial_profile) || at - now != 1U ||
                !speed.tracking || !proposed.tracking) {
                abort_on_output_fault(OUTPUT_FAULT_TIME, left, right, &check, at);
                return false;
            }
            motor_output_stop_all();
            enter_final_rest(&next, &proposed, &check, at);
        } else if (changed && motor_output_set_signed(left, right) != HAL_OK) {
            abort_on_output_fault(OUTPUT_FAULT_WRITE, left, right, &check, at);
            return false;
        }
    }
    preview.trial = next;
    speed = proposed;
    if (!preview_live(HAL_GetTick())) {
        preview_close();
        return false;
    }
    return true;
}

#include "motor_bench.inc"

static bool preview_message(const duty_msg_t *m, uint32_t now, ground_profile_t profile,
                            unsigned pair, motor_bench_t air)
{
    if (m->type == DUTY_MSG_SELECT) {
        /* 선택만으로 ARM을 실행하지 않는다. seq 순환은 허용하지 않는다. */
        /* A new run requires a fresh SELECT after an explicit stop. */
        if (preview.phase==PREVIEW_CLOSED && s_state==ROBOT_DISARMED &&
            s_reason==ROBOT_REASON_DISARM && m->seq>s_last_seq &&
            s_encoder_sample.valid && !s_left_cps && !s_right_cps && preview_ready())
            memset(&preview,0,sizeof preview);
        if (preview.phase != PREVIEW_IDLE || s_state != ROBOT_DISARMED ||
            !preview_ready() || m->seq > UINT32_MAX - 4U ||
            m->arm_seq != m->seq + 1U) return false;
        preview.track_pair = pair;
        air_plan = air;
        trial_profile = profile;
        speed_report_count = 0;
        speed = (speed_trial_t){.enabled=!air.tag[0], .ctl={.mode=SPEED_MODE_PI},
                                .target=profile.cps, .arm=m->arm_seq};
        bench_index=0;
        quiet_sent=quiet_echoed=false;
        preview.phase = PREVIEW_WAIT_ARM;
        preview.arm = m->arm_seq;
        preview.seq = m->seq;
        preview.selected_ms = now;
        preview.errors = s_error_count;
        preview.drops = ring_buffer_dropped(&s_rx_rb);
        send_trial_ack(m->seq, "DUTY_GROUND");
        return true;
    }

    duty_input_t in = preview_input(now);
    if (!in.permitted || !in.valid || m->arm_seq != preview.arm ||
        preview.seq == UINT32_MAX || m->seq != preview.seq + 1U) return false;
    if (air_plan.tag[0]) {
        if (m->type == DUTY_MSG_START && preview.phase == PREVIEW_WAIT_START) {
            if (!motor_bench_begin(m, &in, now)) return false;
            preview.phase = PREVIEW_WAIT_KEEP;
            preview_ack(m->seq, bench_start_name(m->plan.target), now);
            return true;
        }
        if (m->type != DUTY_MSG_KEEP || preview.phase != PREVIEW_WAIT_KEEP) return false;
        unsigned sides = 0;
        duty_reason_t why = motor_bench_guard(&in, now, &sides);
        if (why != DUTY_OK) bench_fault(why, sides, now);
        else preview_ack(m->seq, "DUTY_KEEP", now);
        return true;
    }
    if (m->type == DUTY_MSG_START && preview.phase == PREVIEW_WAIT_START) {
        in.last_cmd_ms = now;
        const uint16_t limit = pair ? track_pair_permille(pair) :
            trial_profile.start_pm ? (uint16_t)trial_profile.start_pm : GROUND_PI_MAX_PM;
        if (pair && (!limit || speed.enabled || m->plan.target != DUTY_BOTH ||
            m->plan.mode != DUTY_DOWN || m->plan.direction != left_track_sign(pair) ||
            m->plan.low != limit || m->plan.high != limit || m->plan.step != 1U)) return false;
        if (!speed_plan_ok(m)) return false;
        if (!duty_trial_begin(&preview.trial, &m->plan, limit, &in, now)) return false;
        preview.trial.forward12_5s = (pair == PAIR_FORWARD_12);
        /* The profile was checked at SELECT and matched at START. Bind only
         * these magnitudes, never arbitrary per-track values from the wire. */
        if (speed.enabled && trial_profile.turn == GROUND_LIFTED_LEFT) {
            for (unsigned i = 0; i < 2; ++i)
                preview.trial.start_pm[i] = ground_start_pm(trial_profile, i);
        }

        preview.phase = PREVIEW_WAIT_KEEP;
        /* 첫 KEEP 전에 어느 궤도와 탐색 방식을 승인했는지 함께 대조한다. */
        const char *type = bench_start_name(m->plan.target);
        if (m->plan.mode == DUTY_SEEK)
            type = m->plan.target == DUTY_LEFT ? "SEEK_LEFT" : "SEEK_RIGHT";
        if (m->plan.mode == DUTY_SEEK_STEP)
            type = m->plan.target == DUTY_LEFT ? "SSTEP_LEFT" : "SSTEP_RIGHT";
        preview_ack(m->seq, type, now);
        return true;
    }
    if (m->type != DUTY_MSG_KEEP || preview.phase != PREVIEW_WAIT_KEEP) return false;

    /* 이전 승인 시각으로 먼저 검사한다. 남은 RX 처리 전에 전환을 확정하지 않는다. */
    duty_trial_t check = preview.trial;
    speed_trial_t dry = speed;
    predict_trial_state(&check, &dry, &in, now);
    if (check.phase == DUTY_ABORT || (!speed.enabled && check.phase == DUTY_DONE)) {
        if (check.phase==DUTY_ABORT) bench_fault(check.reason,check.fault_sides,now);
        else preview_close();
        return true;
    }
    /* If this KEEP completes in the control window, serialize DRIVE first.
     * Validate against the old lease above. Never acknowledge a fragment. */
    if (speed.tracking && dry.tracking &&
        (speed.waiting_keep || dry.loop.result.status == SPEED_LOOP_COMPUTED)) {
        if (speed.keep_ready) return false;
        speed.keep_ready = true;
    } else {
        preview_ack(m->seq, "DUTY_KEEP", now);
    }
    return true;
}

/* false일 때만 기존 처리기로 넘긴다. 허용 목록은 PING, DISARM, 선택 후 ARM이다. */
static bool preview_intercept(const char *line, size_t len,
    uart_frame_parse_result_t parsed, const uart_frame_t *f)
{
    const uint32_t now = HAL_GetTick();
    if (parsed == UART_FRAME_PARSE_OK) {
        if (f->type == UART_FRAME_TYPE_DISARM) {
            preview_close();
            return false;
        }
        if (f->type == UART_FRAME_TYPE_PING) return false;
        if (f->type == UART_FRAME_TYPE_ARM && preview.phase == PREVIEW_WAIT_ARM &&
            f->seq == preview.arm && preview_live(now)) {
            preview.seq = f->seq;
            preview.phase = PREVIEW_WAIT_ZERO;
            return false;
        }
        /* 0 명령도 일반 모터 변환 함수를 통과시키지 않는다. */
        if (f->type == UART_FRAME_TYPE_CMD && preview.phase == PREVIEW_WAIT_ZERO &&
            preview_live(now) && f->seq == preview.arm + 1U &&
            f->timeout_ms == CMD_TIMEOUT_DEFAULT_MS &&
            !f->vx_mmps && !f->w_mradps && !f->distance_mm) {
            preview.phase = PREVIEW_WAIT_START;
            preview_ack(f->seq, "CMD", now);
            return true;
        }
    }
    duty_msg_t m;

    ground_profile_t profile = {0};
    motor_bench_t air = {0};
    const bool motor = len > MOTOR_BENCH_TAG_LEN && line[MOTOR_BENCH_TAG_LEN] == ',' &&
                       motor_bench_decode(line, &air);
    const char *body = motor ? line + MOTOR_BENCH_TAG_LEN + 1 : ground_prefix(line, &profile);
    size_t skip = body ? (size_t)(body-line) : len;
    const bool same = ground_same(profile, trial_profile) && !preview.track_pair &&
                      !strcmp(air.tag, air_plan.tag);
    bool decoded = body && skip < len && (motor || ground_valid(profile)) &&
        (duty_uart_parse(body, len-skip, &m) || (same && bench_echo(body,len-skip,&m)));
    if (decoded && (m.type == DUTY_MSG_SELECT || same) &&
        preview_message(&m, now, profile, 0U, air)) return true;
    preview_close();
    const char *type = uart_frame_type_name(f->type);
    if (decoded) {
        if (m.type == DUTY_MSG_SELECT) type = "DUTY_GROUND";
        else if (m.type == DUTY_MSG_START) type = bench_start_name(m.plan.target);
        else type = "DUTY_KEEP";
    }
    send_err(decoded ? m.seq : f->seq, type, "BENCH_BLOCKED");
    return true;
}

static void preview_poll(bool *retry_rx)
{
    if (preview.phase==PREVIEW_IDLE || preview.phase==PREVIEW_CLOSED) return;
    uint32_t now=HAL_GetTick();
    if (!preview_live(now)) {
        preview_close();
        return;
    }
    if (preview.phase!=PREVIEW_WAIT_KEEP) return;
    if (air_plan.tag[0]) {
        motor_bench_poll(now);
        return;
    }
    duty_input_t in=preview_input(now);
    duty_trial_t next=preview.trial;
    const int16_t old=next.request;

    speed_trial_t proposed = speed;
    predict_trial_state(&next, &proposed, &in, now);
    int16_t value = next.request;
    if (next.phase==DUTY_ABORT) {
        bench_fault(next.reason,next.fault_sides,now);
        return;
    }
    if (speed.enabled) {
        if (!apply_motor_output(next, proposed, now, retry_rx)) return;
        next = preview.trial;
        value = next.request;
        if (old && next.final_rest) now = next.phase_ms;
        send_speed_report(now);
        if (speed.keep_ready) {
            speed.keep_ready = false;
            if (!preview_live(HAL_GetTick())) {
                preview_close();
                return;
            }
            preview_ack(preview.seq + 1U, "DUTY_KEEP", now);
        }
    } else {
        /* An unfinished line can be a stop. Do not postpone any zero. */
        if (((value && value!=old) || next.phase==DUTY_DONE) &&
            (s_line_len || ring_buffer_available(&s_rx_rb))) return;
        if (value!=old) {
            if (!value) motor_output_stop_all();
            else if ((preview.track_pair && (preview.seq <= preview.arm + 2U ||
                      value != track_pair_permille(preview.track_pair) * left_track_sign(preview.track_pair))) ||
                     value < -100 || value > (preview.track_pair == PAIR_FORWARD_12 ? FORWARD_12_PM : 100) ||
                     !preview_live(HAL_GetTick()) ||
                     motor_output_set_signed(duty_output(next.plan.target,0,value),
                                             right_track_pwm(duty_output(next.plan.target,1,value)))!=HAL_OK) {
                bench_fault(DUTY_OUTPUT,0U,now);
                return;
            }
            preview.trial=next;
            if (!preview_live(HAL_GetTick())) {
                preview_close();
                return;
            }
        } else preview.trial=next;
    }
    if (value!=old) {
        quiet_sent=quiet_echoed=false;
        if (!bench_index) preview_first_permille=value;
        ++bench_index;
        if (duty_seeking(next.plan.mode)) {
            send_trial_reply("DUTY_POINT,arm=%lu,i=%u,value=%d,t_ms=%lu,m=%08lx%08lx\n",
                       (unsigned long)preview.arm,bench_index,(int)value,(unsigned long)now,
                       (unsigned long)next.misses[1],(unsigned long)next.misses[0]);
        } else {
            send_trial_reply("DUTY_POINT,arm=%lu,i=%u,value=%d,t_ms=%lu\n",
                       (unsigned long)preview.arm,bench_index,(int)value,(unsigned long)now);
        }
    }
    /* Both tracks must be still. Signal the midpoint once, then require
     * the remaining 200 ms and a matching echo before any restart. */
    if (bench_index && !quiet_sent && next.phase==DUTY_REST &&
        next.still_ms-next.phase_ms<1600U && now-next.still_ms>=200U &&
        now-in.sample_ms<=5U) {
        quiet_sent=true;
        quiet_since=next.still_ms;
        send_trial_reply("DUTY_QUIET,arm=%lu,i=%u,since=%lu,t_ms=%lu\n",
                   (unsigned long)preview.arm,bench_index,(unsigned long)quiet_since,
                   (unsigned long)now);
    }
    if (next.phase==DUTY_DONE) {
        preview_close();
        if (duty_seeking(next.plan.mode)) {
            send_trial_reply("DUTY_RESULT,arm=%lu,seq=%lu,proposed=%d,t_ms=%lu,m=%08lx%08lx\n",
                       (unsigned long)preview.arm,(unsigned long)preview.seq,
                       (int)preview_first_permille,(unsigned long)now,
                       (unsigned long)next.misses[1],(unsigned long)next.misses[0]);
        } else {
            send_trial_reply("DUTY_RESULT,arm=%lu,seq=%lu,proposed=%d,t_ms=%lu\n",
                       (unsigned long)preview.arm,(unsigned long)preview.seq,
                       (int)preview_first_permille,(unsigned long)now);
        }
    }
}
#endif

static void handle_ping(uint32_t command_seq)
{
    s_last_seq = command_seq;

#if UART_MVP_SUPPRESS_PONG_TEST_ENABLED
    return;
#endif

#if UART_MVP_STALE_PONG_ONCE_TEST_ENABLED
    if (s_stale_pong_sent == 0u) {
        s_stale_pong_sent = 1u;
        uart_sendf("PONG,seq=%lu,t_ms=%lu\n",
                (unsigned long)(command_seq - 1u),
                (unsigned long)HAL_GetTick());
        return;
    }
#endif

    uart_sendf("PONG,seq=%lu,t_ms=%lu\n",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick());
}

/* A one-shot fault replaces the normal reply, never the stop operation. */
static bool try_disarm_test_ack(uint32_t command_seq)
{
    (void)command_seq;
#if UART_MVP_DUPLICATE_DISARM_ACK_SEQ_ONCE_TEST_ENABLED
    if (s_duplicate_disarm_ack_seq_sent == 0u) {
        s_duplicate_disarm_ack_seq_sent = 1u;
        uart_sendf(
            "ACK,seq=%lu,seq=%lu,type=DISARM,t_ms=%lu\n",
            (unsigned long)command_seq,
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_TRAILING_COMMA_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_trailing_comma_disarm_ack_sent == 0u) {
        s_trailing_comma_disarm_ack_sent = 1u;
        uart_sendf(
            "ACK,seq=%lu,type=DISARM,t_ms=%lu,\n",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_OVERFLOW_DISARM_ACK_SEQ_ONCE_TEST_ENABLED
    if (s_overflow_disarm_ack_seq_sent == 0u) {
        s_overflow_disarm_ack_seq_sent = 1u;
        uart_sendf(
            "ACK,seq=4294967296,type=DISARM,t_ms=%lu\n",
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_PARTIAL_FRAME_NAME_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_partial_frame_name_disarm_ack_sent == 0U) {
        s_partial_frame_name_disarm_ack_sent = 1U;
        uart_sendf(
            "AC,seq=%lu,type=DISARM,t_ms=%lu\n",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_EMBEDDED_CR_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_embedded_cr_disarm_ack_sent == 0u) {
        s_embedded_cr_disarm_ack_sent = 1u;
        uart_sendf(
            "ACK,seq=%lu,\rtype=DISARM,t_ms=%lu\n",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_CONTROL_BYTE_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_control_byte_disarm_ack_sent == 0u) {
        s_control_byte_disarm_ack_sent = 1u;
        uart_sendf(
            "ACK,seq=%lu," "\x01" "type=DISARM,t_ms=%lu\n",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );
        return true;
    }
#endif
#if UART_MVP_OVERLONG_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_overlong_disarm_ack_sent == 0u) {
        uint8_t overlong_tail[257u];
        size_t i;

        s_overlong_disarm_ack_sent = 1u;

        uart_sendf(
            "ACK,seq=%lu,type=DISARM,t_ms=%lu,",
            (unsigned long)command_seq,
            (unsigned long)HAL_GetTick()
        );

        for (i = 0U; i < 256U; i++) {
            overlong_tail[i] = (uint8_t)'X';
        }

        overlong_tail[256U] = (uint8_t)'\n';

        (void)HAL_UART_Transmit(
            s_uart,
            overlong_tail,
            (uint16_t)sizeof(overlong_tail),
            100
        );
        return true;
    }
#endif
#if UART_MVP_STALE_DISARM_ACK_ONCE_TEST_ENABLED
    if (s_stale_disarm_ack_sent == 0u) {
        s_stale_disarm_ack_sent = 1u;
        send_ack(command_seq - 1u, "DISARM");
        return true;
    }
#endif
#if UART_MVP_WRONG_DISARM_ACK_TYPE_ONCE_TEST_ENABLED
    if (s_wrong_disarm_ack_type_sent == 0u) {
        s_wrong_disarm_ack_type_sent = 1u;
        send_ack(command_seq, "ARM");
        return true;
    }
#endif
    return false;
}

static void handle_disarm(uint32_t command_seq)
{
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    const uint8_t delay_disarm_ack = delayed_disarm_ack_eligible();
    s_delayed_disarm_ack.zero_cmd_seen = 0U;
#endif
    /* Stop and publish the resulting state before any kind of ACK. */
    distance_move_cancel(&s_distance_move);
    motor_output_stop_all();
    s_vx_mmps = 0;
    s_w_mradps = 0;
    if (estop_enforce_latch() == 0U) {
        s_state = ROBOT_DISARMED;
        s_reason = ROBOT_REASON_DISARM;
    }
    s_last_seq = command_seq;
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    if (delay_disarm_ack != 0U && s_state == ROBOT_DISARMED) {
        delayed_disarm_ack_schedule(command_seq);
        return;
    }
#endif

    if (try_disarm_test_ack(command_seq)) {
        return;
    }
    send_ack(command_seq, "DISARM");
}

static void handle_arm(uint32_t command_seq)
{
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    s_delayed_disarm_ack.zero_cmd_seen = 0U;
#endif
#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
    s_cmd_ack_drop_zero_count = 0U;
#endif
    if (s_distance_mm != 0U && command_seq == s_encoder_arm_seq) {
        distance_abort_output();
        send_err(command_seq, "ARM", "DISTANCE_DUPLICATE_ARM");
        return;
    }
    distance_move_init(&s_distance_move);
    s_distance_mm = 0U;
    s_distance_still_since_ms = HAL_GetTick();
    motor_output_stop_all();

    s_vx_mmps = 0;
    s_w_mradps = 0;
    s_cmd_timeout_ms = CMD_TIMEOUT_DEFAULT_MS;
    s_last_cmd_ms = HAL_GetTick();
    s_state = ROBOT_ARMED;
    s_reason = ROBOT_REASON_NONE;
    s_last_seq = command_seq;
    /* New measurement interval; wait for a post-ARM sample. */
    s_encoder_arm_seq = command_seq;
    s_encoder_arm_valid = true;
    s_encoder_sample.valid = false;
    s_encoder_sample.arm_valid = false;
    s_encoder_sample.arm_seq = 0U;
    send_ack(command_seq, "ARM");
}

static void handle_estop_reset(uint32_t command_seq)
{
    motor_output_stop_all();
    s_vx_mmps = 0;
    s_w_mradps = 0;

    if (estop_input_active() != 0U) {
        estop_latch_and_force_safe();
        send_err(
            command_seq,
            "ESTOP_RESET",
            "ESTOP_ACTIVE"
        );
        return;
    }

    s_estop_latched = 0U;
    s_state = ROBOT_DISARMED;
    s_reason = ROBOT_REASON_ESTOP_RESET;
    s_last_seq = command_seq;
    send_ack(command_seq, "ESTOP_RESET");
}

#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
#if TMR_DRIVE_LINK_ENABLED
#include "air48.inc"

#if TMR_TRACK183_ENABLED
static bool dv_feedback_ready(void)
{
    if (!dv_feedback_pending()) return false;

    /* Once output is off, a partial SET cannot change the terminal report.
     * Send it before the DISARMED TEL. A zero target alone is not terminal. */
    if (dv.ending && dv.reply.report.state == DRIVE_REPLY_OUTPUT_OFF &&
        dv.reply.report.end_reason != DRIVE_END_NONE) return true;

    return !s_line_len && !ring_buffer_available(&s_rx_rb);
}
#endif
#else
/* Link diagnostics run only with S0 physically locked and the two rails low. */
static bool link44_still(uint32_t now)
{
    const motor_output_applied_t pwm = motor_output_get_applied();
    if (pwm.left_signed_permille || pwm.right_signed_permille || !link_synced || !estop_input_active() || !s_estop_latched ||
        s_state != ROBOT_FAULT || s_reason != ROBOT_REASON_ESTOP_ACTIVE ||
        !dry44.low || now - dry44.low_ms >= LINK44_LEASE ||
        s_tx_fault || s_rx_desync_pending || s_rx_line_mode != UART_RX_COLLECT ||
        s_has_accepted_cmd || s_encoder_arm_valid || !s_encoder_sample.valid ||
        now - s_encoder_sample.sample_ms > 20U || s_left_cps || s_right_cps ||
        s_vx_mmps || s_w_mradps) return false;
    return !dry44.active || (dry44.errors == s_error_count &&
        dry44.drops == ring_buffer_dropped(&s_rx_rb) &&
        dry44.left == s_encoder_sample.left_count && dry44.right == s_encoder_sample.right_count);
}

#if TMR_ADC_CAPTURE88_ENABLED
/* Read-only: same lock, rails, encoder freshness and zero-output checks as DS1. */
bool uart_mvp_capture88_context(capture88_context_t *ctx)
{
    uint32_t now = HAL_GetTick();
    const sensor41_t *m = &pair41.msg;
    if (dry44.active || !link44_still(now) || !m->stm || !m->esp || !m->round ||
        now - pair41.confirmed_ms >= SENSOR41_EXPIRY) return false;
    *ctx = (capture88_context_t){s_encoder_sample.left_count, s_encoder_sample.right_count,
                                m->stm, m->esp, m->round, s_error_count};
    return true;
}
#endif

static void link44_end(void)
{
    dry44.active = false;
    dry44.pending = 0;
    pair41_clear();
}

static void link44_poll(uint32_t now)
{
    if (dry44.active && (now - dry44.stamp >= LINK44_LEASE || !link44_still(now)))
        link44_end();
}

/* The last completed E41 exchange supplies one invitation. No motor command,
 * ARM latch or accepted drive sequence is written by this path. */
static void link44_request(const char *line, size_t len, uint32_t now)
{
    const sensor41_t *m = &pair41.msg;
    if (!link44_still(now) || dry44.pending) goto reject;
    if (!dry44.active) {
        if (len != 85U || memcmp(line, "SEL,DS1,", 8) || pair41.pending ||
            !m->esp || !m->round || now - m->ms >= LINK44_LEASE ||
            (dry44.bound_esp && dry44.bound_esp != m->esp)) goto reject;
        link44_id_t id = {.esp = m->esp, .stm = m->stm, .offer = m->round};
        /* Five fixed-width numbers precede the 14-byte tag. Match delimiters,
         * identifiers, phase, sequence and timestamp as one canonical line below. */
        if (!link44_hex(line + 26, &id.session) || !link44_hex(line + 35, &id.base) ||
            id.session <= dry44.last_session || id.base <= dry44.last_seq ||
            id.base <= s_last_seq || id.offer <= dry44.last_offer) goto reject;
        memcpy(id.tag, line + 53, 14);
        dry44.id = id;
        dry44.index = 0;
        dry44.stamp = m->ms;
    }
    if (now == dry44.stamp || now - dry44.stamp >= LINK44_LEASE ||
        !link44_match(line, len, &dry44.id, dry44.index, dry44.stamp, false)) goto reject;
    int n = link44_line(dry44.reply, sizeof dry44.reply, &dry44.id, dry44.index, now, true);
    if (n <= 0) goto reject;
    if (!dry44.active) {
        dry44.bound_esp = dry44.id.esp;
        dry44.last_session = dry44.id.session;
        dry44.last_seq = dry44.id.base + LINK44_SPAN - 1U;
        dry44.last_offer = dry44.id.offer;
        dry44.errors = s_error_count;
        dry44.drops = ring_buffer_dropped(&s_rx_rb);
        dry44.left = s_encoder_sample.left_count;
        dry44.right = s_encoder_sample.right_count;
        dry44.active = true;
    }
    ++dry44.index;
    dry44.stamp = now;
    dry44.pending = (uint16_t)n;
    return;
reject:
    link44_end();
}
#endif
#endif

/* Parse first. Keep mode interception and safety checks ahead of dispatch. */
static void handle_line(const char *line, size_t line_len)
{
    uart_frame_t frame;
    uart_frame_parse_result_t parse_result;

#if TMR_K1_RUNTIME_ENABLED
#if TMR_SENSOR_LINK_BENCH_ENABLED
    const char *comma = memchr(line, ',', line_len);
#if TMR_TRACK183_ENABLED
    if (comma && line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, ",DV1,", 5)) {
        dv_line(line, line_len);
        return;
    }
    if (dv.active) link44_end();
    if (dv.ending && comma && line_len - (size_t)(comma - line) >= 5U &&
        !memcmp(comma, "," TMR_EXCHANGE ",", 5)) return;
#endif
    if (comma && (size_t)(comma - line) <= LINK44_ACTION_MAX &&
        line_len - (size_t)(comma - line) >= 5U && !memcmp(comma, "," TMR_EXCHANGE ",", 5)) {
        link44_request(line, line_len, HAL_GetTick());
        return;
    }
    if (dry44.active) link44_end();
#endif
    if (line_len >= 3U && !memcmp(line, "E41", 3U)) {
        pair41_receive(line, line_len, HAL_GetTick());
        return;
    }
#endif
    parse_result = uart_frame_parse(line, line_len, &frame);
#if TMR_DUTY_BENCH_ENABLED
    if (preview_intercept(line, line_len, parse_result, &frame)) return;
#endif
    if(parse_result != UART_FRAME_PARSE_OK){
        send_err(
            frame.seq,
            uart_frame_type_name(frame.type),
            parse_error_code(parse_result)
        );
        return;
    }

    if (s_tx_fault != 0U &&
        (frame.type == UART_FRAME_TYPE_ARM || frame.type == UART_FRAME_TYPE_CMD)){
        uart_tx_force_safe();
        return;
    }

    if(((frame.type == UART_FRAME_TYPE_ARM) ||
        (frame.type == UART_FRAME_TYPE_CMD)) &&
       (estop_enforce_latch() != 0U)) {
        send_err(
            frame.seq,
            uart_frame_type_name(frame.type),
            "ESTOP_LATCHED"
        );
        return;
    }
#if TMR_SENSOR_LINK_BENCH_ENABLED
    if (frame.type != UART_FRAME_TYPE_PING &&
        frame.type != UART_FRAME_TYPE_DISARM) {
        send_err(frame.seq, uart_frame_type_name(frame.type), "SENSOR_LINK_ONLY");
        return;
    }
#endif
#if TMR_K1_RUNTIME_ENABLED
    if (frame.type == UART_FRAME_TYPE_PING || frame.type == UART_FRAME_TYPE_DISARM)
        link_synced = true;
    if (frame.type == UART_FRAME_TYPE_DISARM) pair41_clear();
#endif
    switch (frame.type) {
        case UART_FRAME_TYPE_PING:
            handle_ping(frame.seq);
            return;
        case UART_FRAME_TYPE_DISARM:
            handle_disarm(frame.seq);
            return;
        case UART_FRAME_TYPE_ARM:
            handle_arm(frame.seq);
            return;
        case UART_FRAME_TYPE_ESTOP_RESET:
            handle_estop_reset(frame.seq);
            return;
        case UART_FRAME_TYPE_CMD:
            handle_cmd(&frame);
            return;

        case UART_FRAME_TYPE_UNKNOWN:
        default:
            send_err(0u, "UNKNOWN", "BAD_TYPE");
            return;
    }
}

void uart_mvp_init(UART_HandleTypeDef *huart){
    s_uart = huart;
    s_rx_byte = 0u;
    s_tx_head = 0U;
    s_tx_count = 0U;
    s_tx_tel_len = 0U;
#if TMR_K1_RUNTIME_ENABLED
    memset(&pair41, 0, sizeof pair41);
#if TMR_TRACK183_ENABLED
    track_adc.len = track_end.len = 0U;
    track_skipped = 0U;
#endif
#if TMR_SENSOR_LINK_BENCH_ENABLED
    memset(&dry44, 0, sizeof dry44);
#if TMR_TRACK183_ENABLED
    memset(&dv, 0, sizeof dv);
#endif
#endif
    s_tx_k1_len = 0U;
#endif
#if TMR_GYRO_STREAM_ENABLED
    s_tx_gyro_len = 0U;
#endif
    s_tx_active = 0U;
    s_tx_completed = 0U;
    s_tx_fault = 0U;

    ring_buffer_init(&s_rx_rb);

    s_line_len = 0u;
    s_line_overflow = 0u;
    s_rx_desync_pending = 0u;
    s_rx_line_mode = UART_RX_COLLECT;

    s_state = ROBOT_DISARMED;
    s_reason = ROBOT_REASON_BOOT;
    s_has_accepted_cmd = 0U;
    s_last_accepted_cmd_ms = 0U;
    s_estop_latched = 0U;
    s_last_seq = 0;
    s_stale_disarm_ack_sent = 0u;
    s_duplicate_disarm_ack_seq_sent = 0u;
    s_trailing_comma_disarm_ack_sent = 0u;
    s_overflow_disarm_ack_seq_sent = 0u;
    s_partial_frame_name_disarm_ack_sent = 0u;
    s_embedded_cr_disarm_ack_sent = 0u;
    s_control_byte_disarm_ack_sent = 0u;
    s_overlong_disarm_ack_sent = 0u;
    s_wrong_disarm_ack_type_sent = 0u;
    s_stale_pong_sent = 0u;
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    s_delayed_disarm_ack = (delayed_disarm_ack_t){0};
#endif
#if UART_MVP_DROP_CMD_ACK_ONCE_TEST_ENABLED
    s_cmd_ack_drop_used = 0U;
    s_cmd_ack_drop_zero_count = 0U;
#endif
    s_last_tel_ms = 0U;
    s_error_count = 0U;
    for (unsigned i = 0; i < LINK_CAUSES; ++i) link_counts[i] = 0U;
#if TMR_K1_RUNTIME_ENABLED
    link_fe = link_ne = link_ore = link_pe = link_waits = 0U;
    link_synced = link_waiting = link_high = false;
#endif
    s_left_cps = 0;
    s_right_cps = 0;
    s_encoder_sample = (encoder_sample_t){0};
    s_encoder_arm_seq = 0U;
    s_encoder_arm_valid = false;
    distance_move_init(&s_distance_move);
    s_distance_mm = 0U;
    s_distance_still_since_ms = HAL_GetTick();

    s_vx_mmps = 0;
    s_w_mradps = 0;
    s_cmd_timeout_ms = CMD_TIMEOUT_DEFAULT_MS;
    s_last_cmd_ms = 0u;
    (void)estop_enforce_latch();
}

void uart_mvp_set_encoder_sample(
    int32_t left_cps,
    int32_t right_cps,
    int64_t left_count,
    int64_t right_count,
    uint32_t sample_ms,
    bool valid
){
    /* Count must remain still for100ms after a fresh post-ARM baseline. */
    if (!valid || !s_encoder_sample.valid || left_cps != 0 || right_cps != 0 ||
        left_count != s_encoder_sample.left_count ||
        right_count != s_encoder_sample.right_count ||
        (uint32_t)(sample_ms - s_encoder_sample.sample_ms) > DISTANCE_MOVE_MAX_SAMPLE_AGE_MS){
        s_distance_still_since_ms = sample_ms;
    }
    /* Both paths run in the main loop, not in the UART RX interrupt. */
    s_left_cps = left_cps;
    s_right_cps = right_cps;

    s_encoder_sample = (encoder_sample_t){
        .left_count = valid ? left_count : 0,
        .right_count = valid ? right_count : 0,
        .sample_ms = sample_ms,
        .arm_seq = s_encoder_arm_valid ? s_encoder_arm_seq : 0U,
        .valid = valid,
        .arm_valid = s_encoder_arm_valid
    };
}

static void link_arm_rx(void)
{
    if (HAL_UART_Receive_IT(s_uart, &s_rx_byte, 1) != HAL_OK) {
        link_count(LINK_ARM_ERR);
        s_rx_desync_pending = 1U;
    }
}

#if TMR_K1_RUNTIME_ENABLED
static bool link_wait_low(void)
{
    if (link_synced || HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_10) == GPIO_PIN_SET)
        return false;
    link_waiting = true;
    link_high = false;
    ++link_waits;
    return true;
}

static void link_rx_poll(void)
{
    if (!link_waiting) return;
    uint32_t now = HAL_GetTick();
    if (HAL_GPIO_ReadPin(GPIOA, GPIO_PIN_10) == GPIO_PIN_RESET) {
        link_high = false;
        return;
    }
    if (!link_high) {
        link_high = true;
        link_high_ms = now;
        return;
    }
    if (now - link_high_ms < 10U) return;
    /* Only while RX interrupts are unarmed. Drain a stale data register. */
    __HAL_UART_CLEAR_OREFLAG(s_uart);
    link_waiting = false;
    link_arm_rx();
}
#endif

void uart_mvp_start_rx(void)
{
    if (s_uart == NULL) return;
#if TMR_K1_RUNTIME_ENABLED
    if (link_wait_low()) return;
#endif
    link_arm_rx();
}

void uart_mvp_on_rx_complete(UART_HandleTypeDef *huart)
{
    if (huart != s_uart) return;
#if TMR_K1_RUNTIME_ENABLED
    /* HAL calls this before ErrorCallback when RXNE and error bits coexist. */
    if (huart->ErrorCode != HAL_UART_ERROR_NONE) return;
#endif
    if (!ring_buffer_push(&s_rx_rb, s_rx_byte)) {
        link_count(LINK_RING);
        s_rx_desync_pending = 1U;
    }
    link_arm_rx();
}

void uart_mvp_on_uart_error(UART_HandleTypeDef *huart)
{
    if (huart != s_uart) return;
    link_count(LINK_IRQ);
    s_rx_desync_pending = 1U;
#if TMR_K1_RUNTIME_ENABLED
    uint32_t flags = huart->ErrorCode;
    if (flags & HAL_UART_ERROR_FE) ++link_fe;
    if (flags & HAL_UART_ERROR_NE) ++link_ne;
    if (flags & HAL_UART_ERROR_ORE) ++link_ore;
    if (flags & HAL_UART_ERROR_PE) ++link_pe;
    if (huart->RxState == HAL_UART_STATE_BUSY_RX) return;
    if (link_wait_low()) return;
    link_arm_rx();
#else
    HAL_UART_Receive_IT(huart, &s_rx_byte, 1);
#endif
}

static uint32_t process_rx(uint32_t budget){
    uint8_t byte;
    for(; budget != 0U; budget--){
        (void)estop_enforce_latch();
        command_timeout_enforce();
        distance_motion_enforce();

        if(s_rx_desync_pending != 0u){
            begin_rx_resynchronization();
        }

        if(!ring_buffer_pop(&s_rx_rb, &byte)){
            break;
        }

        if(s_rx_desync_pending != 0u){
            begin_rx_resynchronization();
            continue;
        }

        /* CAN (0x18) cancels a pending line without executing it.
         * Keep discarding through LF; preserve a prior hardware-error report.
         * Cancel a pending preview immediately. DISARM still owns its ACK.
         */
        if(byte == 0x18u){
#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED
            if (dry44.active) link44_end();
#endif
#if TMR_DUTY_BENCH_ENABLED
            preview_close();
#endif
            s_line_len = 0u;
            s_line_overflow = 0u;
            if(s_rx_line_mode == UART_RX_COLLECT){
                s_rx_line_mode = UART_RX_DISCARD_CANCEL;
            }
            continue;
        }

        if(s_rx_line_mode != UART_RX_COLLECT){
            if(byte == '\n'){
                if(s_rx_line_mode == UART_RX_DISCARD_ERROR){
                    uart_sendf("ERR,seq=0,type=RX,code=RX_DESYNC\n");
                }
                s_rx_line_mode = UART_RX_COLLECT;
            }
            continue;
        }

        if(byte == '\n'){
            if(s_line_len > 0u && s_line[s_line_len - 1u] == '\r'
#if TMR_TRACK183_ENABLED
                && (s_line_len < 8U || ((s_line_len < 10U || memcmp(s_line,"BEGIN,DV1,",10)) &&
                    memcmp(s_line,"SET,DV1,",8) && memcmp(s_line,"END,DV1,",8)))
#endif
            ){
                s_line_len--;
            }
            if(s_line_len > UART_FRAME_MAX_LEN){
                s_line_overflow = 1u;
            }
            s_line[s_line_len] = '\0';

            if(s_line_overflow){
                link_count(LINK_LINE);
                uart_sendf("ERR,seq=0,type=RX,code=LINE_OVERFLOW\n");
            }
            else if(s_line_len > 0u){
                handle_line(s_line, (size_t)s_line_len);
            }

            s_line_len = 0u;
            s_line_overflow = 0u;
            continue;
        }

        if(s_line_len < (UART_LINE_BUFFER_SIZE - 1u)){
            s_line[s_line_len] = (char)byte;
            s_line_len++;
        }
        else{
            s_line_overflow = 1u;
        }
    }

    return budget;
}

void uart_mvp_process(void){
#if TMR_K1_RUNTIME_ENABLED
    link_rx_poll();
#endif
    uart_tx_poll();
#if TMR_DUTY_BENCH_ENABLED
    uint32_t budget = UART_RX_POLL_BYTE_BUDGET;
    for (unsigned pass = 0; pass < 2U; ++pass) {
        budget = process_rx(budget);
        bool retry_rx = false;
        preview_poll(pass == 0U && budget ? &retry_rx : NULL);
        if (!retry_rx) break;
    }
#else
    (void)process_rx(UART_RX_POLL_BYTE_BUDGET);
#if TMR_DRIVE_LINK_ENABLED
    air48_start();
#endif
#endif
#if UART_MVP_DELAY_DISARM_ACK_ONCE_TEST_ENABLED
    delayed_disarm_ack_poll();
#endif
    if((HAL_GetTick() - s_last_tel_ms) >= TEL_PERIOD_MS){
#if TMR_DUTY_BENCH_ENABLED
        if (!speed.waiting_keep) {
            bool paired = speed.tracking && speed.loop.result.status == SPEED_LOOP_COMPUTED;
            send_tel(paired ? speed.window_sample : s_encoder_sample);
        }
#elif TMR_TRACK183_ENABLED
        /* BEGIN can fall between encoder reads. Keep TEL due until the first
         * post-ARM sample. Both TX polls still enforce the 20 ms ARM guard. */
        if (!dv.active || air48.phase != A48_ARM || s_encoder_sample.arm_valid) {
            send_tel(s_encoder_sample);
        }
#else
        send_tel(s_encoder_sample);
#endif
    }
    uart_tx_poll();
}
