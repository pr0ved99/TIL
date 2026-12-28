#ifndef TMR_LINK44_H
#define TMR_LINK44_H
#include "air48.h"

#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

/* DS1 is an output-inhibited line protocol. Never pass a label to motor dispatch.
 * Only these two C-43 vectors are identifiers, never PWM setpoints. */
#if TMR_TRACK183_ENABLED
#define LINK44_ACTION_MAX TRK_LEN
#else
#define LINK44_ACTION_MAX 5U
#endif
enum { LINK44_SIZE = TMR_TRACK183_ENABLED ? 128 : 96, LINK44_LEASE = 300, LINK44_SPAN = 4096,
       /* Reserve base + 4095 for DISARM. */
       LINK44_COUNT = TMR_MANUAL_ENABLED ? LINK44_SPAN - 1 :
                      (TMR_DRIVE_LINK_ENABLED ? 96 : 45) };
typedef struct {
    uint32_t esp, stm, session, base, offer;
    char tag[15];
} link44_id_t;

static inline bool link44_tag(const char *tag)
{
#if TMR_TRACK183_ENABLED
    return trk_tag_valid(tag);
#elif TMR_AXIS_CONTROL_ENABLED
    return !strcmp(tag, TMR_AXIS_TAG);
#else
    return !strcmp(tag, "MXULF090050143") || !strcmp(tag, "MXURF090050167");
#endif
}

static inline int link44_format(const char *action, char *out, size_t size, const link44_id_t *id,
                              unsigned index, uint32_t tick, bool reply)
{
    static const char *const names[] = {"SEL", "ARM", "ZERO", "START", "KEEP"};
    if (!id->esp || !id->stm || !id->session || !id->offer || !id->base ||
        id->base > UINT32_MAX - (LINK44_SPAN - 1U) || index >= LINK44_COUNT ||
        !link44_tag(id->tag)) return 0;
    const char *name = action ? action : names[index < 4U ? index : 4U];
    int n = snprintf(out, size,
        "%s," TMR_EXCHANGE ",%08lX,%08lX,%08lX,%08lX,%08lX,%s%s%s,%08lX,%08lX\n",
        reply ? "ECHO" : name, (unsigned long)id->esp, (unsigned long)id->stm,
        (unsigned long)id->session, (unsigned long)id->base, (unsigned long)id->offer,
        id->tag, reply ? "," : "", reply ? name : "",
        (unsigned long)(id->base + index), (unsigned long)tick);
    return n > 0 && (size_t)n < size ? n : 0;
}

static inline int link44_line(char *out, size_t size, const link44_id_t *id,
                              unsigned index, uint32_t tick, bool reply)
{
    return link44_format(NULL, out, size, id, index, tick, reply);
}

#if TMR_DRIVE_LINK_ENABLED
/* REST is offered only after coast. Confirm it on the next request.
 * DONE must be followed by the independent DISARM exchange. */
static inline bool air48_match(const char *action, const char *line, size_t len,
                               const link44_id_t *id, unsigned index, uint32_t tick, bool reply)
{
    char expected[LINK44_SIZE];
    int n = link44_format(action, expected, sizeof expected, id, index, tick, reply);
    return n > 0 && len == (size_t)n - 1U && !memcmp(line, expected, len);
}
#endif

static inline bool link44_hex(const char *p, uint32_t *out)
{
    uint32_t v = 0;
    for (unsigned i = 0; i < 8; ++i) {
        unsigned c = (unsigned char)p[i];
        if (c >= '0' && c <= '9') c -= '0';
        else if (c >= 'A' && c <= 'F') c = c - 'A' + 10U;
        else return false;
        v = (v << 4) | c;
    }
    *out = v;
    return true;
}

/* Both UART line parsers have already consumed LF. Compare all bytes, even NUL. */
static inline bool link44_match(const char *line, size_t len, const link44_id_t *id,
                                unsigned index, uint32_t tick, bool reply)
{
    char expected[LINK44_SIZE];
    int n = link44_line(expected, sizeof expected, id, index, tick, reply);
    return n > 0 && len == (size_t)n - 1U && !memcmp(line, expected, len);
}
#endif
