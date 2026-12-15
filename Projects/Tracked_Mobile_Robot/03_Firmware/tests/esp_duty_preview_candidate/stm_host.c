/* PC only. One process per run. The two directions have independent 8N1 queues. */
#include <stdlib.h>
extern void pc_launch(unsigned);
extern void pc_pump(uint64_t, const char *, size_t, const char *, int, int, int, int, int, bool, bool);
extern const char *pc_result(int);
extern const char *pc_reason(void);
extern unsigned pc_tel(void);
extern unsigned pc_gyro(void);
extern bool pc_complete(void);

typedef struct {
    char data[1024];
    unsigned length, offset, since, delay;
} lane_t;
static lane_t to_stm, to_esp;
static unsigned stop_sent, app_tx, seen_result, keep_count, selected_ms, start_sent;
static bool trace;
static unsigned chunk, hold_rx_until;
static unsigned length_ms(size_t n) { return (unsigned)((n*10000U+115199U)/115200U); }

static void enqueue(lane_t *q, const char *bytes, unsigned n, unsigned delay)
{
    assert(!q->length && n && n < sizeof q->data);
    memcpy(q->data,bytes,n);
    q->length=n; q->offset=0; q->since=step; q->delay=delay;
}

static unsigned available(lane_t *q)
{
    unsigned age=step-q->since;
    if (!q->length || age<=q->delay) return 0;
    unsigned ready=(age-q->delay)*115200U/10000U;
    if (ready>q->length) ready=q->length;
    return ready>q->offset ? ready-q->offset : 0U;
}

int pc_write(int port, const char *bytes, int n)
{
    assert(port==1 && n>0 && n<96 && strlen(bytes)==(unsigned)n);
    const bool stop = !strncmp(bytes,"\x18\nDISARM,",9);
    const bool select = !strncmp(bytes,"DUTY_SELECT,",12);
    const bool keep = !strncmp(bytes,"DUTY_KEEP,",10);
    if (trace) printf("%4u ESP  %s%s", step,*bytes==0x18?"<CAN><LF>":"",*bytes==0x18?(n==2?"\n":bytes+2):bytes);
    if (step>=selected_ms) {
        assert(!stop_sent);
        if (stop) stop_sent=step;
        if (keep) ++keep_count;
        if (!strncmp(bytes,"DUTY_START,",11)) {
            assert(!start_sent);
            start_sent=step;
        }
        if (!strncmp(bytes,"CMD,",4))
            assert(strstr(bytes,",vx_mmps=0,w_mradps=0,timeout_ms=300\n"));
        ++app_tx;
        assert(stop || select || keep || !strncmp(bytes,"ARM,",4) ||
               !strncmp(bytes,"DUTY_START,",11) || !strncmp(bytes,"CMD,",4));
        if (CASE("stop_write") && stop) return -1;
        if (CASE("short_start") && !strncmp(bytes,"DUTY_START",10)) {
            enqueue(&to_stm,bytes,11,0);
            return 11;
        }
        if (CASE("drop_stop") && stop) return n;
        if (CASE("no_keep") && keep) return n;
    }
    enqueue(&to_stm,bytes,(unsigned)n,0);
    return n;
}

static void replace_once(char *buf, const char *before, const char *after)
{
    char *at=strstr(buf,before);
    assert(at && strlen(buf)+strlen(after)<sizeof uart);
    memmove(at+strlen(after),at+strlen(before),strlen(at+strlen(before))+1);
    memcpy(at,after,strlen(after));
}

