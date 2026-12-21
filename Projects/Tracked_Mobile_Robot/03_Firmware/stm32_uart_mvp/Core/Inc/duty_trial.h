#ifndef TMR_DUTY_TRIAL_H
#define TMR_DUTY_TRIAL_H

#include <stdbool.h>
#include <stdint.h>

/* 전진 또는 후진 한 방향만 한 회차로 진행한다. 숫자는 듀티 크기. */
typedef enum {
    DUTY_UP = 1, DUTY_DOWN, DUTY_RESTART, DUTY_RESTART_DOWN,
    DUTY_SEEK, DUTY_SEEK_STEP
} duty_mode_t;

static inline bool duty_seeking(duty_mode_t mode)
{
    return mode == DUTY_SEEK || mode == DUTY_SEEK_STEP;
}
typedef enum { DUTY_BOTH = 0, DUTY_LEFT, DUTY_RIGHT } duty_target_t;
typedef struct {
    duty_mode_t mode;
    int8_t direction;           // +1 전진, -1 후진
    uint16_t low, high, step;   // 0은 정지 전용. 일반 듀티 시험은 단계당 1초.
    duty_target_t target;
} duty_plan_t;

/* 시험 중 모든 출력 대조와 실제 PWM 적용에 같은 좌우 선택을 사용한다. */
static inline bool duty_selected(duty_target_t target, unsigned side)
{
    return target == DUTY_BOTH || (side == 0U ? target == DUTY_LEFT : target == DUTY_RIGHT);
}

static inline int16_t duty_output(duty_target_t target, unsigned side, int16_t level)
{
    return duty_selected(target, side) ? level : 0;
}

typedef enum { DUTY_IDLE, DUTY_REST, DUTY_RUN, DUTY_DONE, DUTY_ABORT } duty_phase_t;
typedef enum {
    DUTY_OK, DUTY_PLAN, DUTY_PERMISSION, DUTY_TIMEOUT, DUTY_SAMPLE,
    DUTY_POLL_GAP, DUTY_OUTPUT, DUTY_NOT_STILL, DUTY_REVERSE,
    DUTY_NO_START, DUTY_STOPPED, DUTY_UNCONFIRMED, DUTY_IDLE_MOVED,
    DUTY_RX_START = 13, DUTY_RX_ATTACH = 14, DUTY_RX_UPDATE = 15,
    DUTY_GROUND_DISTANCE = 16, DUTY_GROUND_SKEW = 17, DUTY_GROUND_SPEED = 18,
    DUTY_LAUNCH_TIMEOUT = 19
} duty_reason_t;

typedef struct {
    int64_t count[2];   // 왼쪽, 오른쪽. 전진이 양수.
    int32_t cps[2];
    int16_t applied[2]; // 직전 적용 PWM 보고값.
    uint32_t sample_ms, arm_seq, last_cmd_ms;
    bool valid, permitted;  // 현재 ARM의 표본, 외부 구동 허가.
} duty_input_t;

typedef struct {
    int64_t baseline;
    unsigned good, missing, quiet;
    bool rolling;
} duty_side_t;

typedef struct {
    duty_phase_t phase;
    duty_reason_t reason;
    unsigned fault_sides;   // 왼쪽 1, 오른쪽 2, 양쪽 3.
    int16_t request;    // 선택한 궤도의 부호 있는 듀티. 나머지 출력은 0.
    int16_t start_pm[2]; // 승인된 단일 PI 출발 단계만 사용. 0이면 기존 단계 출력을 따른다.
    duty_plan_t plan;
    uint16_t level, limit;
    bool final_rest;
    bool motion_seen;       // 현재 단계에서 카운트 또는 CPS 변화
    bool forward12_5s;      // 양쪽 전진 120‰ 한 단계 승인 후에만 설정. 외부 시간 입력 없음.
    uint32_t misses[2];     // 후진 탐색 전용. 비트 0~60은 40~100‰의 미출발 기록.
    uint32_t arm_seq, poll_ms, phase_ms, still_ms, window_ms;
    duty_input_t prev;
    duty_side_t side[2];
} duty_trial_t;

/* Keep zero/rest authoritative. PI uses its own per-track result after handoff. */
static inline int16_t duty_trial_output(const duty_trial_t *t, unsigned side)
{
    if (!t->request || !duty_selected(t->plan.target, side)) return 0;
    return t->start_pm[side] ? t->start_pm[side] : t->request;
}

// 새 수동 ARM마다 0으로 초기화한 상태 하나. 종료한 상태를 재사용하지 않는다.
// limit은 보드 측 회차 상한이다. 네트워크에서 받은 목표값과 구분한다.
bool duty_trial_begin(duty_trial_t *t, const duty_plan_t *plan, uint16_t limit,
                      const duty_input_t *in, uint32_t now);
int16_t duty_trial_update(duty_trial_t *t, const duty_input_t *in, uint32_t now);
void duty_trial_cancel(duty_trial_t *t);

#endif
