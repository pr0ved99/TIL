"""Offline timing audit for browser_pi_04. No cross-clock subtraction."""
from itertools import pairwise
import json
from statistics import median
from zipfile import ZipFile

from review import HERE, decode_page, wireless


def gaps(values):
    return [b - a for a, b in pairwise(values)]


def show(label, values, deadline=None):
    """A deadline here is the first invalid integer, not the planned period."""
    values = list(values)
    assert values and min(values) >= 0
    hits = '-' if deadline is None else str(sum(x >= deadline for x in values))
    print(f'{label:31} {len(values):5} {min(values):5} {median(values):6g} {max(values):5} {hits:>4}')


def web_times(web):
    events = web['events']
    def entries(kind):
        return [e for e in events if e['kind'] == kind]

    req = {e['data']['q']: e for e in entries('request')}
    ack = {e['data']['q']: e for e in entries('ack')}
    assert req[19]['data']['op'] == 'RELEASE' and set(req) - set(ack) == {19}
    assert [q for q in ack if not ack[q]['data']['accepted']] == [18]
    rtt = {q: e['ms'] - req[q]['ms'] for q, e in ack.items()}
    show('browser RUN reply', [rtt[1]], 150)
    show('browser SET accepted', (rtt[q] for q in range(2, 18)), 150)
    show('browser SET rejected', [rtt[18]], 150)
    show('browser state interval', gaps(e['ms'] for e in entries('state')), 200)
    show('browser SET send interval', gaps(req[q]['ms'] for q in range(2, 18)))
    statuses = [e['data'] for e in entries('status')]
    show('status TEL age', (s['stm_age_ms'] for s in statuses), 250)
    show('status K1 age', (s['k1']['age_ms'] for s in statuses), 300)
    show('status gyro age', (s['gyro']['age_ms'] for s in statuses), 251)
    show('pair age during STALE', (s['pair41']['age_ms'] for s in statuses
                                    if s['pair41']['state'] == 'STALE'), 300)
    assert statuses[-1]['pair41']['state'] == 'CANCEL'
    assert web['result'] == '정지 미확인 · link_inputs'
    print('browser stop to result', entries('end')[0]['ms'] - entries('stop')[0]['ms'])


def drive_times(trial, tel, web):
    def select(kind):
        return [e for e in trial['events'] if e.get('dv1') == kind]

    begin, = select('BEGIN')
    sent = select('SET')
    accepted = [e for e in select('WS_SET') if e['decision'] == 'accepted']
    reply = {e['tx']: e for e in select('FEEDBACK') if e['kind'] == 'A'}
    assert len(reply) == 16 and len(accepted) == len(sent) == 16
    assert [e['target_seq'] for e in sent if e['tx'] not in reply] == [16]
    assert [e['target_seq'] for e in accepted] == [e['target_seq'] for e in sent]
    show('ESP WS accepted RX interval', gaps(e['ws_rx_ms'] for e in accepted), 200)
    show('ESP WS RX to UART record', (b['esp_rx_ms'] - a['ws_rx_ms']
                                       for a, b in zip(accepted, sent, strict=True)))
    show('ESP UART SET interval', gaps(e['esp_rx_ms'] for e in sent))
    # Browser source age is zero. At formatting the ESP deducts ticket age + 2.
    show('ticket age at SET format', (200 - e['remaining_ms'] - 2 for e in sent), 150)
    show('SET remaining at ESP', (e['remaining_ms'] for e in sent))
    show('ACK to next SET (hold)', (e['hold_ms'] for e in sent), 200)
    def delay(e):
        return reply[e['tx']]['esp_rx_ms'] - e['esp_rx_ms']

    show('BEGIN record to ACK', [delay(begin)], 150)
    show('SET record to matched ACK', (delay(e) for e in sent[:-1]), 150)
    # The timestamp of the next rejected WS input bounds the observation.
    rejected, = [e for e in select('WS_SET') if e['decision'] == 'owner']
    print('SET16 to rejected WS RX', rejected['ws_rx_ms'] - sent[-1]['esp_rx_ms'])
    armed = [r for r in tel if r['state'] == 'ARMED']
    ticks = {r['last_seq'] - trial['base']: r['ms'] - r['command_age_ms'] for r in armed}
    pair = web['status']['pair41']
    assert pair['state'] == 'MATCH' and pair['stm'] == trial['stm_boot']
    assert next(e['data']['pair41']['ms'] for e in web['events'] if e['kind'] == 'status') == pair['ms']
    received = web['status']['uptime_ms'] - pair['age_ms']
    show('ESP S41 RX to BEGIN record', [begin['esp_rx_ms'] - received], 110)
    show('STM S41 to BEGIN accepted', [ticks[0] - pair['ms']], 150)
    show('STM command age, armed TEL', (r['command_age_ms'] for r in armed), 300)
    show('STM consecutive SETs only', (t - ticks[q-1] for q, t in ticks.items()
                                         if q > 1 and q-1 in ticks))
    end = trial['stm_result']
    assert end['gd_reason'] == 'apply_late' and end['gd_updates'] == 1
    print('STM BEGIN to PWM, PWM duration', end['gd_on'] - ticks[0], end['gd_off'] - end['gd_on'])
    zeros = [r['ms'] for r in tel if r['ms'] > end['gd_off'] and not any(
        r[k] for k in ('left_pwm_permille', 'right_pwm_permille', 'left_cps', 'right_cps'))]
    print('first two zero TELs after off', [t - end['gd_off'] for t in zeros[:2]])


