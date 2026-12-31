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
#include "duty_bench.inc"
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
