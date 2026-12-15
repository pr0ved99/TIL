"""Make a paste target only in this tests directory. Never write an ESP project."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TESTS = HERE.parent
V45 = TESTS/'esp_duty_preview_candidate'
V46 = TESTS/'esp_duty_owner_candidate'
V47 = TESTS/'esp_duty_browser_candidate'
sys.path.insert(0,str(TESTS))
from test_sensor_link_wifi import ESP, c_function
from duty_uart_candidate.check import change

BASE = '5644e4b42a5e6c70260c9d3b6334644bcc61597a8d85a61a7e49bc520b410704'
SWITCH = 'TMR_ESP_DUTY_PREVIEW_ENABLED'
FLAG = '#define '+SWITCH+' 1U'
TARGET = HERE/'wifi_link_main.c.txt'


def page():
    html=(V47/'preview.html').read_text().split('<!-- PC_TRANSPORT -->')[0]
    html=change(html, "default-src 'none';", "default-src 'none'; connect-src 'self';")
    html=change(html,'PC 연습용 · 로봇 연결 없음','ESP32 · 첫 계산 전용')
    html=change(html,'한 회차의 첫 값만 확인해. 모터 출력은 0으로 유지돼.',
                '첫 값만 계산해. PWM이 0인지 확인하고 키를 눌러 줘.')
    html=change(html,'    if(port.demo) $(\'again\').hidden=false;\n','')
    html=change(html,'<button id="again" hidden>새 연습 회차</button>','')
    html=change(html,'#again{padding:7px 11px;font-size:13px}','')
    return html+'<script>\n'+(HERE/'transport.js').read_text()+'</script>\n</html>\n'


def embedded():
    # JSON escaping also escapes double quotes, backslashes and newlines for C.
    return 'static const char PAGE[] =\n'+'\n'.join(
        '    '+json.dumps(line,ensure_ascii=False) for line in page().splitlines(True))+';'


def uart():
    prev=(V45/'duty_preview.inc').read_text()
    types, transaction=prev[prev.index('typedef enum'):].split('static struct {',1)
    owner=(V46/'preview_owner.inc').read_text()
    owner=owner[owner.index('static struct {'):]
    owner=owner.replace('/* PC injects explicit selection and hold events here. Neither HELLO nor\n * socket activity is permission. dp_begin validates the copied plan and TEL. */',
                       '/* HELLO는 등록만 담당한다. UART 태스크가 계획과 정지 표본을 다시 확인한다. */')
    head=types+owner+'''
static int pv_snapshot(wifi_ws_session_t *, char *, size_t);
static esp_err_t pv_receive(httpd_req_t *, wifi_ws_session_t *, const uint8_t *, size_t);
'''
    transaction=change('static struct {'+transaction,'uart_write_bytes(', 'preview_write(')
    wire=(V47/'preview_wire.inc').read_text().replace('PC candidate for preview-only','Preview-only')
    driver=(V46/'preview_uart.inc').read_text()
    finish='static void preview_finish_locked(void)\n{'
    driver=change(driver,finish,finish+'\n    pv_publish_locked();')
    anchor='    xSemaphoreGive(s_stm_lock);\n    dp_step(wifi_control_now(), permitted);'
    driver=change(driver,anchor,'    pv_publish_locked();\n'+anchor)
    body='static int preview_write(int port, const char *line, int n);\n\n'
    return head,body+transaction+'\n'+wire+'\n'+driver


def guarded(code):
    return '#if '+SWITCH+'\n'+code.rstrip()+'\n#endif\n'


def modify(src, name, before, after):
    fn=c_function(src,name)
    return change(src,fn,change(fn,before,after))


def compose(original):
    if sha256(original.encode()).hexdigest()!=BASE:
        raise ValueError("Baseline changed. Review the saved source before preparing a replacement.")
    s=original
    mode='#define WIFI_UART_PARTIAL_TEST_MODE 0U'
    s=change(s,mode,mode+'''
/* 1: 첫 듀티 계산 전용. 0: 기존 조종 화면과 UART 처리. */
'''+FLAG+'''
#if TMR_ESP_DUTY_PREVIEW_ENABLED != 0U && TMR_ESP_DUTY_PREVIEW_ENABLED != 1U
#error "Select 0 or 1 for the duty preview"
#endif
#if TMR_ESP_DUTY_PREVIEW_ENABLED && WIFI_UART_PARTIAL_TEST_MODE != 0U
#error "Preview and partial UART/watchdog diagnostics cannot share UART1"
#endif''')
    a=s.index('static const char PAGE[] =')
    b=s.index('static int status_json(',a)
    s=s[:a]+'#if '+SWITCH+'\n'+embedded()+'\n#else\n'+s[a:b]+'#endif\n\n'+s[b:]
    head,body=uart()
    anchor='static void wifi_control_closed(uint32_t id)'
    s=change(s,anchor,guarded('/* 시험 요청과 허가는 s_stm_lock 안에서만 변경한다. */\n'+head)+'\n'+anchor)
    for name,first,insert in (
        ('wifi_control_closed','    wifi_control_executor_owner_closed(', '    preview_closed_locked(id);'),
        ('wifi_control_transport_lost','    wifi_uart_test_cancel_locked();','    preview_transport_lost_locked();'),
        ('wifi_command_admit_locked','    if (WIFI_UART_PARTIAL_TEST_MODE != 0U',
         '    return preview_command_locked(session, request);')):
        s=modify(s,name,first,guarded(insert)+first)
    anchor='    static const char *const phases[] ='
    s=modify(s,'wifi_control_snapshot',anchor,
             guarded('    return pv_snapshot(session, json, capacity);')+anchor)
    hello='    if (frame.len == 5U && memcmp(payload, "HELLO", 5U) == 0) return ESP_OK;\n'
    s=modify(s,'ws_receive',hello,hello+guarded('''    if (frame.len >= 3U && memcmp(payload, "PV,", 3U) == 0)
        return pv_receive(req, session, payload, frame.len);'''))
    # The 20 ms control pump must not rotate the three preview tickets at 20 ms.
    anchor='            char control[320];'
    s=modify(s,'ws_broadcast',anchor,
             guarded('            if (!send_status) continue;')+anchor)
    anchor='static void stm_uart_handle_line(const char *line)'
    s=change(s,anchor,guarded('/* 시험 상태와 UART 순번은 수신 태스크 하나가 관리한다. */\n'+body)+'\n'+anchor)
    anchor='    if (wifi_control_handle_response(line)) {'
    s=modify(s,'stm_uart_handle_line',anchor,guarded('''    if (dp_active() && strncmp(line, "TEL,", 4U) != 0) {
        preview_reply(line);
        return;
    }''')+'    if (!TMR_ESP_DUTY_PREVIEW_ENABLED && wifi_control_handle_response(line)) {')
    s=modify(s,'stm_uart_handle_line','    if (wifi_command_handle_response(line)) {',
             '    if (!TMR_ESP_DUTY_PREVIEW_ENABLED && wifi_command_handle_response(line)) {')
    anchor='    if (!stm_parse_tel(line, &parsed)) {\n'
    s=modify(s,'stm_uart_handle_line',anchor,anchor+guarded('        dp_cancel("invalid_tel");'))
    # One lock boundary publishes the TEL and any resulting terminal phase.
    fn=c_function(s,'stm_uart_handle_line')
    old=fn[fn.index('    const wifi_control_tel_t tel ='):fn.index('    const uint32_t count =')]
    s=modify(s,'stm_uart_handle_line',old,'#if '+SWITCH+'''
    preview_tel_locked(&parsed);
#else
'''+old+'#endif\n')
    fn=c_function(s,'preview_tel')
    s=change(s,fn,fn.replace('void preview_tel(', 'void preview_tel_locked(')
             .replace('    xSemaphoreTake(s_stm_lock, portMAX_DELAY);\n','')
             .replace('    xSemaphoreGive(s_stm_lock);\n',''))
    fn=c_function(s,'stm_uart_handle_byte')
    invalid='        s_stm_discard_until_lf = true;\n'
    assert fn.count(invalid)==2
    s=change(s,fn,fn.replace(invalid,invalid+guarded('        dp_cancel("invalid_line");')))
    fn=c_function(s,'stm_uart_rx_task')
    calls='''        wifi_uart_test_step();
        wifi_control_step();
        wifi_command_step();'''
    assert fn.count(calls)==2
    dispatch='''static void stm_uart_dispatch(void)
{
#if TMR_ESP_DUTY_PREVIEW_ENABLED
    preview_step();
    return;
#endif
    wifi_uart_test_step();
    wifi_control_step();
    wifi_command_step();
}

'''
    rx_error='            wifi_command_finish("RX_ERROR");'
    updated=change(fn.replace(calls,'        stm_uart_dispatch();'),rx_error,
                   '#if '+SWITCH+'\n            preview_step();\n#else\n'+rx_error+'\n#endif')
    s=change(s,fn,dispatch+updated)
    anchor='#define C1_COMBINED_STM_UART 1\n'
    s=change(s,anchor,anchor+'''#if TMR_ESP_DUTY_PREVIEW_ENABLED && !(C1_INFO_BENCH_MODE == 0 || (C1_INFO_BENCH_MODE == 3 && C1_COMBINED_STM_UART))
#error "Preview requires STM UART and the dashboard"
#endif
''')
    return s


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Enable assertions')
    result=compose(ESP.read_text())
    TARGET.write_text(result)
    print(TARGET.name,sha256(result.encode()).hexdigest())
