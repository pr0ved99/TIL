"""Native adapter for the *complete candidate* page, HTTP handlers, UART and protocol.
Only SDK/platform setup, C1 and the RTOS infinite-loop boundary are omitted.
"""
from pathlib import Path
import subprocess
import sys
from compose import HERE, TESTS, ESP, V46, V47, FLAG, SWITCH, c_function, change
from esp_duty_owner_candidate import prepare as owner
from duty_uart_candidate.check import FLAGS

sys.path.extend([str(V46),str(V47)])
from esp_duty_owner_candidate import check as old
from esp_duty_browser_candidate import check as web

def span(text, first, last):
    a=text.index(first)
    return text[a:text.index(last,a)]


def native(src, fixture, preview=True, sweep=False):
    # Reuse the W5 mock adapters (queues, HTTP, clock) without the old adapter code.
    top=fixture[:fixture.index('#define WS_MAX_CLIENTS')]
    top+='#include <assert.h>\n#include <stdatomic.h>\n#define WIFI_LINK_MODE_NAME "STA"\n'
    top+=span(fixture,'#ifdef WIFI_CONTROL_UART_CANCEL','static SemaphoreHandle_t s_stm_lock;')
    top+=span(fixture,'typedef struct {void *sess_ctx;', 'static void wifi_uart_test_cancel_locked')
    top+=span(fixture,'typedef int esp_err_t;', 'static const char *mock_ws_input;')
    top+='''
#undef STM_UART_PORT
#define UART_NUM_1 1
#define STM_UART_PORT UART_NUM_1
#define ESP_ERROR_CHECK(x) CHECK((x)==ESP_OK)
typedef void esp_netif_t;
static uint32_t esp_get_free_heap_size(void) { return 200000; }
static void *mock_session(size_t slot);
#define HTTPD_RESP_USE_STRLEN -1
#define HTTPD_500_INTERNAL_SERVER_ERROR 500
#define httpd_resp_set_type(req,type) ESP_OK
#define httpd_resp_set_hdr(req,key,value) ESP_OK
#define httpd_resp_send_err(req,status,text) ESP_FAIL
static const char *http_page;
static int httpd_resp_send(httpd_req_t *req,const char *body,int length) {
    if(length==HTTPD_RESP_USE_STRLEN)http_page=body;
    return ESP_OK;
}
'''
    core=span(src,'#define STATUS_JSON_SIZE','static void ws_schedule(void)')
    mocks=span(fixture,'static unsigned mock_lock_depth;', 'static bool wifi_command_parse_u32(')
    mocks=change(mocks,span(mocks,'typedef int esp_err_t;', 'static const char *mock_ws_input;'),'')
    mocks=mocks.replace('s_sessions[i]', 'mock_session(i)').replace('s_sessions[fd]','mock_session(fd)')
    mocks=mocks.replace('mock_ws_output[512]','mock_ws_output[1536]')
    mocks+=(TESTS/'uart_partial_http_host_fixture.c').read_text()
    mocks+='''
#undef ESP_LOGI
#define ESP_LOGI(tag,...) ((void)sizeof(fprintf(stderr,__VA_ARGS__)))
'''
    if preview:
        mocks=change(mocks,'static int uart_write_bytes(', 'static int legacy_uart_write(')
        mocks+='static int pc_forward(int,const void *,size_t);\n#define uart_write_bytes pc_forward\n'
    else:
        mocks+='''
#define pdMS_TO_TICKS(n) (n)
#define vTaskDelay(n) ((void)(n))
#define uart_read_bytes(p,data,len,wait) ((void)(data), (void)(len), 0)
/* The fixture omits driver installation. UART events are exercised separately. */
#if TMR_ESP_DUTY_BENCH_ENABLED && TMR_TRACK183_ENABLED
typedef struct { enum { UART_EVENT_MAX } type; } uart_event_t;
#endif
#define uart_flush_input(p) ESP_OK
#define esp_random() 70U
'''
    anchor='static int status_json(char *json, size_t capacity)'
    core=change(core,anchor,mocks+'\n'+anchor)
    core+='\nstatic void *mock_session(size_t i){return s_sessions[i];}\n'
    core+=span(src,'#define STM_UART_PORT UART_NUM_1','static void stm_uart_init(')
    core+=span(src,'static const char *stm_find_field_value(', 'static void stm_uart_rx_task(')
    task=c_function(src,'stm_uart_rx_task')
    config=span(src,'#define C1_INFO_BENCH_MODE 3','typedef struct {')
    core+=config
    platform=(V46/'pc_platform.inc').read_text()
    use='''
static void mock_roots(void) {
    (void)s_server;(void)s_netif;(void)s_server_lock;(void)TAG;
    (void)ws_broadcast;(void)page_get;(void)status_get;
    s_wifi_command_queue=(void*)1;s_wifi_command_result_queue=(void*)2;
}
'''
    tests=fixture[fixture.index('static void reset_fixture(void)'):]
    tests=change(tests,'static void reset_fixture(void)\n{',
                 'static void reset_fixture(void)\n{\n    mock_roots();')
    if not preview:
        core+=task
        use=change(use,'(void)TAG;', '(void)TAG; (void)stm_uart_rx_task;')
        return top+core+use+tests

    # Adapt just the infinite loop, preserving both dispatch sites and all handlers.
    init,loop=task.split('    for(;;) {')
    init=change(init,'    uint8_t bytes[64];','')+'}\n'
    loop=change(loop.rsplit('    }',1)[0],'continue;','return;')
    stubs=platform[platform.index('#define pdMS_TO_TICKS'):platform.index('static int uart_read_bytes(')]
    core=change(core,'static void stm_startup_fail(',stubs+'\nstatic void stm_startup_fail(')
    core+=span(platform,'static int uart_read_bytes(', '#define uart_write_bytes traced_write')
    core+='''
static int pc_forward(int port,const void *s,size_t n) {
    CHECK(n>0 && n<128);
    return traced_write(port,s,(int)n);
}
'''
    core+=init+'static void poll_uart(void) {\n    uint8_t bytes[64];\n'+loop+'}\n'
    use=change(use,'(void)TAG;', '(void)TAG; (void)legacy_uart_write;')
    tests=change(tests,'int main(', 'int legacy_main(')
    if sweep:
        # Additional fault hook at the commit boundary in this run alone.
        core=change(core,'    if (dp.phase != DP_STOP) {',
                    '    if (dp.phase != DP_STOP) {\n        at_boundary(false);')
        cases=(V46/'pc_owner.inc').read_text()
        cases=change(cases,r'CHECK(strstr(json,"\"ticket\":0,") && !viewer->ticket.valid);',
                     r'CHECK(strstr(json,"\"kind\":\"pv_state\"") && !viewer->ticket.valid);')
    else:
        cases=(V47/'pc_web.inc').read_text()
        cases=change(cases,'    if (now>=800 && now%50==0) {',
                     '    if (now>=800 && now%(IS("loop") || IS("cut") ? 20 : 50)==0) {')
        cases=change(cases,'    CHECK(pv_snapshot(client,state,sizeof state)>0);','''    mock_ws_output[0]=0;
    ws_broadcast(NULL);
    if (!mock_ws_output[0] && (IS("loop") || IS("cut"))) return;
    CHECK(strstr(mock_ws_output,"\\"kind\\":\\"pv_state\\"") && strlen(mock_ws_output)<sizeof state);
    strcpy(state,mock_ws_output);''')
        cases=change(cases,'static void at_boundary(bool committed) { (void)committed; }',
                     'static void at_boundary(bool committed) { (void)committed; (void)after_commit; (void)cutoff; (void)injected; }')
        cases=change(cases,'    client=wifi_ws_session_get(&first);\n    CHECK(client);',
                     '''    mock_ws_input="HELLO";
    CHECK(ws_receive(&first)==ESP_OK);
    client=first.sess_ctx;
    CHECK(client);''')
    return top+core+use+tests+cases


def embedded_page(w,src,fixture,flags,modules):
    # Execute the exact HTTP page getter, with no UART or network calls.
    unit=native(src,fixture,False)
    unit=change(unit,'int main(', 'int test_entry(')
    unit+='''
int main(void) {
    httpd_req_t req = {0};
    CHECK(page_get(&req)==ESP_OK && http_page==PAGE);
    fputs(http_page,stdout);
    return 0;
}
'''
    (w/'page.c').write_text(unit)
    subprocess.run(flags+['page.c',*modules,'-o','page'],cwd=w,check=True,timeout=20)
    return subprocess.check_output([w/'page'],cwd=w,timeout=5).decode()


def build(w,src,sweep=False):
    fixture=owner.host(src)
    modules=sorted(ESP.parent.glob('wifi_control_*.c'))
    flags=FLAGS+['-I.', '-I'+str(ESP.parent)]
    (w/'esp.c').write_text(native(src,fixture,sweep=sweep))
    if not (w/'stm.c').exists():
        (w/'stm.c').write_text(owner.native_stm(w))
    subprocess.run(flags+['esp.c','stm.c','core/Src/duty_trial.c',*modules,'-o','pair'],
                   cwd=w,check=True,timeout=20)
    return fixture,flags,modules
