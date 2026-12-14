/* Host-only stdin fixture. Both UART endpoints use in-memory byte buffers. */
#include <stdint.h>
#include <stdlib.h>
static unsigned mock_delay;
#include "mock.inc"
#include "wifi_control_executor.h"
#include "disarm.inc"

static wifi_control_executor_t esp;
static wifi_control_ticket_pool_t pool;
static wifi_control_request_t previous;
static wifi_control_ticket_t spent;
static unsigned seq, last_id, last_cmd, tel_count;
static int uart_cut;
enum { BOOT=42, SESSION=7 };

HAL_StatusTypeDef HAL_UART_Transmit_IT(UART_HandleTypeDef *u, uint8_t *p, uint16_t n) {
    HAL_StatusTypeDef v=HAL_UART_Transmit(u,p,n,0);
    uart_mvp_on_tx_complete(u);
    return v;
}

static void step(void) {
    host_tx_len=0;
    host_tx[0]=0;
    for (int i=0;i<4;i++) uart_mvp_process();
    assert(!s_tx_fault);
    const char *line=strstr(host_tx,"TEL,");
    if (line && !uart_cut) {
        wifi_control_tel_t t={0};
        char state[24];
        assert(sscanf(line,"TEL,t_ms=%u,state=%23[^,],reason=%*[^,],command_age_ms=%u,last_seq=%u,"
                           "vx_mmps=%d,w_mradps=%d,left_pwm=%d,right_pwm=%d,",
                      &t.t_ms,state,&t.command_age_ms,&t.last_seq,&t.vx_mmps,&t.w_mradps,
                      &t.left_pwm,&t.right_pwm)==8);
        t.state=!strcmp(state,"ARMED") ? WIFI_CONTROL_STM_ARMED :
                !strcmp(state,"DISARMED") ? WIFI_CONTROL_STM_DISARMED : WIFI_CONTROL_STM_FAULT;
        wifi_control_executor_tel(&esp,&t,host_ms);
        ++tel_count;
    }
}

static void report(const char *cause) {
    motor_output_applied_t a=motor_output_get_applied();
    assert(host_timer.compare[0]==(unsigned)abs(a.left_signed_permille));
    assert(host_timer.compare[1]==(unsigned)abs(a.right_signed_permille));
    printf("%u,%s,%u,%s,%s,%d,%d,%d,%d,%u,%u,%u\n", host_ms,cause,seq,
           state_name(s_state),reason_name(s_reason),s_vx_mmps,s_w_mradps,
           a.left_signed_permille,a.right_signed_permille,esp.state.phase,tel_count,mock_delay);
}

static void transmit(const char *cause) {
    wifi_control_tx_t tx;
    if(wifi_control_executor_needs_invalidation(&esp))
        wifi_control_executor_inputs_cleared(&esp);
    assert(wifi_control_executor_take_tx(&esp,++seq,host_ms,&tx));
    assert(wifi_control_executor_tx_complete(&esp,(int)tx.length,host_ms));
    const char *kind=tx.op==WIFI_CONTROL_OP_CMD ? "CMD" :
                     tx.op==WIFI_CONTROL_OP_ARM ? "ARM" : "DISARM";
    if (tx.op==WIFI_CONTROL_OP_DISARM)
        assert(!strncmp(tx.bytes,WIFI_CONTROL_UART_CANCEL "DISARM,",9));
    if (tx.op==WIFI_CONTROL_OP_CMD) {
        assert(strstr(tx.bytes,",timeout_ms=300\n") && !strstr(tx.bytes,"distance_mm"));
    }
    if (uart_cut) {
        assert(tx.op==WIFI_CONTROL_OP_DISARM);
        report("DISARM_LOST");
        return;
    }
    for(size_t i=0;i<tx.length;i++){
        *host_rx=(uint8_t)tx.bytes[i];
        uart_mvp_on_rx_complete(&host_uart);
    }
    step();
    unsigned reply_seq,stamp;
    char type[12];
    const char *ack=strstr(host_tx,"ACK,");
    if(!ack) fprintf(stderr,"t=%u missing ACK for %s, got %s\n",host_ms,kind,host_tx);
    assert(ack && sscanf(ack,"ACK,seq=%u,type=%11[^,],t_ms=%u",&reply_seq,type,&stamp)==3);
    assert(reply_seq==seq && !strcmp(type,kind));
    assert(wifi_control_executor_reply(&esp,tx.op,reply_seq,true,stamp,host_ms));
    if(tx.op!=WIFI_CONTROL_OP_DISARM){
        wifi_control_executor_result_t result;
        assert(wifi_control_executor_take_result(&esp,&result) && !strcmp(result.status,"OK"));
    }
    report(cause);
}

