"""One passive bench recording, or a local status lookup with no device access."""
import argparse
from collections import deque
from datetime import datetime
from ipaddress import IPv4Address
import json
from pathlib import Path
import subprocess
import sys

from observe import record


def zero(x, fields):
    return all(type(x.get(k)) is int and x[k] == 0 for k in fields)


def current_telemetry(x):
    return (x.get('stm_connected') is True and x.get('stm_stale') is False
            and x.get('encoder_valid') is True and 0 <= x['stm_age_ms'] < 250)


class TrialEnd:
    """Release only the recorder's connection. No controls, completion or stop ACKs."""

    def __init__(self):
        self.key = self.stopping = self.terminal = None
        self.invalid = False
        self.tail = deque(maxlen=3)

    def __call__(self, elapsed, x):
        if self.invalid:
            return False
        if x.get('kind') == 'pv_state':
            phase = x['phase']
            key = tuple(x[k] for k in ('boot', 'session', 'owner', 'sel', 'target'))
            if self.key is None:
                # A freshly opened observer can still see the previous result.
                if phase != 'RUNNING' or not x['owner'] or not x['sel']:
                    return False
                self.key = key
            if key != self.key or x['session'] == x['owner']:
                self.invalid = True
            elif phase == 'RUNNING' and self.stopping is None:
                return False
            elif phase == 'STOPPING' and self.terminal is None:
                if self.stopping is not None and self.stopping != (x['index'], x['level']):
                    self.invalid = True
                self.stopping = (x['index'], x['level'])
            elif phase in ('PASS', 'ABORTED') and self.stopping == (x['index'], x['level']):
                if self.terminal is None:
                    self.terminal = (phase, elapsed)
                if phase != self.terminal[0]:
                    self.invalid = True
                if (not self.invalid and elapsed - self.terminal[1] >= 1.0
                        and x['fresh'] is True and zero(x, ('left', 'right', 'lc', 'rc'))
                        and len(self.tail) == 3 and 0 <= elapsed - self.tail[-1][0] < 0.25):
                    return True
            else:
                self.invalid = True
            return False

        if self.terminal is None or x.get('source') != 'STM_UART':
            return False
        if x['boot_id'] != self.key[0] or x['state'] == 'ARMED':
            self.invalid = True
        if (not current_telemetry(x) or x['state'] != 'DISARMED'
                or not zero(x, ('left_pwm', 'right_pwm', 'left_cps', 'right_cps'))):
            self.tail.clear()
            return False
        # ESP repeats STM snapshots. Require three distinct consecutive samples.
        seq = (x['stm_t_ms'], x['encoder_t_ms'], x['tel_count'])
        counts = (x['left_count'], x['right_count'])
        if self.tail:
            last_time, prev, before = self.tail[-1]
            if seq == prev and counts == before:
                return False
            if (counts != before or seq[0] - prev[0] != 100 or seq[1] <= prev[1]
                    or seq[2] != prev[2] + 1 or not 0 <= elapsed - last_time < 0.25):
                self.tail.clear()
        self.tail.append((elapsed, seq, counts))
        return False


def snapshot(path):
    """Inspect the last complete pair of reports without opening another socket."""
    with path.open('rb') as f:
        f.seek(max(0, f.seek(0, 2) - 65536))
        if f.tell():
            f.readline()
        lines = f.readlines()
    found = {}
    for line in reversed(lines):
        if not line.endswith(b'\n'):
            continue
        stamp, _, x = json.loads(line)
        kind = x.get('kind') or x.get('source')
        if kind in ('STM_UART', 'pv_state'):
            found.setdefault(kind, (datetime.fromisoformat(stamp), x))
        if len(found) == 2:
            break
    if len(found) != 2:
        raise ValueError('두 종류의 수신 기록이 아직 없음')
    ts, s = found['STM_UART']
    tp, p = found['pv_state']
    now = datetime.now().astimezone()
    ages = [(now - t).total_seconds() for t in (ts, tp)]
    if (min(ages) < 0 or max(ages) >= 0.25 or s['boot_id'] != p['boot']
            or not current_telemetry(s) or p['fresh'] is not True
            or ages[0] * 1000 + s['stm_age_ms'] >= 250):
        raise ValueError('최근 상태 확인 불가 · 기록 시각, 기동 번호 또는 센서 유효성 확인 필요')
    return (f"{ts.isoformat()} {s['state']} {s['reason']} PWM={s['left_pwm']}/{s['right_pwm']} "
            f"CPS={s['left_cps']}/{s['right_cps']} TEL={s['tel_count']} "
            f"{tp.isoformat()} {p['phase']} index={p['index']} level={p['level']}")


def capture(ip, path, seconds):
    sockets = subprocess.run(['ss', '-Hnt', 'state', 'established', 'dst', f'{ip}:80'],
                             timeout=2, capture_output=True, text=True, check=True)
    if len(sockets.stdout.splitlines()) >= 2:
        raise ValueError('기존 연결이 2개 이상이라 기록기를 열지 않음')
    if not record(ip, path, seconds, until=TrialEnd()):
        raise ValueError('기록 종료 · 한 회차의 종료 구간을 확인하지 못함')
    print('PC 기록기 연결 닫힘 · 마지막 1초 이상 저장', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    read = sub.add_parser('status')
    read.add_argument('log', type=Path)
    run = sub.add_parser('record')
    run.add_argument('ip', type=IPv4Address)
    run.add_argument('log', type=Path)
    run.add_argument('seconds', type=int)
    args = parser.parse_args()
    try:
        if args.action == 'status':
            print(snapshot(args.log))
        else:
            capture(args.ip, args.log, args.seconds)
    except (KeyError, ValueError, OSError, subprocess.SubprocessError) as exc:
        sys.exit(str(exc))
