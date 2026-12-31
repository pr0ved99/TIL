#ifndef TMR_TRACK_CONTROL_CONFIG_H
#define TMR_TRACK_CONTROL_CONFIG_H
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <stdio.h>
#include "motor_limits.h"

/* T and V retain decimal fields. W carries packed PI options in bytes 4..27.
 * The 38-byte length, mutable target pair and CRC position stay fixed. */
enum { TRK_PREFIX = 28, TRK_BODY = 34, TRK_LEN = 38, TRK_MAX = 900,
       TRK_AUTO = 1023 };
_Static_assert(MOTOR_OUTPUT_MAX_DUTY_PERMILLE == TRK_MAX, "TRK183 cap");
typedef struct {
    char text[TRK_LEN + 1];
    char mode;
    int sign[2];
    unsigned launch[2], boost_ms, cap[2], kp, ki, seconds, goal[2];
    unsigned ff_pm[2], axis_kp[2], axis_ki[2], i_minus_pm, i_plus_pm;
} track_control_plan_t;

static inline unsigned trk_crc(const char *s, unsigned n)
{
    unsigned v = 0xffff;
    for (unsigned i = 0; i < n; ++i) {
        v ^= (unsigned char)s[i] << 8;
        for (unsigned b = 0; b < 8; ++b)
            v = ((v << 1) ^ ((v & 0x8000) ? 0x1021 : 0)) & 0xffff;
    }
    return v;
}

static inline unsigned trk_num(const char *p)
{
    return 100U*(p[0]-'0') + 10U*(p[1]-'0') + (p[2]-'0');
}

/* Each group has at most 30 bits. Reject every non-alphabet byte. */
static inline bool trk_pi_fields(const char *s, track_control_plan_t *t)
{
    static const char alphabet[] =
        "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_";
    const unsigned widths[] = {5,3,5,3,2,2,3};
    unsigned group[7]={0};
    unsigned pos=5;
    for (unsigned g=0; g<7; ++g) {
        for (unsigned j=0; j<widths[g]; ++j) {
            const char c=s[pos++];
            const char *p=strchr(alphabet,c);
            if (!c || !p) return false;
            group[g]=(group[g]<<6) | (unsigned)(p-alphabet);
        }
    }
    for (unsigned i=0; i<2; ++i) {
        const unsigned drive=group[2*i], gains=group[2*i+1];
        t->launch[i]=drive>>20;
        t->cap[i]=(drive>>10)&1023U;
        t->ff_pm[i]=drive&1023U;
        t->axis_kp[i]=gains>>9;
        t->axis_ki[i]=gains&511U;
        if (t->axis_kp[i]>300 || t->axis_ki[i]>500 ||
            (t->ff_pm[i]!=TRK_AUTO && t->ff_pm[i]>t->cap[i]) ||
            (s[3+i]=='X' && (drive || gains))) return false;
    }
    t->i_minus_pm=group[4];
    t->i_plus_pm=group[5];
    t->boost_ms=group[6]>>6;
    t->seconds=group[6]&63U;
    return (group[4]==TRK_AUTO && group[5]==TRK_AUTO) ||
           (group[4]<=TRK_MAX && group[5]<=TRK_MAX);
}

