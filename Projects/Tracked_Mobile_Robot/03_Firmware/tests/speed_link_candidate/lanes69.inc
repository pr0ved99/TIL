/* Simulation only. Corrupt bytes at the wire boundaries, never the peer's
 * internal verdict. The original fixture handles 115200 baud timing. */
static unsigned first_on;
static bool dropped;
static void mutate(char *buf, const char *before, const char *after)
{
    char *p=strstr(buf,before);
    assert(p && strlen(buf)+strlen(after)<512);
    memmove(p+strlen(after),p+strlen(before),strlen(p+strlen(before))+1);
    memcpy(p,after,strlen(after));
}

int pc_write(int port, const char *bytes, int n)
{
    assert(port==1 && n>0 && n<96 && strlen(bytes)==(unsigned)n);
    const bool stop = !strncmp(bytes,"\x18\nDISARM,",9);
    char body[512];
    strcpy(body, bytes);
    if (step>=selected_ms) {
        assert(!stop_sent);
        if (stop) stop_sent = step;
        if (strstr(body,"DUTY_START,")) {
            assert(!start_sent);
            start_sent=step;
            if (CASE("different_start")) mutate(body,"P,320,","P,300,");
            if (CASE("plain_start")) mutate(body,"P,320,","");
            if (CASE("direction")) mutate(body,",dir=F,",",dir=R,");
            if (CASE("left")) mutate(body,"DUTY_START,","DUTY_LEFT,");
            if (CASE("level")) mutate(body,"hi=70,","hi=71,");
            if (CASE("start_arm")) mutate(body,"arm=73","arm=74");
        }
        if (strstr(body,"DUTY_LIFTED,")) {
            if (CASE("select_goal")) mutate(body,"P,320,","P,300,");
            if (CASE("strip_select")) mutate(body,"P,320,","");
        }
        if (strstr(body,"DUTY_KEEP,")) {
            ++keep_count;
            if (step > 1800 && CASE("no_keep")) return n;
            if (step > 1800 && CASE("plain_keep")) mutate(body,"P,320,","");
            if (step > 1800 && CASE("keep_goal")) mutate(body,"P,320,","P,300,");
        }
        if (!strncmp(bytes,"CMD,",4))
            assert(strstr(bytes,",vx_mmps=0,w_mradps=0,timeout_ms=300\n"));
        ++app_tx;
        printf("TX %u %s",step,stop ? body+2 : body);
    }
    enqueue(&to_stm,body,strlen(body),0);
    return n;
}

static void transmit_reply(void)
{
    assert(*uart && strlen(uart)<512);
    bool drive=strstr(uart,"DRIVE,")!=NULL;
    bool result=strstr(uart,"DUTY_RESULT,")!=NULL;
    if (result) ++seen_result;
    if (step>=selected_ms) {
        if (strstr(uart,"type=DUTY_START,")) {
            if (CASE("start_ack_goal")) mutate(uart,"P,320,","P,300,");
            if (CASE("start_ack_plain")) mutate(uart,"P,320,0,","");
        }
        if (drive && !dropped) {
            if (CASE("drop_report")) uart[0]=0;
            if (CASE("repeat_report")) {
                char tmp[180];
                assert(strlen(uart)<sizeof tmp);
                strcpy(tmp,uart);
                strcat(uart,tmp);
            }
            if (CASE("report_goal")) mutate(uart,"P,320,","P,300,");
            if (CASE("report_sequence")) mutate(uart,"P,320,1,","P,320,2,");
            if (CASE("report_arm")) mutate(uart,"arm=73","arm=72");
            if (CASE("report_sign")) mutate(uart,"lp=72","lp=-72");
            if (CASE("report_cap")) mutate(uart,"rp=70","rp=101");
            if (CASE("report_mismatch")) mutate(uart,"rp=70","rp=71");
            if (CASE("report_cps")) mutate(uart,"rc=320","rc=321");
            if (CASE("report_duplicate")) mutate(uart,"rp=70","rp=70,rp=70");
            if (CASE("report_tick")) mutate(uart,"t_ms=","t_ms=0");
            if (!CASE("tel_mismatch")) dropped=true;
        }
        if (drive && CASE("drop_last") && reports69==7U) uart[0]=0;
        if (strstr(uart,"TEL,") && first_on && step>first_on+400 && !stop_sent &&
            !dropped && CASE("tel_mismatch")) {
            mutate(uart,"left_pwm=72","left_pwm=71");
            dropped=true;
        }
        if (!strncmp(uart,"TEL,",4) && !stop_sent && first_on &&
            ((CASE("missing_tel") && reports69==2) ||
             (CASE("missing_last_tel") && reports69==7))) uart[0]=0;
        if (result) {
            if (CASE("result_goal")) mutate(uart,"P,320,","P,300,");
            if (CASE("result_arm")) mutate(uart,"arm=73","arm=74");
            if (CASE("result_lost")) uart[0]=0;
        }
        if (stop_sent && strstr(uart,"type=DISARM,") && CASE("stop_ack_lost")) uart[0]=0;
        if (stop_sent && !strncmp(uart,"TEL,",4) && CASE("stop_tel_lost")) uart[0]=0;
        if (*uart && strncmp(uart,"IMU_",4)) printf("RX %u %s",step,uart);
    }
    if (*uart) enqueue(&to_esp,uart,strlen(uart),0);
    uart[0]=0;
}
