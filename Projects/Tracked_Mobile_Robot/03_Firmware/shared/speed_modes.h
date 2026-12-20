#ifndef TMR_SPEED_MODES_H
#define TMR_SPEED_MODES_H

#include <stddef.h>
#include <stdint.h>

/* Explicit tags. An uninitialized transaction cannot fall back to OFF. */
enum { SPEED_MODE_OFF = 'O', SPEED_MODE_P = 'P', SPEED_MODE_PI = 'I', SPEED_MODE_SPLIT = 'J',
       SPEED_MODE_RIGHT_280 = 'K', SPEED_MODE_RIGHT_230 = 'L', SPEED_MODE_ROOM = 'N' };

static inline const char *speed_mode_name(char mode)
{
    switch (mode) {
        case SPEED_MODE_OFF: return "OFF";
        case SPEED_MODE_P: return "P";
        case SPEED_MODE_PI: return "PI";
        case SPEED_MODE_SPLIT: return "PI_PAIR";
        case SPEED_MODE_RIGHT_280: return "PI_R280";
        case SPEED_MODE_RIGHT_230: return "PI_R230";
        case SPEED_MODE_ROOM: return "PI_ROOM";
        default: return NULL;
    }
}

/* ROOM-02 uses elapsed milliseconds since the first nonzero DUTY_POINT. */
typedef struct { uint16_t id, left, right; } room_goal_t;

static inline room_goal_t room_goal_at_ms(uint32_t ms)
{
    static const uint16_t path[30][3] = {
        {2597, 381, 500}, {2677, 434, 500}, {2758, 493, 500},
        {2838, 500, 463}, {2918, 500, 432}, {2999, 500, 425},
        {3079, 500, 403}, {3160, 500, 384}, {3240, 500, 376},
        {3321, 500, 368}, {3402, 500, 356}, {3482, 500, 357},
        {3562, 500, 345}, {3643, 500, 338}, {3723, 500, 323},
        {3804, 500, 318}, {3885, 500, 313}, {3967, 500, 305},
        {4048, 500, 300}, {4128, 500, 286}, {4208, 500, 271},
        {4288, 500, 278}, {4368, 500, 277}, {4448, 500, 281},
        {4529, 500, 256}, {4610, 500, 243}, {4691, 500, 230},
        {4771, 500, 249}, {4852, 500, 289}, {4933, 500, 277},
    };
    if (ms >= 5000U) return (room_goal_t){0, 0, 0};
    if (ms < path[0][0]) {
        unsigned left = ms < 1000U ? 500U :
                        ms >= 1700U ? 383U : 500U - 15U * (ms / 100U - 9U);
        return (room_goal_t){0, (uint16_t)left, 500};
    }
    unsigned i = 0;
    while (i + 1U < 30U && path[i + 1U][0] <= ms) ++i;
    return (room_goal_t){(uint16_t)(143U + i), path[i][1], path[i][2]};
}

/* A zero minimum disables separate left and right goals. */
static inline int split_minimum_cps(char mode)
{
    switch (mode) {
        case SPEED_MODE_SPLIT: return 320;
        case SPEED_MODE_RIGHT_280: return 280;
        case SPEED_MODE_RIGHT_230: return 230;
        default: return 0;
    }
}

/* Index zero is the shared start. Advance only on committed DRIVE reports. */
static inline int split_right_goal_cps(char mode, unsigned index)
{
    int minimum = split_minimum_cps(mode);
    if (!minimum || index >= 18U) return minimum;
    int next = 500 - 15 * (int)index;
    return next < minimum ? minimum : next;
}

#endif