static inline bool trk_decode(const char *s, size_t n, track_control_plan_t *out)
{
    if (n!=TRK_LEN || (s[1]!='A' && s[1]!='G') ||
        (s[2]!='U' && s[2]!='P' && s[2]!='I')) return false;
    const bool custom=s[0]=='W', scaled=custom || s[0]=='V';
    if ((!scaled && s[0]!='T') || (scaled && s[2]=='U') || (custom && s[2]!='I'))
        return false;
    for (unsigned i=custom ? TRK_PREFIX : 5U; i<TRK_BODY; ++i)
        if (s[i]<'0' || s[i]>'9') return false;
    char crc[5];
    snprintf(crc, sizeof crc, "%04X", trk_crc(s, TRK_BODY));
    if (memcmp(s+TRK_BODY, crc, 4)) return false;
    track_control_plan_t t = {.mode=s[2]};
    if (custom) {
        if (!trk_pi_fields(s, &t)) return false;
    } else {
        t.boost_ms=trk_num(s+11);
        t.kp=trk_num(s+20);
        t.ki=trk_num(s+23);
        t.seconds=10U*(s[26]-'0')+(s[27]-'0');
        for (unsigned i=0; i<2; ++i) {
            t.launch[i]=trk_num(s+5+i*3);
            t.cap[i]=trk_num(s+14+i*3);
        }
    }
    if (t.seconds > 60 || t.boost_ms > 500 || t.kp > 300 || t.ki > 500 ||
        (t.mode != 'I' && t.ki) || (t.mode == 'U' && t.kp) ||
        (t.mode != 'U' && t.boost_ms < 100)) return false;
    for (unsigned i=0; i<2; ++i) {
        char d=s[3+i];
        if (d!='X' && d!='F' && d!='R') return false;
        t.sign[i] = d=='X' ? 0 : d=='F' ? 1 : -1;
        t.goal[i]=trk_num(s+28+i*3);
        if (!t.sign[i]) {
            if (t.launch[i] || t.goal[i] || t.cap[i]) return false;
            continue;
        }
        if (!t.cap[i] || t.cap[i]>TRK_MAX || t.launch[i]>TRK_MAX ||
            (!!t.boost_ms != !!t.launch[i])) return false;
        if (t.mode=='U') {
            if (t.goal[i]>t.cap[i]) return false;
        } else if (scaled) {
            /* V carries 10 CPS per unit. All callers use actual CPS. */
            if (t.goal[i]<10U || t.goal[i]>800U) return false;
            t.goal[i]*=10U;
        } else if (t.goal[i]!=300 && t.goal[i]!=400 && t.goal[i]!=500) return false;
    }
    if (!t.goal[0] && !t.goal[1]) return false;
    memcpy(t.text, s, n);
    *out = t;
    return true;
}

/* A disabled channel is encoded X. Zero is also allowed as a live PWM
 * target, but never as an initial target with a nonzero launch. */
static inline bool trk_start_valid(const track_control_plan_t *p)
{
    return !p->boost_ms || ((!p->sign[0] || p->goal[0]) && (!p->sign[1] || p->goal[1]));
}

static inline void trk_tag(const track_control_plan_t *t, char tag[15])
{
    const char version = t->text[0]=='W' ? '3' : t->text[0]=='V' ? '2' : '1';
    snprintf(tag,15,"T183%.4sV%c%.4s",t->text+1,version,t->text+TRK_BODY);
}

static inline bool trk_tag_valid(const char *tag)
{
    return strlen(tag)==14 && !memcmp(tag,"T183",4) &&
        (tag[4]=='A'||tag[4]=='G') && (tag[5]=='U'||tag[5]=='P'||tag[5]=='I') &&
        (tag[6]=='F'||tag[6]=='R'||tag[6]=='X') && (tag[7]=='F'||tag[7]=='R'||tag[7]=='X') &&
        (tag[6]!='X'||tag[7]!='X') &&
        (!memcmp(tag+8,"V1",2) || (tag[5]!='U' && !memcmp(tag+8,"V2",2)) ||
        (tag[5]=='I' && !memcmp(tag+8,"V3",2))) &&
        strspn(tag+10,"0123456789ABCDEF")==4;
}

static inline bool trk_change_ok(const track_control_plan_t *a, const track_control_plan_t *b)
{
    if (memcmp(a->text,b->text,TRK_PREFIX)) return false;
    for (unsigned i=0;i<2;++i) {
        const int delta=(int)b->goal[i]-(int)a->goal[i];
        int magnitude=delta<0?-delta:delta;
        if (a->mode=='U' ? (magnitude!=0 && magnitude!=1 && magnitude!=5 &&
                             magnitude!=10 && magnitude!=50) :
            (magnitude!=0 && magnitude!=10 && magnitude!=50 &&  magnitude!=100)) return false;
    }
    return true;
}
#endif
