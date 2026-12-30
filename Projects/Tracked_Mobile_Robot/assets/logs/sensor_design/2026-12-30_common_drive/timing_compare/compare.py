"""Compare five saved carpet PI starts. No board, network or live monitor required."""
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path
from statistics import median
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent.parent / "2026-12-29_sensor_link_183"
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from wifi183 import decode_page, telemetry


def delta(xs):
    return [b-a for a, b in zip(xs, xs[1:])]


def stamp(s):
    return round(datetime.fromisoformat(s.replace('Z', '+00:00')).timestamp()*1000)


def fields(line):
    return dict(item.split('=', 1) for item in line if '=' in item)


def usb(z, prefix, wall):
    raw = z.read(prefix+'raw.bin').split(b'\n')
    for s in z.read(prefix+'rx.time').decode().splitlines():
        time, number = s.split()
        if not number.isdecimal():
            continue
        rx = stamp(time)-wall
        if abs(rx) > 30000:
            continue
        tag, *parts = raw[int(number)-1].decode().strip().split(',')
        row = fields(parts)
        if tag in ('CURRENT_ADC', 'K1', 'TEMP_AVG', 'ENC', 'IMU_GYRO'):
            key = {'ENC': 't_ms', 'IMU_GYRO': 'rx_ms'}.get(tag, 'ms')
            yield tag, int(row[key]), rx


def esp(z, prefix, web):
    t0 = web['status']['uptime_ms']
    stream, pages = {}, []
    for line in z.open(prefix+'wire.jsonl'):
        record = json.loads(line)
        if not record.get('body'):
            continue
        boot, now, last, events = decode_page(record['body'])
        if boot != web['boot']:
            continue
        if t0-20000 <= now < t0:
            pages.append((now, record['rtt_ms']))
        for idx, rx, text in events:
            if t0-20000 <= rx < t0+1000:
                assert stream.setdefault(idx, (rx, text)) == (rx, text)
    assert set(delta(list(stream))) == {1}
    assert stream and pages
    return pages, list(stream.values())


def samples(events, stm):
    groups = defaultdict(list)
    for rx, text in events:
        tag, *parts = text.split(',')
        if tag == 'T':
            boot, row = telemetry(parts)
            assert boot == stm
            ms = row['ms']
        elif tag == 'D183':
            assert int(parts[0]) == stm
            ms = int(parts[2])
        elif tag in ('K1', 'IMU_GYRO'):
            ms = int(fields(parts)['ms' if tag == 'K1' else 'rx_ms'])
        else:
            continue
        groups[tag].append((ms, rx, parts))
    return groups


def browser(web, trial, emit):
    events = web['events']
    req = [e for e in events if e['kind'] == 'request' and
           e['data']['op'] in ('TX1_HOLD', 'DV1_SET')]
    acks = {e['data']['q']:e for e in events if e['kind']=='ack'}
    def wait(r):
        a = acks.get(r['data']['q'])
        return a['ms']-r['ms'] if a and a['data']['accepted'] else None
    assert len(req) >= 4 and all(wait(r) is not None for r in req[:3])
    emit('web', 'first_3_refresh_ack', [wait(r) for r in req[:3]])
    emit('web', 'first_4_refresh_gap', delta([r['ms'] for r in req[:4]]))
    status = [e['data'] for e in events if e['kind']=='status' and e['ms']<500]
    state = [e['ms'] for e in events if e['kind']=='state' and e['ms']<500]
    emit('web', 'status_generation', delta([s['uptime_ms'] for s in status]))
    emit('web', 'state_arrival', delta(state))
    emit('web', 'stm_age_at_status', [s['stm_age_ms'] for s in status])
    print('request/accepted ACK', [(r['ms'],wait(r)) for r in req[:6]], 'state', state)
    sent = [e for e in trial['events'] if e.get('dv1') == 'SET']
    if not sent:
        return
    reply = {e['tx']: e['esp_rx_ms'] for e in trial['events']
             if e.get('dv1')=='FEEDBACK' and e['kind']=='A'}
    written = [e['esp_rx_ms'] for e in sent]
    latency = [reply[e['tx']]-e['esp_rx_ms'] for e in sent if e['tx'] in reply]
    emit('DV1', 'uart_record_gap', delta(written))
    emit('DV1', 'uart_record_to_accept_reply', latency)
    print('SET gaps', delta(written), 'ACKs', latency, 'remaining', [e['remaining_ms'] for e in sent])
    ws = [e['ws_rx_ms'] for e in trial['events'] if e.get('dv1') == 'WS_SET'
          and e['decision']=='accepted']
    if ws:
        queued = [tx-rx for tx,rx in zip(written,ws,strict=True)]
        emit('DV1', 'ws_to_uart_record', queued)
        print('ESP receive gaps', delta(ws), 'queue to write', queued)


