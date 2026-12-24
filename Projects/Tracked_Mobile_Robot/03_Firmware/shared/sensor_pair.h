#ifndef TMR_SENSOR_PAIR_H
#define TMR_SENSOR_PAIR_H
#include "air48.h"
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

enum { SENSOR41_LEN = 46, SENSOR41_PERIOD = 200, SENSOR41_WAIT = 150,
       SENSOR41_ECHO = 300, SENSOR41_EXPIRY = 500 };

typedef struct {
    uint32_t stm, ms, esp, round;
} sensor41_t;

static inline int sensor41_write(char *out, size_t size, char from, sensor41_t m)
{
    int n = snprintf(out, size, "%c41," TMR_PAIR_NAME ",%08lX,%08lX,%08lX,%08lX\n",
                     from, (unsigned long)m.stm, (unsigned long)m.ms,
                     (unsigned long)m.esp, (unsigned long)m.round);
    return n == SENSOR41_LEN + 1 && (size_t)n < size ? n : 0;
}

static inline bool sensor41_read(const char *line, size_t len, char from, sensor41_t *out)
{
    if (len != SENSOR41_LEN || line[0] != from || memcmp(line + 1, "41," TMR_PAIR_NAME ",", 10))
        return false;
    uint32_t v[4] = {0};
    size_t at = 11;
    for (unsigned i = 0; i < 4; ++i) {
        if (i && line[at++] != ',') return false;
        for (unsigned j = 0; j < 8; ++j) {
            unsigned c = (unsigned char)line[at++];
            if (c >= '0' && c <= '9') c -= '0';
            else if (c >= 'A' && c <= 'F') c = c - 'A' + 10U;
            else return false;
            v[i] = v[i] * 16U + c;
        }
    }
    if (!v[0] || (!v[2] != !v[3]) || (from == 'E' && !v[2])) return false;
    *out = (sensor41_t){v[0], v[1], v[2], v[3]};
    return true;
}
#endif
