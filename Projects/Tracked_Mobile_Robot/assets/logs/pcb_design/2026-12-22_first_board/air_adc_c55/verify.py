"""Check the C-55 USB-only Run evidence offline. No board access, build or flash."""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[4]
CAP = HERE / 'install'
sys.path.insert(0, str(PROJECT/'04_PC_Serial_Control/tools'))
from monitor_c46 import Monitor, diagnostics, replay

if not __debug__:
    sys.exit('Run without -O')
build = json.loads((HERE/'build.json').read_text())
for name, digest in build['checked_sources'].items():
    source = subprocess.check_output(['git', 'show', build['checked_revision']+':./'+name], cwd=PROJECT)
    assert sha256(source).hexdigest() == digest, name
assert not (build['errors'] or build['warnings'])
assert set(build['compilation']) == {'main.c', 'uart_mvp_protocol.c'}
for unit in build['compilation'].values():
    assert '-DTMR_AIR48_ENABLED=1' in unit['defines'] and unit['TMR_AIR48_ENABLED'] == 1
assert build['elf']['TMR_AIR48_ENABLED'] == 1
assert 'k1_service_poll' in build['elf']['calls']['air48_capture']

raw = (CAP/'raw.bin').read_bytes()
with gzip.open(CAP/'reads.time.gz','rt') as chunks:
    assert sum(int(x.split()[1]) for x in chunks) == len(raw)
times = (CAP/'rx.time').read_text().splitlines()
assert times[0].startswith('opened ') and times[-1].startswith('closed ')
lines = [x+b'\n' for x in raw.split(b'\n')[:-1]]
assert len(lines) == len(times)-2
assert raw.rsplit(b'\n', 1)[1] == b'IMU_'  # live logger stopped mid-packet
rows, full = replay(CAP)
assert len(rows) == 2951 and full.issues == 3 and full.problem == 'trailing partial USB record'
assert rows[-1]['issues'] == 2
first, = [i for i, x in enumerate(lines) if x.startswith(b'ENC_SELF_TEST,')]
assert lines[first] == b'ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n'
assert lines[first-2].startswith(b'IMU_START,v=45,try=1,ms=221,result=set_tx_ok,')
assert lines.count(lines[first-2]) == 2  # delayed replay for a late host
assert not any(x.startswith(b'AIR48,') for x in lines)
m = Monitor()
adc = []
for i in range(first, len(lines)):
    at, n = times[i+1].split()
    assert int(n) == i+1 and lines[i].endswith(b'\r\n')
    row = m.usb(at, lines[i])
    if row:
        adc.append(row)
assert not m.issues and m.pending is None, m.problem
assert len(adc) == 1021 and adc[0]['k1'] == 'PENDING'
for i,r in enumerate(adc,1):
    assert (r['seq'],r['ms']) == (i,234+100*i)
    assert i == 1 or r['k1'] == 'BOTH_LOW'
    assert r['usb_err'] == 0
enc = [x for x in lines[first:] if x.startswith(b'ENC,')]
assert len(enc) == 1021 and all(x.startswith(f'ENC,seq={i},'.encode()) and
    x.endswith(b'tim3=32768,tim5=2147483648\r\n') for i,x in enumerate(enc,1))
diag = diagnostics(lines[first:])
assert len(diag) == 102 and all(not any(row[k] for k in ('err','lost','irq','ring')) for row in diag)
gyro = [x[2:] for x in m.gyro_records]
assert len(gyro) == 1017 and all((b[1]-a[1]) % 256 == 1 and 0 < b[0]-a[0] < 300
                               for a,b in zip(gyro,gyro[1:]))
volt = {(r['seq'],r['ms'],round(r['j7_v']*1e6),round(r['j8_v']*1e6),r['k1']) for r in adc}
http = [json.loads(x) for x in (CAP/'status.jsonl').read_text().splitlines()]
assert len({r['boot_id'] for r in http}) == 1
assert http[0]['pair41']['state'] == 'MATCH'
start, = [i for i in range(1,len(http)) if http[i]['stm_t_ms'] < http[i-1]['stm_t_ms']]
post = http[start:]
assert len(post) == 679 and len(http) == 1999
assert sum('temp_ms' in r for r in adc) == 102
assert sum(r['k1'] is not None for r in post) == 678
assert sum(r['gyro'] is not None for r in post) == 677
for r in post:
    assert r['stm_connected'] and not r['stm_stale'] and r['reason']=='ESTOP_ACTIVE'
    assert r['pair41']['mode']=='AIR048' and r['pair41']['state']=='RESTART'
    assert r['encoder_valid'] and not r['encoder_arm_valid']
    assert all(int(r[k]) == 0 for k in ('left_pwm','right_pwm','left_cps','right_cps',
               'left_count','right_count','err','drop'))
    if r['k1']:
        assert r['k1']['valid'] and r['k1']['state']=='BOTH_LOW'
        assert tuple(r['k1'][k] for k in ('seq','ms','j7_uv','j8_uv','state')) in volt
    if r['gyro']:
        assert tuple(r['gyro'][k] for k in ('rx_ms','seq','x_mrad_s','y_mrad_s','z_mrad_s')) in gyro
print('USB',first+1,len(adc),'ADC pairs,',len(enc),'encoder,',len(gyro),'gyro,',len(diag),'diagnostics,',
      sum('temp_ms' in r for r in adc),'temperature pairs')
print('HTTP',Counter(r['pair41']['state'] for r in http), 'post-Run voltage / gyro matches',
      sum(r['k1'] is not None for r in post), sum(r['gyro'] is not None for r in post))