/* Inject at the wire boundary. Never change STM state to manufacture success. */
static void transmit_reply(void)
{
    unsigned n=strlen(uart), delay=0;
    assert(n && n<512 && uart[n-1]=='\n');
    const bool tel=!strncmp(uart,"TEL,",4);
    const bool gyro=!strncmp(uart,"IMU_GYRO,",9);
    const bool ack=!strncmp(uart,"ACK,",4);
    const bool result=!strncmp(uart,"DUTY_PREVIEW,",13);
    if (result) ++seen_result;
    if (trace && !gyro && (!tel || (step>=selected_ms && !pc_complete())))
        printf("%4u STM  %s",step,uart);
    if (step>=selected_ms) {
        if (ack && strstr(uart,"type=DUTY_SELECT,")) {
            if (CASE("select_lost")) uart[0]=0;
            if (CASE("select_type")) replace_once(uart,"DUTY_SELECT","ARM");
            if (CASE("legacy_err")) strcpy(uart,"ERR,seq=0,type=UNKNOWN,code=BAD_TYPE,t_ms=1853\n");
            if (CASE("select_seq")) replace_once(uart,"seq=72","seq=73");
            if (CASE("select_duplicate")) {
                char copy[128]; strcpy(copy,uart); strcat(uart,copy);
            }
            if (CASE("select_delay")) hold_rx_until=step+155;
            if (CASE("ack_149")) hold_rx_until=selected_ms+149;
            if (CASE("ack_150")) hold_rx_until=selected_ms+150;
            if (CASE("select_tx_stall")) delay=155;
        }
        if (ack && strstr(uart,"type=ARM,")) {
            if (CASE("arm_lost")) uart[0]=0;
            if (CASE("arm_corrupt")) replace_once(uart,"type=ARM","type=ARM,seq=73");
        }
        if (ack && strstr(uart,"type=CMD,") && CASE("zero_lost")) uart[0]=0;
        if (ack && strstr(uart,"type=DUTY_START,") && CASE("start_lost")) uart[0]=0;
        if (ack && strstr(uart,"type=DUTY_KEEP,")) {
            if (CASE("keep_lost")) uart[0]=0;
            if (CASE("keep_replay")) replace_once(uart,"seq=76","seq=75");
        }
        if (CASE("tel_lost") && tel && start_sent && !stop_sent) uart[0]=0;
        if (tel && !start_sent && !stop_sent && strstr(uart,"last_seq=74,")) {
            if (CASE("sample_lost")) uart[0]=0;
            if (CASE("sample_arm")) replace_once(uart,"encoder_arm_seq=73","encoder_arm_seq=72");
            if (CASE("sample_old")) replace_once(uart,"encoder_t_ms=1900","encoder_t_ms=1850");
            if (CASE("sample_nonzero")) replace_once(uart,"left_pwm=0","left_pwm=1");
            if (CASE("sample_invalid")) replace_once(uart,"encoder_valid=1","encoder_valid=0");
        }
        if (tel && strstr(uart,"encoder_valid=0") && strstr(uart,"last_seq=73,") &&
            CASE("transient_pwm")) replace_once(uart,"right_pwm=0","right_pwm=1");
        if (tel && keep_count && !stop_sent) {
            if (CASE("false_pwm")) replace_once(uart,"left_pwm=0","left_pwm=1");
            if (CASE("count_error")) replace_once(uart,"err=0","err=1");
            if (CASE("clock_restart")) replace_once(uart,"TEL,t_ms=2","TEL,t_ms=0");
            if (CASE("invalid_tel")) replace_once(uart,"left_pwm=","wrong=");
        }
        if (result) {
            if (CASE("bad_arm")) replace_once(uart,"arm=73","arm=72");
            if (CASE("bad_seq")) replace_once(uart,"seq=77","seq=76");
            if (CASE("bad_value")) replace_once(uart,"proposed=70","proposed=-70");
            if (CASE("duplicate_result")) {
                char copy[128]; strcpy(copy,uart); strcat(uart,copy);
            }
            if (CASE("repeat_field")) replace_once(uart,"arm=73","arm=73,arm=73");
            if (CASE("wrong_tick")) replace_once(uart,"t_ms=2330","t_ms=2328");
            if (CASE("noncanonical")) replace_once(uart,"t_ms=","t_ms=0");
            if (CASE("overflow")) replace_once(uart,"t_ms=","t_ms=4294967296");
            if (CASE("result_lost")) uart[0]=0;
            if (CASE("result_delay")) hold_rx_until=step+165;
            if (CASE("result_tx_stall")) delay=165;
            if (CASE("crlf")) replace_once(uart,"\n","\r\n");
            if (CASE("overlong")) {memset(uart,'Z',520); strcpy(uart+520,"\n");}
            if (CASE("nul")) {
                uart[6]=0;
                enqueue(&to_esp,uart,n,0);
                uart[0]=0;
                return;
            }
        }
        if (stop_sent && ack && strstr(uart,"type=DISARM,")) {
            if (CASE("stop_ack_lost")) uart[0]=0;
            if (CASE("stop_ack_seq")) replace_once(uart,"seq=78","seq=77");
        }
        if (stop_sent && tel) {
            if (CASE("stop_tel_lost")) uart[0]=0;
            if (CASE("stop_tel_seq")) replace_once(uart,"last_seq=78","last_seq=77");
            if (CASE("stop_tel_old")) {
                char *at=strstr(uart,"encoder_t_ms=");
                assert(at);
                memcpy(at+strlen("encoder_t_ms="),"2300",4);
            }
        }
    }
    if (*uart) enqueue(&to_esp,uart,strlen(uart),delay);
    uart[0]=0;
}

