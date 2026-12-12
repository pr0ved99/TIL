"""SENSOR-LINK-03 native PC tests. No MCU toolchain, device or network access."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

import test_sensor_link_bench as bench
import test_sensor_link_wifi as link

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
STM = 'stm32_uart_mvp/Core/'
ESP = 'esp32_wifi_link/main/wifi_link_main.c'
BEFORE = {
    STM + 'Inc/uart_mvp_protocol.h': '0d08313764869c88e81551fc674e36658a70867e24de877a2defd3f8dd501212',
    STM + 'Src/uart_mvp_protocol.c': '75daf5c96877d856a51da92d3f06b978d145531b24b0f3dc1981d7af71a1ad96',
    STM + 'Src/main.c': 'c1fc5aa7507f36c104d4ae7d6dad1298f1a918c42e806af682f8c658a8181ce2',
    ESP: '2bac3df6d0b8b89259c3c0bfb825c62053506006dbb11a76fd80dedadc0b92b6',
}


def hashes(root):
    return {path: hashlib.sha256((root / path).read_bytes()).hexdigest() for path in BEFORE}


def prepare(root, mode):
    for folder in ('Inc', 'Src'):
        shutil.copytree(bench.CORE / folder, root / STM / folder)
    (root / ESP).parent.mkdir(parents=True)
    shutil.copyfile(ROOT / ESP, root / ESP)
    if mode == 'saved':
        return
    guide = (HERE / 'gyro_wifi_ko.md').read_text()
    blocks = re.findall(r'^### \d+\. \[([^ ]+) (\d+)(?:~(\d+))?행\][^\n]+\n\n[^\n]+\n\n\x60{3}c\n(.*?)\n\x60{3}$',
                        guide, re.M | re.S)
    assert len(blocks) == 9
    original = hashes(root)
    previous = {}
    for path, start, end, content in blocks:
        assert path in BEFORE
        if mode == 'stm-saved' and path != ESP:
            continue
        assert original[path] == BEFORE[path], f'{path} already edited. Select the correct saved mode.'
        lo, hi = int(start), int(end or start)
        assert 1 <= lo <= hi < previous.get(path, 10000)
        target = root / path
        data = target.read_bytes()
        lines = data.splitlines(keepends=True)
        newline = b'\r\n' if b'\r\n' in data else b'\n'
        assert hi <= len(lines)
        lines[lo-1:hi] = [line.encode() + newline for line in content.splitlines()]
        target.write_bytes(b''.join(lines))
        previous[path] = lo


def compile_and_run(d, name, *units, data=b""):
    subprocess.run(['cc', '-std=c11', '-Wall', '-Werror', '-I.', '-I' + str(HERE),
                    '-I' + str(link.ESP.parent), *units, '-o', name], cwd=d, check=True, timeout=20)
    return subprocess.check_output(['./' + name], cwd=d, input=data, timeout=5).decode()


STM_QUEUE = r'''
#define main original_fixture
#include "sensor_link_host_fixture.c"
#undef main
int main(void){
    scenario="normal";
    running=1;
    ms=100;
    uart_mvp_init(&huart1);
    char a[]="IMU_GYRO,rx_ms=99,seq=4,x_mrad_s=1,y_mrad_s=2,z_mrad_s=3\r\n";
    char b[]="IMU_GYRO,rx_ms=100,seq=5,x_mrad_s=1,y_mrad_s=2,z_mrad_s=4\r\n";
    uart_mvp_queue_gyro(a,strlen(a),ms-1);
    uart_mvp_queue_gyro(b,strlen(b),ms);
    b[0]='?';
    uart_sendf("TEL,test=1\n");
    uart_sendf("PONG,seq=1,t_ms=100\n");
    uart_tx_poll();
    assert(!strcmp(uart,"PONG,seq=1,t_ms=100\n"));
    uart_tx_poll();
    assert(!strcmp(uart,"PONG,seq=1,t_ms=100\nTEL,test=1\n"));
    uart_tx_poll();
    b[0]='I';
    assert(strstr(uart,b) && !strstr(uart,a));
    assert(!s_tx_gyro_len && !s_tx_fault);
    puts("PASS response before TEL before gyro, copied latest pending sample");
    uart[0]=0;
    uart_mvp_queue_gyro(a,strlen(a),ms);
    ms+=51U;
    uart_tx_poll();
    assert(!uart[0] && !s_tx_gyro_len && !s_tx_fault);
    ms=9U;
    uart_mvp_queue_gyro(a,strlen(a),UINT32_MAX-40U);
    uart_tx_poll();
    assert(!strcmp(uart,a));
    puts("PASS 50 ms across wrap retained and 51 ms discarded");
    uart_mvp_queue_gyro(a,strlen(a),ms);
    uart_mvp_init(&huart1);
    assert(!s_tx_gyro_len);
    uart_mvp_queue_gyro(NULL,0U,ms);
    uart_mvp_queue_gyro(b,1U,ms);
    uart_mvp_queue_gyro(b,112U,ms);
    uart_mvp_queue_gyro(b,strlen(b)-1,ms);
    b[12]='\n';
    uart_mvp_queue_gyro(b,strlen(b),ms);
    assert(!s_tx_gyro_len && !s_tx_fault);
    puts("PASS reinit and invalid queue inputs");
}
'''

ESP_RX = r'''
static void inject(const char *s) {
    while(*s) stm_uart_handle_byte((uint8_t)*s++);
}
static void snapshot(void) {
    char buf[STATUS_JSON_SIZE];
    assert(status_json(buf,8)==-1);
    const int n=status_json(buf,sizeof buf);
    assert(n>0 && n<STATUS_JSON_SIZE && n==strlen(buf));
    puts(buf);
}
int main(void){
    s_stm_discard_until_lf=false;
    snapshot();
    const char *tel="TEL,t_ms=100,state=FAULT,reason=ESTOP_ACTIVE,command_age_ms=4294967295,"
        "last_seq=7,vx_mmps=0,w_mradps=0,left_pwm=0,right_pwm=0,left_cps=0,right_cps=0,"
        "encoder_valid=1,encoder_t_ms=96,left_count=0,right_count=0,encoder_arm_valid=0,"
        "encoder_arm_seq=0,batt_mv=0,drop=0,err=0\n";
    inject(tel);
    snapshot();
    const char *zero="IMU_GYRO,rx_ms=100,seq=255,x_mrad_s=0,y_mrad_s=0,z_mrad_s=0\r\n";
    inject(zero);
    snapshot();
    clock_ms=250U;
    inject(zero);
    inject("IMU_GYRO,rx_ms=100,seq=0,x_mrad_s=2,y_mrad_s=0,z_mrad_s=0\n");
    inject("IMU_GYRO,rx_ms=99,seq=254,x_mrad_s=1,y_mrad_s=0,z_mrad_s=0\n");
    snapshot();
    clock_ms=251U;
    inject("IMU_GYRO,rx_ms=200,seq=256,x_mrad_s=1,y_mrad_s=2,z_mrad_s=3\n");
    inject("IMU_GYRO,rx_ms=200,seq=0,x_mrad_s=63999,y_mrad_s=2,z_mrad_s=3\n");
    inject("IMU_GYRO,rx_ms=200,seq=0,x_mrad_s=-64001,y_mrad_s=2,z_mrad_s=3\n");
    inject("IMU_GYRO,rx_ms=200,seq=0,x_mrad_s=1,y_mrad_s=2,z_mrad_s=3,extra=0\n");
    inject("IMU_GYRO,rx_ms=200,seq=0,x_mrad_s=1,x_mrad_s=2,z_mrad_s=3\n");
    inject("IMU_GYRO,rx_ms=4294967296,seq=0,x_mrad_s=1,y_mrad_s=2,z_mrad_s=3\n");
    inject("IMU_GYRO,rx_ms=200,seq=0,x_mrad_s=1,y_mrad_s=2,z_mrad_s=3x\n");
    snapshot();
    inject("IMU_GYRO,rx_ms=200,seq=0,x_mrad_s=-64000,y_mrad_s=63998,z_mrad_s=-1\r\n");
    snapshot();
    clock_ms=501U;
    snapshot();
    assert(s_stm_tel_count==1 && s_stm_telemetry.rx_ms==0);
    s_stm_telemetry.t_ms=5000U;
    inject(tel);
    snapshot();
    s_stm_gyro.rx_ms=UINT32_MAX-40U;
    s_stm_gyro.valid=true;
    inject("IMU_GYRO,rx_ms=59,seq=1,x_mrad_s=1,y_mrad_s=2,z_mrad_s=3\n");
    snapshot();
}
'''


REPLAY_STM = r'''
#define main original_fixture
#include "sensor_link_host_fixture.c"
#undef main
extern void forward(const char *, uint32_t);
int main(void) {
    char line[112];
    scenario="estop";
    running=estop=1;
    uart_mvp_init(&huart1);
    while (fgets(line,sizeof line,stdin)) {
        unsigned long stamp;
        assert(sscanf(line,"IMU_GYRO,rx_ms=%lu,",&stamp)==1);
        ms=(uint32_t)stamp;
        uart_mvp_set_encoder_sample(0,0,0,0,ms,true);
        send_tel();
        uart_mvp_queue_gyro(line,strlen(line),ms);
        uart_tx_poll();
        const size_t tel_bytes=strlen(uart);
        assert(tel_bytes && !strncmp(uart,"TEL,",4));
        ms+=(tel_bytes*10000U+115199U)/115200U;
        uart_tx_poll();
        assert(!strcmp(uart+tel_bytes,line));
        ms+=(strlen(line)*10000U+115199U)/115200U;
        forward(uart,ms);
        uart[0]=0;
        assert(!s_tx_fault && motor_timer==NULL);
    }
}
'''

REPLAY_ESP = r'''
void forward(const char *s,uint32_t now) {
    char buf[STATUS_JSON_SIZE];
    clock_ms=now;
    s_stm_discard_until_lf=false;
    while(*s) stm_uart_handle_byte((uint8_t)*s++);
    assert(status_json(buf,sizeof buf)>0);
    puts(buf);
}
'''


def replay(d, esp):
    path = ROOT.parent/'assets/logs/sensor_design/2026-12-13_sensor_link_01/continuous.log'
    interval = path.read_bytes().splitlines(keepends=True)[87:1137]
    lines = [row for row in interval if row.startswith(b'IMU_GYRO,rx_ms=')]
    assert len(lines) == 350
    (d/'replay_stm.c').write_text(REPLAY_STM)
    (d/'replay_esp.c').write_text(link.esp_unit(esp) + REPLAY_ESP)
    result = compile_and_run(d, 'replay', 'replay_stm.c', 'replay_esp.c', data=b''.join(lines))
    status = [json.loads(row) for row in result.splitlines()]
    assert len(status) == len(lines)
    seq = []
    for index, (raw, sample) in enumerate(zip(lines, status), 1):
        fields = [field.split('=') for field in raw.decode().strip().split(',')[1:]]
        expected = {k: int(v) for k,v in fields}
        assert sample['gyro'] == dict(expected, age_ms=0)
        assert sample['tel_count'] == index and sample['encoder_valid']
        seq.append(expected['seq'])
    assert all((b-a) % 256 == 1 for a,b in zip(seq,seq[1:]))
    summary = {'source': path.name, 'source_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
               'lines': [88, 1137], 'matched': len(lines), 'seq_wraps': seq.count(0),
               'scope': 'USB log through STM TX queue, synthetic TEL first, then ESP parser and status JSON. Wire time estimated at 115200 8N1.'}
    print('PASS saved USB gyro rows matched in status JSON:', summary['matched'])
    return summary


def exercise(d, core, esp):
    assert '#define C1_COMBINED_STM_UART 1\n' in esp
    assert '#define C1_INFO_BENCH_MODE 3\n' in esp
    assert 'uart_mvp_queue_gyro(' in (core/'Inc/uart_mvp_protocol.h').read_text()
    bench.run(core, 'cc')
    cases = link.run(d, esp, core)
    for case, result in cases.items():
        j = result['status']
        if case in ('monitor', 'stale'):
            assert j['gyro'] is None
        else:
            g = j['gyro']
            assert [g[k] for k in ('seq', 'x_mrad_s', 'y_mrad_s', 'z_mrad_s')] == [7, 1000, -1000, 500]
            assert 0 <= g['age_ms'] <= 250
    (d/'queue.c').write_text(STM_QUEUE)
    queue = compile_and_run(d, 'queue', 'queue.c')
    print(queue, end='')
    (d/'rx.c').write_text(link.esp_unit(esp) + ESP_RX)
    snapshots = [json.loads(line) for line in compile_and_run(d, 'rx', 'rx.c').splitlines()]
    gyro = [item['gyro'] for item in snapshots]
    assert len(gyro) == 9 and all(gyro[i] is None for i in (0, 1, 4, 6, 7))
    assert gyro[2] == dict(rx_ms=100, seq=255, x_mrad_s=0, y_mrad_s=0, z_mrad_s=0, age_ms=0)
    assert gyro[3] == dict(gyro[2], age_ms=250)
    assert gyro[5] == dict(rx_ms=200, seq=0, x_mrad_s=-64000, y_mrad_s=63998, z_mrad_s=-1, age_ms=0)
    assert gyro[8] == dict(rx_ms=59, seq=1, x_mrad_s=1, y_mrad_s=2, z_mrad_s=3, age_ms=0)
    assert snapshots[4]['stm_connected'] and not snapshots[6]['stm_connected']
    assert all(j['tel_count'] == 1 for j in snapshots[1:7])
    print('PASS gyro JSON snapshots, independent expiry, malformed input, wrap, duplicate and restart')
    return {'link': cases, 'queue': queue.splitlines(), 'gyro_snapshots': gyro, 'replay': replay(d, esp)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['candidate', 'stm-saved', 'saved'], required=True)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if not __debug__:
        raise SystemExit('Assertions must be enabled')
    before = hashes(ROOT)
    with tempfile.TemporaryDirectory(prefix='sensor-link-03-') as tmp:
        work = Path(tmp)
        prepare(work, args.mode)
        print('Native PC only,', args.mode, flush=True)
        results = exercise(work, work/STM, (work/ESP).read_text())
        results.update(mode=args.mode, firmware_sha256=hashes(work), scope=__doc__)
    assert before == hashes(ROOT)
    if args.output:
        args.output.write_text(json.dumps(results, indent=2) + '\n')


if __name__ == '__main__':
    main()