def compare(z, prefix, web, trial, emit):
    status = web['status']
    t0, st0, stm = status['uptime_ms'], status['stm_t_ms'], status['pair41']['stm']
    assert (trial['esp_boot'],trial['stm_boot']) == (web['boot'],stm)
    print('boot',web['boot'], 'seconds',web['initial']['seconds'],'cap',web['initial']['cap'])
    data = defaultdict(list)
    for tag, ms, rx in usb(z, prefix[0], stamp(web['utc'])):
        if st0-20000 <= ms < st0:
            data[tag].append((ms,rx))
    assert set(data) == {'CURRENT_ADC','K1','TEMP_AVG','ENC','IMU_GYRO'}
    for tag in sorted(data):
        ms, rx = zip(*data[tag])
        assert len(ms) == (20 if tag == 'TEMP_AVG' else 200)
        emit('usb20',tag+'_source',delta(ms))
        emit('usb20',tag+'_arrival',delta(rx))
    pages, stream = esp(z, prefix[1], web)
    emit('http20','track183_rtt',[p[1] for p in pages])
    emit('http20','page_interval',delta([p[0] for p in pages]))
    print('peak HTTP RTT and relative page ms',max((r,t-t0) for t,r in pages))
    idle = samples([(rx,line) for rx,line in stream if rx<t0],stm)
    assert all(fields(p)['state']=='BOTH_HIGH' for _,_,p in idle['K1'])
    assert all(p[8:10]==['0','0'] and p[2]=='MATCH' for _,_,p in idle['T'])
    # The browser saved its latest ESP snapshot before RUN. It is not a key timestamp.
    # Use the first trial trace for the active window and include the previous arrival.
    start = trial['events'][0]['esp_rx_ms']
    assert t0 <= start <= t0+100
    before = samples([(rx,line) for rx,line in stream if rx<start],stm)
    active = [(rx,line) for rx,line in stream if start<=rx<start+500]
    observed = samples([(rx,line) for rx,line in stream if rx>=start],stm)
    commands = {}
    base = trial['base']
    for ms, _, parts in observed['T']:
        tx, age = int(parts[6]), int(parts[7])
        if age!=0xffffffff and 0<=tx-base<32:
            assert commands.setdefault(tx-base,ms-age)==ms-age
    # Missing sequence numbers cannot be interpolated from 100 ms TEL.
    floor = 1 if 'dv1_begin' in trial else 4
    gaps = [commands[i]-commands[i-1] for i in commands if i>floor and i-1 in commands]
    emit('stm', 'observed_adjacent_command_gap', gaps)
    print('STM relative seq / timestamp',commands, 'adjacent gaps',gaps)
    for tag, seq in observed.items():
        group = before[tag][-1:]+seq
        gaps = delta([s for s,_,_ in group])
        assert len(gaps) >= 8
        if tag == 'IMU_GYRO':
            print('IMU source range',min(gaps),max(gaps))
        else:
            assert set(gaps) == {100}
        print(tag, 'ESP arrivals from the first trial record', [rx-start for _,rx,_ in seq[:6]])
    print('pair states', [parts[2] for _,_,parts in observed['T']])
    print('first 500 ms',Counter(line.split(',')[0] for _,line in active))
    for label, group in [('esp20',idle), ('esp500',samples(active,stm))]:
        for tag in ('T','K1','IMU_GYRO','D183'):
            entries = group[tag]
            if label == 'esp500':
                entries = before[tag][-1:]+entries
            ms, rx, parts = zip(*entries)
            emit(label,tag+'_source',delta(ms))
            emit(label,tag+'_arrival',delta(rx))
            if tag=='T':
                assert all(len({p[i] for p in parts}) == 1 for i in (16,17))
            if tag=='D183':
                assert len({p[-2] for p in parts}) == 1
        k1 = {s:r for s,r,_ in group['K1']}
        emit(label,'D183_after_K1',[r-k1[s] for s,r,_ in group['D183'] if s in k1])
    browser(web,trial,emit)


def recorder_control(emit):
    """Same firmware and boot, last 40 s in each idle recording, successful pages only."""
    boot = 1519477193
    with ZipFile(HERE.parent/'k1_stream/capture.zip') as z:
        for mode in ('wifi', 'shared'):
            pages = []
            for row in map(json.loads,z.open(mode+'/wire.jsonl')):
                if 'body' in row:
                    b,now,_,events = decode_page(row['body'])
                    if b == boot:
                        pages.append((now,row['rtt_ms'],events))
            selected = [p for p in pages if pages[-1][0]-p[0] < 40000]
            lines = [text for _,_,events in selected for _,_,text in events]
            assert {fields(x.split(','))['state'] for x in lines if x.startswith('K1,')} == {'BOTH_LOW'}
            assert {x.split(',')[6] for x in lines if x.startswith('T,')} == {'ESTOP_ACTIVE'}
            emit(boot,'control40',mode+'_rtt',[p[1] for p in selected])


def main():
    header = ['window','channel','n_intervals_or_values','median_ms','p95_ms','max_ms']
    groups = [OLD/'pi_fixed15_right', OLD/'pivot_video',
              HERE.parent/'browser_pi_01', HERE.parent/'browser_pi_02']
    common, records = None,[]
    def record(boot, window, key, values):
        if not values:
            return
        ordered = sorted(values)
        n = len(ordered)
        records.append([boot,window,key,n,median(ordered),
                        ordered[math.ceil(.95*n)-1],max(ordered)])

    for folder in groups:
        with ZipFile(folder/'capture.zip') as z:
            assert z.testzip() is None
            old = folder.parent == OLD
            names = [f.name for f in folder.glob('TMR_TRK*.json')] if old else z.namelist()
            def read(name):
                return json.loads((folder/name).read_bytes() if old else z.read(name))
            for name in sorted(n for n in names if n.startswith('TMR_TRK')):
                web = read(name)
                config = {k:v for k,v in web['initial'].items() if k not in ('seconds','cap')}
                common = common or config
                assert config == common
                trials = [f.name for f in folder.glob('trial-*.json')] if old else names
                match, = [n for n in trials if n.startswith(f"trial-{web['boot']}-")]
                def emit(window, key, values):
                    record(web['boot'],window,key,values)
                compare(z, ('usb/','wifi/') if old else ('',''),web,read(match),emit)
    assert len({r[0] for r in records})==5
    recorder_control(record)
    with (HERE/'metrics.csv').open('w',newline='') as file:
        writer = csv.writer(file,lineterminator='\n')
        writer.writerow(['esp_boot']+header)
        writer.writerows(records)


if __name__ == '__main__':
    main()
