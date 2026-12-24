"""Check a C-41 USB session against ESP32 status from the same session."""
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import statistics
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / '04_PC_Serial_Control/tools'))
from export_sensor_link import export


def check_panel(bin_path, rows, build):
    """Replay the recorded HTTP payloads offline. No connection to the vehicle."""
    import time
    sys.path.insert(0, str(HERE.parents[4] / '03_Firmware/tests/esp_duty_browser_candidate'))
    from browser import Chrome

    data = bin_path.read_bytes()
    image = next(a for a in build['artifacts'] if a['name'] == bin_path.name)
    assert sha256(data).hexdigest() == image['sha256'], 'use the original C-41 BIN'
    start = data.rfind(b'<!doctype html>', 0, data.index('K1 전압 관측 · C-41'.encode()))
    assert start >= 0
    html = data[start:data.index(b'\0', start)]
    assert sha256(html).hexdigest() == build['esp_page']['sha256']
    stub = """<script>
      window.sent=[];
      window.WebSocket=class {
        static OPEN=1;
        constructor(){window.peer=this;this.readyState=1;this.bufferedAmount=0}
        send(s){sent.push(s)} close(){}
      };
      window.view=()=>document.getElementById('k-link').textContent;
      window.feed=x=>peer.onmessage({data:JSON.stringify(x)});
    </script>"""
    with TemporaryDirectory() as tmp, Chrome(Path(tmp)) as chrome:
        chrome.page(html.decode().replace('<script>', stub+'<script>', 1))
        js = chrome.evaluate
        js("peer.onopen()")
        ok = js("""(rows=>rows.every(r=>{
            feed(r);
            const text=id=>document.getElementById(id).textContent;
            return view().includes("센서 전용 · 구동 차단 · 양쪽 확인") &&
                view().includes('STM '+r.pair41.stm+' / ESP '+r.boot_id) &&
                text('k-state')==='전단·후단 저전압' &&
                text('k-up')===(r.k1.j7_uv/1e6).toFixed(3)+' V' &&
                text('k-down')===(r.k1.j8_uv/1e6).toFixed(3)+' V';
        }))(""" + json.dumps(rows) + ")")
        assert ok and js("sent.every(s=>s==='HELLO')")
        print(chrome.version, len(rows), 'offline panel updates:', js("view()"))
        time.sleep(.35)
        assert '양쪽 확인' not in js('view()')
        assert '양쪽 확인' not in js(f"feed({json.dumps(rows[-1])});view()")
        print('Expired badge stayed off after a repeated sample')


def check_status(samples):
    build = json.loads((HERE / 'build.json').read_text())
    page = json.loads((HERE / 'page.json').read_text())
    assert page['matches_bin'] and page['size'] == build['esp_page']['bytes']
    assert page['sha256'] == build['esp_page']['sha256']
    rows = list(map(json.loads, (HERE / 'status.jsonl').read_text().splitlines()))
    new = [r for r in rows if 'pair41' in r]
    assert new and new == rows[-len(new):], 'C-41 status missing or interrupted'
    old = rows[:-len(new)]
    assert len(old) == 87 and len(new) == 189
    assert len({r['boot_id'] for r in old}) == 1 and old[0]['boot_id'] != page['boot_id']
    assert sum(r['stm_stale'] for r in old) == 27
    errors = (HERE / 'wifi.log').read_text().splitlines()
    assert len(errors) == 16 and all('timed out' in event and
        old[-1]['local_time'] < event.split()[0] < new[0]['local_time'] for event in errors)
    assert new[-1]['uptime_ms'] - new[0]['uptime_ms'] == 28300
    print('prior statuses',len(rows)-len(new),'C-41 statuses',len(new))
    print(Counter((r['startup_state'],r['pair41']['state']) for r in new))
    print('max pair / TEL / K1 age (ms)',max(r['pair41']['age_ms'] for r in new),
          max(r['stm_age_ms'] for r in new),max(r['k1']['age_ms'] for r in new))
    assert len({r['pair41']['stm'] for r in new}) == 1
    for r in new:
        assert r['boot_id'] == page['boot_id'] and r['boot_id']
        assert r['startup_state'] == 'READY' and r['startup_reason'] == '-'
        assert r['stm_connected'] and not r['stm_stale'] and r['stm_age_ms'] < 250
        p = r['pair41']
        assert p['state'] == 'MATCH' and p['mode'] == 'SENSOR' and p['drive'] is False
        assert p['stm'] and 0 <= p['age_ms'] < 300
        assert r['state'] == 'FAULT' and r['reason'] == 'ESTOP_ACTIVE' and r['encoder_valid']
        assert r['left_count'] == r['right_count'] == '0'
        assert all(r[k] == 0 for k in ('err','drop','left_pwm','right_pwm',
                                      'left_cps','right_cps','vx_mmps','w_mradps'))
        k = r['k1']
        assert k['valid'] and 0 <= k['age_ms'] < 100
        a = samples[k['seq']]
        assert a['board_ms'] == k['ms']
        assert all(a[field] == k[field] for field in ('j7_uv','j8_uv','state','reason'))
    stamps = [r['pair41']['ms'] for r in new]
    assert len(set(stamps)) == 143
    assert all(b-a in (0, 200) for a,b in zip(stamps,stamps[1:]))
    assert all(b['k1']['seq'] > a['k1']['seq'] for a,b in zip(new,new[1:]))
    print(len(set(stamps)), 'distinct STM timestamps, all K1 matched')
    if len(sys.argv) == 2:
        check_panel(Path(sys.argv[1]), new, build)


