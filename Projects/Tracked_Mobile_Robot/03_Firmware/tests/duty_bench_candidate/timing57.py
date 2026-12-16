"""Offline 53 telemetry timing analysis. Compile only the extracted predicates for the host."""
import csv
from datetime import datetime
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
LOGS = ROOT / 'assets/logs/sensor_design'
RAW = LOGS / '2026-12-16_sensor_link_53'
OUT = LOGS / '2026-12-16_sensor_link_57'
REV = '15b803de61aa84363426fed7272fd4e91dc2f05f'
ESP = '03_Firmware/esp32_wifi_link/main/'
STM = '03_Firmware/stm32_uart_mvp/Core/'
MISSED = ('01', '03', '11', '14')
INVALID = ('05', '15')
CONTROLS = ('54-05', '54-07', '54-10', '54-11')
KEYS = 'tel_count stm_t_ms encoder_t_ms command_age_ms state reason last_seq encoder_valid encoder_arm_valid encoder_arm_seq left_count right_count left_cps right_cps left_pwm right_pwm err drop'.split()


def original(path):
    data = subprocess.check_output(['git', 'show', f'{REV}:Projects/Tracked_Mobile_Robot/{path}'], cwd=ROOT)
    return data


def check_hash(path, manifest):
    file = path.relative_to(ROOT).as_posix()
    digest, = [line.split()[0] for line in manifest.read_text().splitlines() if line.split('  ')[-1] in (file, path.name)]
    assert sha256(path.read_bytes()).hexdigest() == digest, file


def esp_rx(x):
    return x['uptime_ms'] - x['stm_age_ms']


def capture(name):
    if name.startswith('54-'):
        path = LOGS / '2026-12-16_sensor_link_54/board' / f'bench{name[3:]}.jsonl.gz'
        check_hash(path, path.parent / 'evidence.sha256')
    else:
        path = RAW / f'run{name}.jsonl.gz'
        check_hash(path, RAW / 'raw.sha256')
    with gzip.open(path, 'rt') as g:
        rows = [(datetime.fromisoformat(s), x) for s, _, x in map(json.loads, g)]
    run = next(t for t, x in rows if x.get('phase') == 'RUNNING')
    stop = next(t for t, x in rows if t >= run and x.get('phase') == 'STOPPING')
    end, final = next((t, x) for t, x in rows if t >= stop and x.get('phase') in ('ABORTED', 'UNCONFIRMED'))
    assert final['phase'] == ('UNCONFIRMED' if name in MISSED else 'ABORTED')
    tel = {}
    for t, x in rows:
        if x.get('source') != 'STM_UART' or not -0.5 <= (t-stop).total_seconds() <= 1.0:
            continue
        assert x['boot_id'] == final['boot'] and x['stm_connected'] and not x['stm_stale']
        prev = tel.setdefault(x['tel_count'], (t, x))[1]
        assert esp_rx(x) == esp_rx(prev) and all(x[k] == prev[k] for k in KEYS)
    frames = list(tel.values())
    last = max(i for i, (_, x) in enumerate(frames) if x['state'] == 'ARMED')
    seq = frames[last-1:last+6]
    assert len(seq) == 7
    for (_, a), (_, b) in zip(seq, seq[1:]):
        assert b['tel_count'] - a['tel_count'] == 1 and b['stm_t_ms'] - a['stm_t_ms'] == 100
        assert esp_rx(b) > esp_rx(a)
    assert all(x['state'] == 'DISARMED' and x['reason'] == 'DISARM' and
               x['left_pwm'] == x['right_pwm'] == 0 and x['encoder_valid']
               and x['vx_mmps'] == x['w_mradps'] == 0 for _, x in seq[2:])
    assert all(x['last_seq'] == x['encoder_arm_seq'] + 4094 for _, x in seq[2:])
    ms = lambda t: round((t-stop).total_seconds() * 1000)
    print(name, final['phase'], final['reason'], 'PC end relative to STOPPING', ms(end), 'ms')
    return seq, final, ms