static void advance(unsigned target){
    assert(target>=host_ms && target<60000);
    while(host_ms<target){
        ++host_ms;
        int was_armed=s_state==ROBOT_ARMED;
        step();
        if(was_armed && s_state==ROBOT_DISARMED) report("STM_TIMEOUT");
        wifi_control_executor_poll(&esp,true,host_ms);
        if(esp.state.phase==WIFI_CONTROL_STOPPING && esp.state.need_disarm){
            /* The ESP tests TEL freshness first when both thresholds coincide. */
            int stale=host_ms-esp.state.tel_received_ms>=WIFI_CONTROL_TEL_MS;
            assert(esp.state.reason==(stale ? WIFI_CONTROL_REASON_TEL_STALE :
                                      WIFI_CONTROL_REASON_SOURCE_TIMEOUT));
            if (stale) report("ESP_TEL_STALE");
            transmit("ESP_TIMEOUT");
        }
    }
}

static void request(const char *line) {
    wifi_command_request_t stop;
    if(wifi_command_parse(line,strlen(line),&stop)){
        assert(stop.type==WIFI_COMMAND_DISARM && stop.expected_boot_id==BOOT && stop.request_id>last_id);
        last_id=stop.request_id;
        wifi_control_executor_stop(&esp,WIFI_CONTROL_REASON_MANUAL_STOP,host_ms);
        transmit("DISARM");
        return;
    }
    wifi_control_request_t r;
    assert(wifi_control_parse(line,strlen(line),&r)==WIFI_CONTROL_PARSE_OK);
    assert(r.expected_boot_id==BOOT && r.request_id>last_id && !r.distance_mm);
    r.ws_session_id=SESSION;
    if(r.type==WIFI_CONTROL_CMD){
        assert(!last_cmd || host_ms-last_cmd>=50);
        last_cmd=host_ms;
        if(r.vx_mmps || r.w_mradps) assert(esp.state.phase==WIFI_CONTROL_ACTIVE);
    }
    wifi_control_ticket_t ticket={0};
    unsigned control=r.type==WIFI_CONTROL_ARM ? 0 : esp.state.owner.control_id;
    assert(wifi_control_ticket_issue(&pool,&ticket,SESSION,r.type,control,host_ms)==WIFI_TICKET_OK);
    assert(wifi_control_executor_submit(&esp,&r,&ticket,true,true,host_ms)==WIFI_EXEC_ACCEPTED);
    assert(!ticket.valid);
    last_id=r.request_id;
    previous=r;
    spent=ticket;
    transmit(r.type==WIFI_CONTROL_ARM ? "ARM":"CMD");
    assert(s_vx_mmps==r.vx_mmps && s_w_mradps==r.w_mradps);
}

int main(void){
    assert(motor_output_init(&host_timer)==HAL_OK);
    uart_mvp_init(&host_uart);
    uart_mvp_start_rx();
    wifi_control_executor_init(&esp,BOOT);
    wifi_control_ticket_pool_init(&pool,BOOT);
    puts("ms,event,seq,state,reason,vx_mmps,w_mradps,left_pwm,right_pwm,esp_phase,tel_count,mock_delay_ms");
    unsigned target;
    char line[150];
    while(scanf("%u %149s",&target,line)==2){
        advance(target);
        if(!strcmp(line,"@CLOSE")){
            wifi_control_executor_owner_closed(&esp,SESSION,host_ms);
            assert(esp.state.reason==WIFI_CONTROL_REASON_OWNER_CLOSED);
            transmit("OWNER_CLOSED");
        } else if(!strcmp(line,"@UART_LOST")){
            uart_cut=1;
        } else if(!strcmp(line,"@REPLAY")){
            assert(esp.state.phase==WIFI_CONTROL_IDLE && s_state==ROBOT_DISARMED);
            assert(previous.type==WIFI_CONTROL_CMD && previous.vx_mmps);
            previous.ws_session_id=SESSION+1;
            ++previous.request_id;
            assert(wifi_control_executor_submit(&esp,&previous,&spent,true,true,host_ms)==WIFI_EXEC_TICKET_REJECTED);
            /* Additional adversarial fixture: even a fresh synthetic CMD ticket
               for the new session cannot recreate an inactive control owner. */
            wifi_control_ticket_t fresh={0};
            assert(wifi_control_ticket_issue(&pool,&fresh,SESSION+1,WIFI_CONTROL_CMD,
                                            previous.control_id,host_ms)==WIFI_TICKET_OK);
            ++previous.request_id;
            previous.ticket=fresh.id;
            assert(wifi_control_executor_submit(&esp,&previous,&fresh,true,true,host_ms)==WIFI_EXEC_NOT_READY);
            wifi_control_tx_t tx;
            assert(!wifi_control_executor_take_tx(&esp,seq+1,host_ms,&tx));
            report("REPLAY_REJECTED");
        } else if(!strcmp(line,"@CHECK")) report("CHECK");
        else request(line);
    }
    assert(s_state==ROBOT_DISARMED && !s_vx_mmps && !s_w_mradps);
    assert(!motor_output_get_applied().left_signed_permille && !motor_output_get_applied().right_signed_permille);
    assert(uart_cut || esp.state.phase==WIFI_CONTROL_IDLE);
    report("END");
    return 0;
}
