/* TX1 runs inside the guarded UART task. Only air48_start may apply PWM. */
static struct {
    track183_plan_t plan;
    bool configured, tracking;
    int integral[2];
} trk;

static unsigned trk_abs(int x) { return (unsigned)(x<0 ? -x : x); }

static bool trk_output_matches(int left, int right)
{
    motor_output_applied_t out = motor_output_get_applied();
    return out.left_signed_permille == left && out.right_signed_permille == right &&
           air48_pwm(trk_abs(left), trk_abs(right));
}

/* The SEL tag encodes both directions before ZERO. Keep those DIR pins
 * unchanged through live zero crossings so the other track never drops. */
static HAL_StatusTypeDef trk_write(int l, int r)
{
    return motor_output_set_raw(trk_abs(l),dry44.id.tag[6]=='R' ? GPIO_PIN_SET : GPIO_PIN_RESET,
                                trk_abs(r),dry44.id.tag[7]=='F' ? GPIO_PIN_SET : GPIO_PIN_RESET);
}

/* KEEP includes the full configuration. Match its session and validate both
 * axes before accepting either. No queued relative steps, no hot reversal. */
static bool trk_keep(const char *line, size_t len, unsigned index)
{
    track183_plan_t p;
    if (len < TRK_LEN || !trk_decode(line, TRK_LEN, &p) ||
        !air48_match(p.text,line,len,&dry44.id,index,dry44.stamp,false)) return false;
    if (!trk.configured) {
        char tag[15];
        trk_tag(&p,tag);
        if (!trk_start_valid(&p) || air48.phase!=A48_REST || strcmp(tag,dry44.id.tag)) return false;
        trk.configured=true;
    } else if (strcmp(p.text,trk.plan.text)) {
        if (air48.phase!=A48_RUN || !trk.tracking || g179.pending ||
            !trk_change_ok(&trk.plan,&p)) return false;
    }
    trk.plan=p;
    return true;
}

static int trk_initial(unsigned i)
{
    const track183_plan_t *p=&trk.plan;
    return p->sign[i]*(int)(p->boost_ms ? p->launch[i] : p->goal[i]);
}

static bool dv_queue_pi(uint32_t now, uint32_t dt);
static const char *trk_speed_pair(int next[2], uint32_t dt);

/* TRK183 only. Retain the original three calibration points.
 * No high-speed feedforward data: hold the 500 CPS baseline above it. */
static int trk_base_milli(unsigned goal)
{
    if (goal >= 500U) return ground_base_milli(500);
    const int lo = goal < 300U ? 0 : (goal < 400U ? 300 : 400);
    const int hi = lo ? lo + 100 : 300;
    const int a = lo ? ground_base_milli(lo) : 0;
    const int b = ground_base_milli(hi);
    return a + ((b-a)*((int)goal-lo) + (hi-lo)/2)/(hi-lo);
}

/* Form the PI sum in 64 bits. Narrow only after the limits apply. */
static int trk_regulate(unsigned i, int cps, unsigned dt)
{
    const track183_plan_t *p=&trk.plan;
    const bool custom=p->text[0]=='W';
    const int64_t err=(int64_t)p->goal[i]-cps;
    const int ff=custom && p->ff_pm[i]!=TRK_AUTO
        ? (int)p->ff_pm[i]*1000 : trk_base_milli(p->goal[i]);
    const unsigned kp=custom ? p->axis_kp[i] : p->kp;
    const unsigned ki=custom ? p->axis_ki[i] : p->ki;
    const int64_t cap=(int64_t)p->cap[i]*1000000;
    const int64_t base=(ff+kp*err)*1000;
    if (p->mode=='I') {
        int64_t sum=trk.integral[i]+ki*err*dt;
        const bool limits=custom && p->i_minus_pm!=TRK_AUTO;
        const int high=limits ? (int)p->i_plus_pm*1000000 :
            (p->goal[i]==400 ? 12000000 : 10000000);
        const int low=limits ? -(int)p->i_minus_pm*1000000 : -10000000;
        if (sum>high) sum=high;
        if (sum<low) sum=low;
        if (!((err>0 && base+sum>=cap) || (err<0 && base+sum<500000)))
            trk.integral[i]=(int)sum;
    }
    const int64_t command=base+trk.integral[i];
    if (command<500000) return 0;
    if (command>=cap) return (int)p->cap[i];
    return (int)((command+500000)/1000000);
}