def tel_literal(x):
    # Whitelist C fields. Only successful STM_UART JSON reports enter these tests.
    fields = 'last_seq encoder_t_ms left_pwm right_pwm vx_mmps w_mradps left_cps right_cps encoder_arm_seq err drop'.split()
    assert x['state'] in ('ARMED', 'DISARMED') and x['reason'] in ('NONE', 'DISARM')
    assert all(type(x[k]) is int for k in fields)
    parts = [f'.{k}={x[k]}' for k in fields] + [
        '.valid=true', f'.t_ms={x["stm_t_ms"]}', f'.state="{x["state"]}"', f'.reason="{x["reason"]}"',
        f'.encoder_valid={int(x["encoder_valid"])}', f'.encoder_arm_valid={int(x["encoder_arm_valid"])}']
    return '{' + ','.join(parts) + '}'


def predicates():
    src = original(ESP+'wifi_link_main.c')
    stm = original(STM+'Src/uart_mvp_protocol.c')
    for data, path in [(src, ESP+'wifi_link_main.c'), (stm, STM+'Src/uart_mvp_protocol.c')]:
        assert sha256(data).hexdigest()+'  '+path in (RAW/'sources_at_build.sha256').read_text().splitlines()
    src = src.decode()
    clock = original(ESP+'wifi_control_state.h').decode()
    now = (ROOT/ESP/'wifi_link_main.c').read_text()
    def section(start, end):
        i = src.index(start)
        return src[i:src.index(end,i)+len(end)]
    types = [section('typedef struct {\n    uint32_t t_ms;', '} stm_telemetry_t;'),
             section('typedef enum {\n    DP_IDLE,', '} dp_plan_t;'),
             section('static struct {\n    dp_phase_t phase;\n    dp_plan_t plan;', '} dp;')]
    funcs = []
    for name in ('dp_active','dp_cancel','dp_zero','point_interval','point_deadline',
                 'dp_expire','dp_output_matches','dp_tel'):
        text = re.search(r'^static \w+ '+name+r'\([^;]+?\n\{.*?^\}', src, re.M|re.S)[0]
        assert text in now, name
        funcs.append(text)
    defs = re.findall(r'^#define WIFI_CONTROL_(?:ACK|TEL|STOP_CONFIRM)_MS \d+U$',clock,re.M)
    assert len(defs) == 3 and all(d in (ROOT/ESP/'wifi_control_state.h').read_text() for d in defs)
    print('53 archived ESP/STM sources match build manifest; 8 ESP functions and 3 timing constants match working tree')
    return '\n'.join(defs+types+funcs)


def host_tests(calls):
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        for file in ('Inc/encoder_speed.h','Src/encoder_speed.c'):
            (folder/Path(file).name).write_bytes(original(STM+file))
        text = (HERE/'timing57.c.in').read_text().replace('/* PREDICATES */', predicates())
        (folder/'test.c').write_text(text.replace('/* TRIALS */','\n'.join(calls)))
        subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-O2',
                        'test.c','encoder_speed.c','-o','test'], cwd=folder, check=True)
        print(subprocess.check_output([folder/'test'], cwd=folder, text=True), end='')


