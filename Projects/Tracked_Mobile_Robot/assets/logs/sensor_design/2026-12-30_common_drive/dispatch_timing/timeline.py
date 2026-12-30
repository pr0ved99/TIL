"""Bound the ESP32 SET dispatch tick using saved DV1 traffic. No hardware I/O."""
import csv
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[4]
sys.path.insert(0, str(PROJECT / "04_PC_Serial_Control/tools"))
from wifi183 import decode_page, telemetry


def capture(name):
    with ZipFile(HERE.parent / name / 'capture.zip') as z:
        def saved(prefix):
            path, = [n for n in z.namelist() if n.startswith(prefix)]
            return json.loads(z.read(path))

        web, trial = saved('TMR_TRK'), saved('trial-')
        assert trial['esp_boot'] == web['boot'] and trial['stm_boot'] == web['stm']
        assert web['control'] == trial['dv1_begin']['control']
        first, last = trial['events'][0]['stream_id'], trial['events'][-1]['stream_id']
        stream = {}
        for page in map(json.loads, z.open('wire.jsonl')):
            if 'body' not in page:
                continue
            boot, _, _, events = decode_page(page['body'])
            if boot == web['boot']:
                for idx, ms, text in events:
                    if first <= idx <= last:
                        assert stream.setdefault(idx, (ms, text)) == (ms, text)
        assert sorted(stream) == list(range(first, last+1))
        for event in trial['events']:
            ms, text = stream[event['stream_id']]
            assert event['esp_rx_ms'] == ms
            if 'wire' in event:
                assert text == f"DV,{trial['base']}," + event['wire']
    return web, trial, stream


def snapshots(web):
    # status_json() runs before the matching pv_snapshot() in the WS pump.
    tickets = {}
    for prev, state in zip(web['events'], web['events'][1:]):
        if state['kind'] == 'state' and state['data'].get('k44'):
            assert prev['kind'] == 'status' and prev['data']['boot_id'] == web['boot']
            tickets[state['data']['k44']] = prev['data']['uptime_ms']
    for event in web['events']:
        if event['kind'] == 'request' and event['data']['op'] == 'DV1_SET':
            ticket = int(re.search(r',k=(\d+),', event['data']['frame'])[1])
            yield event['data']['q'], ticket, tickets[ticket]


def reconstruct(name, checker):
    web, trial, stream = capture(name)
    events = trial['events']
    offers = list(snapshots(web))
    accepted = {e['target_seq']: e for e in events
                if e.get('dv1') == 'WS_SET' and e['decision'] == 'accepted'}
    replies = {e['reply_seq']: e for e in events
               if e.get('dv1') == 'FEEDBACK' and e['kind'] == 'A'}
    targets = [e for e in events if e.get('dv1') == 'SET']
    observed = {}
    prior_uart = {}
    for idx in sorted(stream):
        ms, text = stream[idx]
        tag = text.split(',')[0]
        if tag in ('T', 'K1', 'IMU_GYRO', 'D183'):
            prior_uart[idx] = (tag, ms)
        if tag == 'T':
            stm, row = telemetry(text.split(',')[1:])
            assert stm == web['stm']
            age = row['command_age_ms']
            seq = row['last_seq'] - trial['base']
            if age < 300 and 1 <= seq <= len(targets):
                when = row['ms'] - age
                assert observed.setdefault(seq, when) == when

    # The browser source has no ROS age. Every recorded hold is positive.
    # ACK capture precedes the ACK history entry. The UART task cannot parse
    # any other incoming line between sampling 'now' and recording its write.
    payload = [trial['dv1_begin']['wire'], str(len(targets))]
    rows = []
    for seq, tx in enumerate(targets, 1):
        assert tx['owner'] == 'browser' and seq == tx['target_seq']
        reply = replies[tx['ack']]
        assert reply['tx'] + 1 == tx['tx'] and reply['accepted_seq'] == seq - 1
        q, ticket, status = offers[seq-1]
        ws = accepted.get(seq)
        if ws:
            assert ws['q'] == q and ws['decision_ms'] == 0
        prev = max(i for i in prior_uart if i < tx['stream_id'])
        tag, prior = prior_uart[prev]
        hold, remaining = tx['hold_ms'], tx['remaining_ms']
        assert hold > 0
        elapsed = 200 - remaining - 2
        lo = max(prior, status + elapsed, ws['esp_rx_ms'] if ws else 0)
        hi = min(tx['esp_rx_ms'], reply['esp_rx_ms'] + hold + 2)
        assert lo <= hi
        rows.append(dict(run=name, seq=seq, ticket=ticket, status=status,
                         ws=ws['ws_rx_ms'] if ws else '', prior_tag=tag, prior=prior,
                         ack_log=reply['esp_rx_ms'], hold=hold, remaining=remaining,
                         dispatch_min=lo, dispatch_max=hi, write_log=tx['esp_rx_ms'],
                         issued_min=lo-elapsed, issued_max=hi-elapsed,
                         stm_accept=observed.get(seq, '')))
        payload += [reply['wire'], tx['wire'], f"{lo} {hi} {status} {reply['esp_rx_ms']}"]
    last = max(observed)
    assert last in (3, 4) and last-1 in observed
    end = trial['stm_result']
    assert end['gd_reason'] == 'target_expired' and end['gd_on'] == 0
    payload += [f"{last} {observed[last-1]} {observed[last]} {end['gd_end']}"]
    if last == 4:
        # Stop this comparison if the source identities or bounds ever change.
        four, five = rows[-2:]
        assert four['dispatch_min'] == four['dispatch_max'] == 48765
        assert five['dispatch_min'] == five['dispatch_max'] == 48864
        assert five['ws'] - five['ack_log'] == 51
        assert five['dispatch_min'] - five['ws'] == 17
        assert five['write_log'] - five['dispatch_min'] == 1
        payload += [str(five['ws'])]
    subprocess.run([checker], input='\n'.join(payload)+'\n', text=True, check=True)
    return rows


def main():
    with TemporaryDirectory() as tmp:
        exe = Path(tmp) / 'timing'
        subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-DTMR_TRACK183_ENABLED=1', '-I', PROJECT / '03_Firmware/shared',
                        HERE / 'timing.c', '-o', exe], check=True)
        rows = reconstruct('browser_pi_01', exe) + reconstruct('browser_pi_02', exe)
    with (HERE / 'timing.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=rows[0].keys(), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


if __name__ == '__main__':
    main()