def check_usb():
    raw = (HERE / 'raw.bin').read_bytes()
    with gzip.open(HERE / 'reads.time.gz', 'rt') as reads:
        assert sum(int(line.split()[1]) for line in reads) == len(raw)
    times = (HERE / 'rx.time').read_text().splitlines()
    assert times[0].startswith('opened ') and times[-1].startswith('closed ')
    assert [int(t.split()[1]) for t in times[1:-1]] == list(range(1, raw.count(b'\n')+1))
    starts = [m.start() for m in re.finditer(b'ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n',raw)]
    print('self-test marker lines', [raw.count(b'\n',0,k)+1 for k in starts])
    assert [raw.count(b'\n', 0, pos) + 1 for pos in starts] == [3, 224]
    data = raw[starts[-1]:]
    print('last USB boot',len(data),'bytes')
    assert data.isascii() and data.endswith(b'\r\n')
    gyro = re.findall(rb'^IMU_GYRO,rx_ms=(\d+),seq=(\d+),x_mrad_s=-?\d+,y_mrad_s=-?\d+,z_mrad_s=-?\d+\r$',data,re.M)
    assert data.count(b'IMU_GYRO,') == len(gyro) == 439
    assert gyro[:2] == [(b'40', b'63'), (b'127', b'83')]
    assert all((int(b[1])-int(a[1])) % 256 == 1 for a,b in zip(gyro[1:],gyro[2:]))
    print('Gyro report sequence jumped 63 -> 83 at boot, then continuous')
    enc = re.findall(rb'^ENC,seq=(\d+),t_ms=\d+,tim3=(\d+),tim5=(\d+)\r$',data,re.M)
    assert [int(v[0]) for v in enc] == list(range(1,len(enc)+1))
    assert {v[1:] for v in enc} == {(b'32768',b'2147483648')}
    assert data.count(b'ENC,') == len(enc)
    assert data.count(b'SENSOR_LINK,') == data.count(b'imu=OK,usb_err=0\r\n') > 0
    with TemporaryDirectory() as tmp:
        f = Path(tmp) / 'last.bin'
        f.write_bytes(data)
        sensor = export(f,f.with_name('sensors.csv'))
        diag = export(f, f.with_name('uart.csv'), diag=True)
        for filename in ('sensors.csv', 'uart.csv'):
            assert f.with_name(filename).read_text() == (HERE / filename).read_text()
    temp = [a for a in sensor if a['observed_blocks']==10]
    print(len(enc),'stationary ENC,',len(sensor),'sensor pairs,',len(temp),'NTC windows,',len(diag),'LINK_ERR')
    assert (len(enc), len(sensor), len(temp), len(diag)) == (438, 438, 43, 43)
    assert diag and all(not v for t in diag for k,v in t.items() if k!='ms')
    assert [a['seq'] for a in sensor] == list(range(1,len(sensor)+1))
    assert all(b['board_ms']-a['board_ms']==100 for a,b in zip(sensor,sensor[1:]))
    assert [a['state'] for a in sensor] == ['PENDING']+['BOTH_LOW']*(len(sensor)-1)
    assert [a['seq'] for a in temp]==list(range(10,len(sensor)+1,10))
    for key in ('j7_uv','j8_uv','pc0_pin_v','pc1_pin_v','pc2_bench_c','pc3_bench_c'):
        values=[float(a[key]) for a in (temp if key.endswith('_c') else sensor)]
        print(key,'min mean max',min(values),round(statistics.mean(values),6),max(values))
    return {a['seq']:a for a in sensor}


if __name__ == '__main__':
    if len(sys.argv) > 2:
        raise SystemExit("Usage: replay.py [esp32_wifi_link.bin]")
    if not __debug__:
        raise SystemExit('Run without -O')
    for entry in (HERE/'SHA256SUMS').read_text().splitlines():
        digest, name = entry.split()
        assert sha256((HERE/name).read_bytes()).hexdigest()==digest,name
    check_status(check_usb())