def analyze():
    calls, timeline, summary = [], [], []
    # A 5 ms gap from the last encoder sample does not measure ARM ACK age.
    for name in ('05b', '16'):
        path = RAW / f'run{name}.jsonl.gz'
        check_hash(path, RAW/'raw.sha256')
        with gzip.open(path, 'rt') as g:
            tel = [x for _, _, x in map(json.loads,g) if x.get('state') == 'ARMED']
        assert tel[0]['encoder_valid'] and tel[0]['encoder_arm_valid']
        assert tel[0]['stm_t_ms'] - tel[0]['encoder_t_ms'] == 5
        assert any(x['left_pwm'] or x['right_pwm'] for x in tel)
        print(name, 'control: first ARMED encoder age 5 ms, valid, PWM later observed')
    for name in INVALID + MISSED + CONTROLS:
        seq, final, ms = capture(name)
        before, last, *after = [x for _, x in seq]
        first = after[0]
        for i,(t,x) in enumerate(seq):
            timeline.append([name, i-1, t.isoformat(timespec='milliseconds'), ms(t), esp_rx(x),
                             esp_rx(x)-esp_rx(first), x['uptime_ms'], x['stm_age_ms'], *(x[k] for k in KEYS)])
        if name in INVALID:
            assert final['reason']=='invalid_encoder' and final['index']==final['level']==0
            assert before['state']=='DISARMED' and before['encoder_valid']
            assert not last['encoder_valid'] and not last['encoder_arm_valid'] and last['encoder_arm_seq']==0
            assert last['stm_t_ms'] - last['encoder_t_ms']==5 and last['reason']=='NONE'
            assert first['encoder_arm_valid'] and first['encoder_arm_seq']==last['last_seq']
            assert first['last_seq']==last['last_seq']+4094
            for k in ('err','drop','left_count','right_count','left_pwm','right_pwm','left_cps','right_cps'):
                assert before[k]==last[k]==first[k]
            assert not any(last[k] for k in ('left_pwm','right_pwm','left_cps','right_cps'))
            assert first['stm_t_ms'] - first['command_age_ms'] - last['stm_t_ms'] == 16
            print('  old count sample age 5 ms; last accepted CMD at +16 ms; valid TEL at +100 ms STM')
            calls.append(f'arm_case("{name}",(stm_telemetry_t){tel_literal(last)});')
            continue
        zero = next(i for i,x in enumerate(after) if not x['left_cps'] and not x['right_cps'])
        delta = int(after[2]['right_count']) - int(last['right_count'])
        times = [esp_rx(x)-esp_rx(first) for x in after[:4]]
        assert zero == (3 if name in MISSED else 0)
        if name in MISSED:
            assert times[-1] == 300 and int(after[2]['right_count'])==int(after[1]['right_count'])
            assert after[2]['right_cps'] and all(not x['drop'] and x['err']==last['err'] for x in after)
            assert final['sides']==2 and all(x['encoder_valid'] for _,x in seq)
            assert len({(x['left_count'],x['right_count']) for x in after[2:]})==1
            print('  first joint zero +300 ms on both STM and ESP, right counts',delta)
        else:
            assert after[1]['right_cps'] and not after[1]['left_cps']
            assert all(not (x['left_cps'] or x['right_cps']) for x in after[2:])
        summary.append([name, final['phase'],final['reason'],delta,*(x['right_cps'] for x in after[:4]),
                        *(x['left_cps'] for x in after[:4]), zero+1, times[zero],
                        after[zero]['stm_t_ms']-first['stm_t_ms'],ms(seq[zero+2][0])])
        samples = ','.join(tel_literal(x) for x in after[:4])
        offsets = ','.join(map(str,times))
        calls.append(f'stop_case("{name}",(stm_telemetry_t[]){{{samples}}},(unsigned[]){{{offsets}}},'
                     f'{final.get("target",0)},{int(name in MISSED)});')
    host_tests(calls)
    return (('timeline.csv','run relative_sample pc_rx pc_from_stopping_ms esp_rx_ms esp_from_first_disarmed_ms uptime_ms stm_age_ms'.split()+KEYS, timeline),
            ('stop_comparison.csv',('run phase reason right_change_to_third r1 r2 r3 r4 l1 l2 l3 l4 '
             'first_zero_number esp_to_zero_ms stm_to_zero_ms pc_from_stopping_to_zero_ms').split(), summary))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run with Python assertions enabled.')
    tables = analyze()
    OUT.mkdir(exist_ok=True)
    for filename, header, rows in tables:
        with (OUT/filename).open('w', newline='') as out:
            csv.writer(out, lineterminator='\n').writerows([header,*rows])