def sensor_times(wire):
    """History times mark ESP logging. STM times come from the message itself."""
    for tag, limit in [('T', 250), ('K1', 300), ('IMU_GYRO', 251), ('D183', None)]:
        show(tag + ' ESP RX interval', gaps(t for t, msg in wire.values()
                                             if msg.startswith(tag + ',')), limit)
    latest = {}
    offset, enc_age, k1 = [], [], []
    for _, line in wire.values():
        parts = line.split(',')
        if parts[0] == 'T':
            latest['tel'] = int(parts[4])
            assert parts[11] == '1'
            enc_age.append(latest['tel'] - int(parts[12]))
        elif parts[0] == 'K1':
            data = dict(x.split('=') for x in parts[1:])
            latest['k1'] = int(data['ms'])
            k1.append((int(data['seq']), latest['k1']))
        else:
            continue
        if len(latest) == 2:
            offset.append(abs(latest['tel'] - latest['k1']))
    show('TEL encoder age', enc_age, 21)
    show('TEL vs K1 on each arrival', offset, 300)
    show('K1 STM sample interval', gaps(ms for _, ms in k1))
    show('gyro STM sample interval', gaps(int(msg.split(',')[1].split('=')[1])
                                         for _, msg in wire.values() if msg.startswith('IMU_GYRO,')))
    assert all(b-a == 1 and y-x == 100 for (a, x), (b, y) in pairwise(k1))


def startup_times(z):
    # Keep the recorder boundaries separate. The one reset inside a segment
    # is identified by a backwards jump in the STM clock, on the SAME ESP.
    for prefix, boot in [('post_run/', 2618847522), ('cold/', 1644554784), ('', 1644554784)]:
        wire = {}
        for line in z.open(prefix + 'wire.jsonl'):
            page = json.loads(line)
            if not page.get('body'):
                continue
            b, _, _, records = decode_page(page['body'])
            if b == boot:
                for idx, tick, msg in records:
                    assert wire.setdefault(idx, (tick, msg)) == (tick, msg)
        assert list(wire) == list(range(min(wire), max(wire) + 1))
        print(prefix or 'before ESP restart', boot)
        resets = [i for (_, t), (i, u) in pairwise((i, int(msg.split(',')[4]))
                  for i, (_, msg) in wire.items() if msg.startswith('T,')) if t > u]
        assert resets == ([] if prefix else [7489])
        for tag, limit in [('T,', 250), ('K1,', 300), ('IMU_GYRO,', 251)]:
            pairs = [(i, t) for i, (t, msg) in wire.items() if msg.startswith(tag)]
            spans = [(b-a, any(i < r <= j for r in resets))
                     for (i, a), (j, b) in pairwise(pairs)]
            show(tag + ' outside restart', (ms for ms, reset in spans if not reset), limit)
            if resets:
                show(tag + ' across restart', (ms for ms, reset in spans if reset), limit)
        if resets:
            ages = [r['stm_age_ms'] for r in map(json.loads, z.open('status.jsonl'))
                    if r['boot_id'] == boot]
            show('status TEL age incl. reset', ages, 501)


def diagnostics(z):
    # The USB recorder stayed open across a board reset. Start at the new
    # encoder epoch, not at the first occurrence of a given millisecond.
    lines = z.read('raw.bin').decode('ascii', 'replace').splitlines()
    start, = [i for i, line in enumerate(lines) if line.startswith('ENC,seq=1,')]
    def records(tag):
        return [dict(v.split('=') for v in line.split(',')[1:])
                for line in lines[start:] if line.startswith(tag + ',')]

    link, errors = records('SENSOR_LINK'), records('LINK_ERR')
    print('STM cumulative poll/encoder gap maxima',
          *(max(int(r[k]) for r in link) for k in ('poll_max_ms', 'enc_max_ms')))
    assert all(int(r[k]) == 0 for r in errors for k in ('err', 'tx', 'lost'))
    print('STM last LINK_ERR snapshot', errors[-1]['ms'])
    for prefix in ('post_run/', 'cold/', ''):
        log = z.read(prefix + 'wifi.log').decode().splitlines()
        assert all(line.endswith(' timed out') for line in log)
        print(prefix or 'trial file', 'status HTTP timeouts', len(log))
        pages = list(map(json.loads, z.open(prefix + 'wire.jsonl')))
        for page in pages:
            if 'error' in page:
                print('history HTTP', page['at'], page['error'], page['rtt_ms'])
        show('successful history HTTP', (p['rtt_ms'] for p in pages if p.get('body')))
        if not prefix:
            show('drive boot history HTTP', (p['rtt_ms'] for p in pages
                                              if p.get('body', '').startswith('W183,1,3779865176,')))


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run without -O to keep capture checks enabled')
    with ZipFile(HERE / 'capture.zip') as archive:
        web = json.loads(archive.read('TMR_TRK183_1798647212135.json'))
        trial, wire, tel = wireless(archive, web['boot'])
        print(f'{"elapsed ms":31}     n   min median   max hits')
        web_times(web)
        drive_times(trial, tel, web)
        print('BEGIN through R183')
        first, last = trial['events'][0], trial['events'][-1]
        assert first['dv1'] == 'BEGIN' and last['gd_reason'] == 'apply_late'
        sensor_times({i: v for i, v in wire.items() if first['stream_id'] <= i <= last['stream_id']})
        print('full continuous history on drive boot')
        sensor_times(wire)
        startup_times(archive)
        diagnostics(archive)
