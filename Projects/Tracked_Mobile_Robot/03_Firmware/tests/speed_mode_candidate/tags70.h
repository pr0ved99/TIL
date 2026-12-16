#ifndef TMR_TAGS70_H
#define TMR_TAGS70_H
#include <stddef.h>

/* Explicit tags. An uninitialized transaction cannot fall back to OFF. */
enum { MODE70_OFF = 'O', MODE70_P = 'P', MODE70_PI = 'I' };

static inline const char *name70(char mode)
{
    switch (mode) {
    case MODE70_OFF: return "OFF";
    case MODE70_P: return "P";
    case MODE70_PI: return "PI";
    default: return NULL;
    }
}

#endif
