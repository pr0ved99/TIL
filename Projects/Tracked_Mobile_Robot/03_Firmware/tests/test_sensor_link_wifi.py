"""Exercise STM32 sensor TEL and the ESP32 startup and status paths on a PC."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

from test_sensor_link_bench import HERE, CORE, MODULES, copy_parser_headers, section
from encoder_count_esp_candidate import ESP, c_function, c_type

ESP_STUBS = r'''
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <inttypes.h>
#include <stdio.h>
#include <string.h>
#include "wifi_control_state.h"
#include "wifi_control_executor.h"
#define WIFI_LINK_MODE_NAME "STA"
#define portMAX_DELAY 0
#define UART_NUM_1 1
#define ESP_LOGI(tag,...) do { if(0) printf(__VA_ARGS__); } while(0)
#define ESP_LOGW(tag,...) ((void)0)
#define ESP_LOGE(tag,...) ((void)0)
#define ESP_OK 0
#define pdPASS 1
#define ESP_ERROR_CHECK(x) assert((x)==ESP_OK)
static int s_stm_lock, uart_init, uart_task, capture_task, station, writes;
static uint64_t clock_ms;
static uint32_t s_boot_id=99, s_stm_tel_count;
static const char *s_stm_startup_status="WAIT";
static uint32_t esp_random(void){ return 70; }
static int64_t esp_timer_get_time(void){return 1000 * clock_ms;}
static uint32_t esp_get_free_heap_size(void){return 200000;}
static int xSemaphoreTake(int lock, int wait){return 1;}
static int xSemaphoreGive(int lock){return 1;}
#define xTaskCreate(task,...) (++task,pdPASS)
#define c1_capture_task capture_task
#define stm_uart_rx_task uart_task
#define stm_uart_init() (++uart_init)
#define esp_wifi_set_ps(v) ESP_OK
#define esp_wifi_start() (++station,ESP_OK)
static int uart_flush_input(int p){assert(p==1);return ESP_OK;}
static char wire[256];
static int uart_write_bytes(int p,const char *s,int n){
    assert(p==1 && n>0 && n+strlen(wire)<sizeof wire);
    assert(!strcmp(s,WIFI_CONTROL_UART_CANCEL) ||
           !strcmp(s,WIFI_CONTROL_UART_CANCEL "DISARM,seq=70\n") ||
           !strcmp(s,"PING,seq=71\n"));
    strncat(wire,s,n);
    ++writes;
    return n;
}
#define wifi_control_handle_response(x) false
#define wifi_command_handle_response(x) false
#define wifi_control_executor_tel(a,b,c) ((void)(b))
#define wifi_control_cleanup_locked() ((void)0)
'''



ESP_LOOP = r'''
void launch(int monitor){
    boot();
    assert(station==1 && capture_task==1 && uart_init==!monitor && uart_task==!monitor);
    if(!monitor) stm_startup_begin();
    else assert(!strcmp(s_stm_startup_status,"MONITOR"));
}
const char *cycle(unsigned now, const char *input){
    clock_ms=now;
    wire[0]=0;
    if(uart_task){
        while(*input) stm_uart_handle_byte((uint8_t)*input++);
        stm_startup_step(now);
        stm_startup_publish_status();
    }
    return wire;
}
void report(void){
    char buf[STATUS_JSON_SIZE];
    assert(status_json(buf,sizeof buf)>0);
    printf("%d\n%s\n",writes,buf);
}
'''


STM_LOOP = r'''
#define main original_fixture
#include "sensor_link_host_fixture.c"
#undef main
extern void launch(int);
extern const char *cycle(unsigned,const char *);
extern void report(void);
int main(int argc,char **argv){
    scenario=argv[1]; ms=100U; estop=CASE("estop");
    #include "start.inc"
    assert(rx);
    running=1;
    launch(CASE("monitor"));
    for(step=0; step<2400; ++step,++ms){
        progress();
        if(step==30){--htim3.counter;htim5.counter+=2;}
        if(CASE("no_pong") && strstr(uart,"PONG,")) uart[0]=0;
        const char *out=cycle(step, (CASE("stale") && step>1400) ? "" : uart);
        uart[0]=0;
        if(!CASE("no_ack")) feed(out);
        #include "step.inc"
        assert(s_state==(estop ? ROBOT_FAULT : ROBOT_DISARMED));
        assert(!s_has_accepted_cmd && !s_encoder_arm_valid && !s_tx_fault && motor_timer==NULL);
    }
    report();
}
'''


def esp_unit(source):
    def definitions(*keys):
        return ''.join(re.search(r'^#define\s+' + k + r'\s+.*$',source,re.M)[0] + '\n' for k in keys)

    def span(a, b):
        start = source.index(a)
        return source[start:source.index(b, start)]

    def functions(*names):
        return '\n'.join(c_function(source,k) for k in names)

    start = source.index('    if (C1_INFO_BENCH_MODE == 3) {\n        if (xTaskCreate(c1_capture_task')
    end = '    ESP_ERROR_CHECK(esp_wifi_start());'
    boot = source[start:source.index(end,start)+len(end)]
    assert 'xSemaphoreTake(s_c1_capture_start, portMAX_DELAY)' in c_function(source,'c1_capture_task')
    assert '#define WIFI_UART_PARTIAL_TEST_MODE 0U' in source
    esp = ESP_STUBS + definitions('C1_INFO_BENCH_MODE','C1_COMBINED_STM_UART','C1_WIFI_ENABLED','STM_TEL_STALE_MS','STATUS_JSON_SIZE')
    esp += '\nstatic void boot(void){\n' + boot + '\n}\n'
    esp += span('#define STM_UART_PORT ', 'static void stm_uart_init(')
    esp += c_type(source,'stm_telemetry_t')+'\nstatic stm_telemetry_t s_stm_telemetry;\n'
    esp += functions('stm_find_field_value','stm_parse_u32_field','stm_parse_i32_field','stm_parse_i64_field','stm_parse_text_field','stm_parse_tel')
    if 'stm_gyro_t' in source:
        esp += definitions('STM_GYRO_STALE_MS')
        esp += c_type(source, 'stm_gyro_t') + '\nstatic stm_gyro_t s_stm_gyro;\n'
        esp += functions('stm_accept_gyro')
    esp += functions('status_json')
    esp += span('#define STM_STARTUP_SETTLE_MS ', 'static void stm_startup_fail(')
    esp += functions('stm_startup_fail','stm_startup_begin','stm_startup_send_request','stm_startup_retry','stm_startup_step','stm_startup_handle_response','stm_uart_handle_line','stm_uart_handle_byte','stm_startup_publish_status')
    return esp + ESP_LOOP


def prepare_stm(d, core=CORE, *, expected_bench=1):
    src=(core/'Src/main.c').read_text()
    (d/'functions.inc').write_text('\n'.join(section(src,x) for x in ('Includes','PD','PV','PFP','0','4')))
    (d/'start.inc').write_text(section(src,'1')+section(src,'2'))
    (d/'step.inc').write_text(section(src,'3').rstrip()[:-1])
    (d/'stm32f4xx_hal.h').touch()
    (d/'main.h').write_bytes((core/'Inc/main.h').read_bytes())
    copy_parser_headers(core, d)
    assert expected_bench in (0, 1)
    assert f'#define TMR_SENSOR_LINK_BENCH_ENABLED {expected_bench}U' in (d/'main.h').read_text()
    for mod in MODULES:
        for folder,ext in (('Src','.c'),('Inc','.h')):
            (d/(mod+ext)).write_bytes((core/folder/(mod+ext)).read_bytes())
    (d/'stm.c').write_text(STM_LOOP)


def check(case, count, j):
    assert int(count)==dict(monitor=0,no_ack=4,no_pong=5).get(case,3)
    assert j['startup_state']==dict(monitor='MONITOR',no_ack='FAILED',no_pong='FAILED').get(case,'READY')
    if case=='monitor': assert j['source']=='ESP_ONLY' and j['tel_count']==0
    else:
        assert j['source']=='STM_UART' and j['encoder_valid'] and not j['encoder_arm_valid']
        assert j['state']==('FAULT' if case=='estop' else 'DISARMED')
        assert j['stm_stale']==(case=='stale') and j['stm_connected']!=j['stm_stale']
        assert [j['left_count'],j['right_count']]==['1','2']
        assert 0 <= j['stm_t_ms']-j['encoder_t_ms'] <=20
        assert j['tel_count']>=10 and all(j[k]==0 for k in ('left_pwm','right_pwm','w_mradps','vx_mmps','drop','err'))
    if case == 'estop':
        assert j['reason'] == 'ESTOP_ACTIVE'
    if case == 'stale':
        assert j['stm_age_ms'] > j['stm_age_limit_ms']


def run(d, source, core=CORE):
    prepare_stm(d, core)
    esp = esp_unit(source)
    results = {}
    for variant, cases in (
        ('monitor', ('monitor',)),
        ('link', ('normal', 'estop', 'no_ack', 'no_pong', 'stale')),
    ):
        unit = esp
        if variant == 'monitor':
            unit = esp.replace('#define C1_COMBINED_STM_UART 1', '#define C1_COMBINED_STM_UART 0')
        (d / 'esp.c').write_text(unit)
        subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-I.', '-I'+str(HERE),
                        '-I'+str(ESP.parent), 'stm.c', 'esp.c', '-o', 'mock'],
                       check=True, timeout=15, cwd=d)
        for case in cases:
            output = subprocess.check_output(['./mock', case], cwd=d, text=True, timeout=5)
            count, raw = output.strip().splitlines()
            j = json.loads(raw)
            check(case, count, j)
            results[case] = {'simulated_startup_writes': int(count), 'status': j}
            print('PASS', case, j['startup_state'], j['source'], j['tel_count'], j['reason'])
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--candidate', action='store_true', help='enable UART in memory only')
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    original = ESP.read_bytes()
    source = original.decode()
    if args.candidate:
        assert source.count('#define C1_COMBINED_STM_UART 0\n') == 1
        source = source.replace('#define C1_COMBINED_STM_UART 0\n', '#define C1_COMBINED_STM_UART 1\n')
    assert source.count('#define C1_COMBINED_STM_UART 1\n') == 1
    assert '#define C1_INFO_BENCH_MODE 3\n' in source
    with tempfile.TemporaryDirectory(prefix='sensor-link-wifi-') as work:
        cases = run(Path(work), source)
    assert ESP.read_bytes() == original
    report = {
        'scope': 'Native PC only, 2400 simulated ms per case. UART wire, time, HAL, Wi-Fi, command executor and RTOS mocked.',
        'input': 'candidate' if args.candidate else 'saved',
        'source_sha256': hashlib.sha256(source.encode()).hexdigest(),
        'cases': cases,
    }
    if args.output:
        args.output.write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