int main(int argc, char **argv)
{
    assert(argc==11);
    scenario=argv[1];
    int mode=atoi(argv[2]), dir=atoi(argv[3]), lo=atoi(argv[4]), hi=atoi(argv[5]), inc=atoi(argv[6]);
    selected_ms=(unsigned)atoi(argv[7]);
    chunk=(unsigned)atoi(argv[8]);
    const char *expected=argv[9];
    trace=atoi(argv[10])!=0;
    assert(chunk && chunk<=64);
    ms=CASE("tick_wrap") ? UINT32_MAX-1100U : 1000U;
    #include "start.inc"
    running=1;
    unsigned offset = CASE("esp_wrap") ? UINT32_MAX-1000U : 0;
    pc_launch(offset);
    unsigned done=0, finished=0;
    char pending[1024];
    unsigned count=0;
    for (step=0;step<2200; ++step,++ms) {
        progress();
        if (huart1.busy && step==done) {
            huart1.busy=0;
            HAL_UART_TxCpltCallback(&huart1);
        }
        unsigned take=available(&to_stm);
        while (take--) {
            *rx=(uint8_t)to_stm.data[to_stm.offset++];
            HAL_UART_RxCpltCallback(&huart1);
        }
        if (to_stm.offset==to_stm.length) to_stm.length=0;
        take=available(&to_esp);
        if (take) {
            assert(count+take<sizeof pending);
            memcpy(pending+count,to_esp.data+to_esp.offset,take);
            count+=take; to_esp.offset+=take;
            if (to_esp.offset==to_esp.length) to_esp.length=0;
        }
        if (step==selected_ms+200U) {
            if (CASE("estop")) estop=1;
            if (CASE("encoder")) --htim3.counter;
            if (CASE("ordinary")) feed("CMD,seq=99,vx_mmps=100,w_mradps=0,timeout_ms=300\n");
            if (CASE("reset_rx")) uart_mvp_on_uart_error(&huart1);
            if (CASE("stop_local")) feed("\x18\nDISARM,seq=99\n");
        }
        bool held=!(CASE("release") && step>=selected_ms+210U);
        bool select=step==selected_ms && !CASE("no_selection");
        if (step==500 && CASE("early")) select=true;
        if (CASE("early") && step==selected_ms) select=false;
        bool run = !CASE("paused") || step<selected_ms+95U || step>selected_ms+305U;
        if (CASE("poll20") && step%20U && count<64U && !select) run=false;
        if (run) {
            unsigned bytes=step < hold_rx_until ? 0 : (count>chunk ? chunk : count);
            pc_pump((uint64_t)offset+step,pending,bytes,scenario,mode,dir,lo,hi,inc,select,held);
            if (pc_complete() && !finished) {
                finished=step;
                if (trace) printf("%4u ESP  terminal state reached\n",step);
            }
            memmove(pending,pending+bytes,count-bytes);
            count-=bytes;
        }
        #include "step.inc"
        if (*uart) {
            assert(huart1.busy && !to_esp.length);
            done=step+length_ms(strlen(uart));
            transmit_reply();
            if (to_esp.length && length_ms(to_esp.length)+to_esp.delay>done-step)
                done=step+length_ms(to_esp.length)+to_esp.delay;
        }
        assert(!motor_timer && !motor_left_duty_permille && !motor_right_duty_permille);
        assert(!s_vx_mmps && !s_w_mradps && !s_distance_mm);
    }
    const char *outcome=pc_result(preview_first_permille);
    printf("%-20s %-11s reason=%-17s writes=%u keeps=%u result=%u first=%d TEL=%u PWM=0/0\n",
           scenario,outcome,pc_reason(),app_tx,keep_count,seen_result,preview_first_permille,pc_tel());
    fflush(stdout);
    assert(!strcmp(expected,outcome));
    assert(pc_tel()>0 && pc_gyro());
    assert(s_state!=ROBOT_ARMED && seen_result<=1);
    if (!strcmp(expected,"PASS")) assert(keep_count==2 && app_tx==7 && seen_result==1 && stop_sent);
    if (!strcmp(expected,"IDLE")) assert(!app_tx && !stop_sent && !seen_result);
    else assert(stop_sent && finished>0);
    if (CASE("ack_150")) assert(app_tx==2 && !s_encoder_arm_valid);
    if (CASE("tel_lost")) assert(!strcmp(pc_reason(),"stale_tel"));
    if (CASE("select_lost") || CASE("select_type") || CASE("select_seq")) assert(app_tx==2);
    if (CASE("legacy_err")) assert(app_tx==2 && !s_encoder_arm_valid);
    if (!strncmp(scenario,"sample_",7) || CASE("transient_pwm"))
        assert(!start_sent && !seen_result);
    if (CASE("select_tx_stall") || CASE("result_tx_stall")) assert(s_tx_fault);
    if (CASE("select_delay") || CASE("result_delay")) assert(!s_tx_fault);
    return 0;
}
