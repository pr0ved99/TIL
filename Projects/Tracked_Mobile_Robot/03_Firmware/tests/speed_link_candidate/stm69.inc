#include "wire69.h"

/* Retain the tag long enough to serialize the terminal line after preview_close.
 * A newly accepted SELECT always replaces it, including ordinary duty mode. */
static int tag69;
static unsigned reports69;

static void reply69(const char *fmt, ...)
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
    if (tag69) uart_sendf("P,%d,%u,%s", tag69, reports69, text);
    else uart_sendf("%s", text);
}

static void ack69(uint32_t seq, const char *type)
{
    if (!tag69 || !strcmp(type, "CMD")) send_ack(seq, type);
    else reply69("ACK,seq=%lu,type=%s,t_ms=%lu\n",
                (unsigned long)seq, type, (unsigned long)HAL_GetTick());
}

/* Called once after the actual signed output has been applied and checked.
 * Increment even when two successive corrections happen to be identical. */
static void report69(uint32_t now)
{
    if (!speed.tracking || speed.loop.result.status != P67_COMPUTED) return;
    motor_output_applied_t a = motor_output_get_applied();
    ++reports69;
    reply69("DRIVE,arm=%lu,lc=%ld,rc=%ld,lp=%d,rp=%d,t_ms=%lu\n",
            (unsigned long)preview.arm, (long)s_left_cps, (long)s_right_cps,
            a.left_signed_permille, a.right_signed_permille, (unsigned long)now);
}