static const char *trk_update(uint32_t now, bool window, uint32_t dt)
{
    const track183_plan_t *p=&trk.plan;
    const uint32_t age=now-air48.on;
    if (p->seconds && age>=1000U*p->seconds) return "time";
    if (g179.pending) {
        if (now-g179.pending_ms>=20U) return "apply_late";
        return NULL;
    }
    if (age<p->boost_ms) return NULL;
    int next[2]={0,0};
    bool ready=true;
    if (p->mode=='U') {
        for (unsigned i=0;i<2;++i) next[i]=p->sign[i]*(int)p->goal[i];
    } else if (!window || age<dt) {
        /* Never integrate a partial window. The steady-state cap applies
         * from the end of boost even when the next window is not due yet. */
        if (trk.tracking) return NULL;
        if (age>=p->boost_ms+120U) return "speed_age";
        for (unsigned i=0;i<2;++i) {
            unsigned pm=p->cap[i]<p->launch[i] ? p->cap[i] : p->launch[i];
            next[i]=p->sign[i]*(int)pm;
        }
        ready=false;
    } else {
        for (unsigned i=0;i<2;++i) {
            if (!p->sign[i]) continue;
            int cps=(i ? s_right_cps : s_left_cps)*p->sign[i];
            if (cps<=0) return "feedback";
        }
        if (dv_queue_pi(now,dt)) return NULL;
        const char *why=trk_speed_pair(next,dt);
        if (why) return why;
    }
    trk.tracking=ready;
    for (unsigned i=0;i<2;++i) {
        g179.axis[i].next=next[i];
        if (next[i]!=g179.axis[i].applied) g179.pending=true;
    }
    if (g179.pending) g179.pending_ms=now;
    return NULL;
}

/* g179_observe validates both speeds and their window before either path. */
static const char *trk_speed_pair(int next[2], uint32_t dt)
{
    for (unsigned i=0;i<2;++i) {
        const int sign=trk.plan.sign[i];
        if (!sign) { next[i]=0; continue; }
        const int cps=(i ? s_right_cps : s_left_cps)*sign;
        const int pm=trk_regulate(i,cps,dt);
        if (!pm) return "pi_low";
        next[i]=sign*pm;
    }
    return NULL;
}

static bool trk_write_ok(int left, int right)
{
    const int pm[]={left,right};
    if (!trk.configured || (!left && !right)) return false;
    for (unsigned i=0;i<2;++i) {
        if (pm[i] && pm[i]*trk.plan.sign[i]<=0) return false;
        if (trk_abs(pm[i])>(trk.tracking ? trk.plan.cap[i] :
                trk.plan.boost_ms ? trk.plan.launch[i] : trk.plan.cap[i])) return false;
    }
    return true;
}

static int trk_log(char *dst, unsigned size)
{
    return snprintf(dst,size,
        "TRK183,base=%lu,phase=%u,on=%lu,off=%lu,end=%lu,reason=%s,"
        "changes=%u,l=%d,r=%d,dl=%ld,dr=%ld\r\n",
        (unsigned long)dry44.id.base,air48.end_phase,(unsigned long)air48.on,
        (unsigned long)air48.off,(unsigned long)air48.end_ms,air48.reason,
        g179.updates,g179.axis[0].applied,g179.axis[1].applied,
        (long)g179.axis[0].progress,-(long)g179.axis[1].progress);
}
