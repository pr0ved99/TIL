#ifndef HOST_SPEED69
#error "Only for the Linux integration fixture"
#endif
#ifndef SPEED_WIRE_69_H
#define SPEED_WIRE_69_H
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* The only speed setpoints evaluated in 67. No gain or duty from the client. */
static bool target69(int cps)
{
    return cps == 280 || cps == 300 || cps == 320 || cps == -280 || cps == -300 || cps == -320;
}

static const char *prefix69(const char *line, int *cps)
{
    if (strncmp(line, "P,", 2)) return line;
    const char *p = line + 2;
    int sign = *p == '-' ? -1 : 1;
    if (sign < 0) ++p;
    int n = 0;
    for (unsigned i = 0; i < 3; ++i) {
        if (*p < '0' || *p > '9') return NULL;
        n = 10*n + (*p++ - '0');
    }
    if (*p != ',' || !target69(sign*n)) return NULL;
    *cps = sign*n;
    return p+1;
}
#endif
