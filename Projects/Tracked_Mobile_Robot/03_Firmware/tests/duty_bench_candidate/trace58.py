"""Offline reader for one-trial observer logs. No sockets or device access."""
import argparse
import gzip
import json
from pathlib import Path
import re
import struct

PHASE = {2: 'ARM', 3: 'ZERO', 4: 'START'}
TERMINAL = {'PASS', 'ABORTED', 'UNCONFIRMED'}
KEY = ('boot', 'session', 'owner', 'sel', 'target')
GROUPS = {
    1: ('arm_stm', 'arm_esp'),
    2: ('tel_stm', 'enc_stm', 'tel_esp'),
    16: ('write_esp',),
    32: ('ack_stm', 'ack_esp'),
    64: ('off_stm', 'off_esp'),
    128: ('zero_stm', 'zero_esp'),
    256: ('end_esp',),
}
MASK = 0xffffffff


def decode(raw):
    if not isinstance(raw, str) or not re.fullmatch('[0-9a-f]{116}', raw):
        raise ValueError('t58 length or encoding')
    flags, seq, *ticks = struct.unpack('>H14I', bytes.fromhex(raw))
    phase = flags >> 12
    if (not 1 <= seq <= MASK - 4094 or flags & 0x0e00 or
            not flags & 256 or not flags & 16 or
            (phase not in PHASE if flags & 2 else phase != 0) or
            (flags & 4 and not flags & 2) or
            (flags & 8 and (not flags & 4 or phase != 3 or not flags & 1)) or
            (flags & 128 and not flags & 64)):
        raise ValueError('t58 inconsistent fields')
    r = {'arm_seq': seq, 'report_phase': PHASE.get(phase),
         'invalid': bool(flags & 4) if flags & 2 else None, 'skipped': bool(flags & 8)}
    for bit, names in GROUPS.items():
        for name in names:
            value = ticks.pop(0)
            if not flags & bit and value:
                raise ValueError('t58 missing flag for ' + name)
            r[name] = value if flags & bit else None

    def elapsed(start, end):
        if start.split('_')[-1] != end.split('_')[-1]:
            raise ValueError('cannot subtract different clocks')
        if r[start] is None or r[end] is None:
            return None
        value = (r[end] - r[start]) & MASK
        if value > MASK // 2:
            raise ValueError('backward clock or reboot')
        return value

    r.update(arm_to_report_ms=elapsed('arm_stm', 'tel_stm'),
             sample_age_ms=elapsed('enc_stm', 'tel_stm'),
             write_to_ack_ms=elapsed('write_esp', 'ack_esp'),
             write_to_off_ms=elapsed('write_esp', 'off_esp'),
             write_to_zero_ms=elapsed('write_esp', 'zero_esp'),
             write_to_end_ms=elapsed('write_esp', 'end_esp'),
             off_to_zero_stm_ms=elapsed('off_stm', 'zero_stm'),
             off_to_zero_esp_ms=elapsed('off_esp', 'zero_esp'))
    elapsed('arm_esp', 'tel_esp')
    elapsed('arm_esp', 'write_esp')
    elapsed('tel_esp', 'write_esp')
    elapsed('ack_esp', 'end_esp')
    if r['skipped'] and r['arm_to_report_ms'] >= 5:
        raise ValueError('t58 invalid skip')
    return r


def summarize(rows):
    """Fold repeated snapshots, ignoring results left over when recording began."""
    key = result = trace = None
    for _, _, x in rows:
        if x.get('kind') != 'pv_state':
            if key and x.get('source') == 'STM_UART' and x.get('boot_id') != key[0]:
                raise ValueError('ESP reboot')
            continue
        phase = x['phase']
        if key is None and phase != 'RUNNING':
            continue
        # The original both-track firmware did not report a target field.
        identity = tuple(x.get(k) for k in KEY)
        if (any(type(v) is not int or not 0 < v <= MASK for v in identity[:4])
                or (identity[4] is not None and (type(identity[4]) is not int or identity[4] not in (0, 1, 2)))
                or (identity[4] is None and 't58' in x)
                or x['session'] == x['owner'] or (key and key != identity)):
            raise ValueError('observer or trial identity changed')
        key = identity
        if phase not in TERMINAL:
            if result or phase not in ('RUNNING', 'STOPPING') or 't58' in x:
                raise ValueError('unexpected state in one-trial file')
            continue
        outcome = {k: x[k] for k in ('phase', 'reason', 'index', 'level')}
        if result and result != outcome:
            raise ValueError('terminal result changed')
        result = outcome
        if 't58' not in x:
            continue
        data = decode(x['t58'])
        # Post-timeout telemetry can fill the two observation pairs, never the verdict.
        if trace and any(data[k] != value for k, value in trace.items() if value is not None):
            raise ValueError('inconsistent timing snapshots')
        if phase in ('PASS', 'ABORTED') and (data['write_to_ack_ms'] is None or
                data['write_to_zero_ms'] is None or data['write_to_end_ms'] >= 300 or
                data['write_to_zero_ms'] > data['write_to_end_ms']):
            raise ValueError('confirmed result lacks timely proof')
        trace = data
    if not result:
        raise ValueError('no complete observed trial')
    return dict(zip(KEY, key)) | result | {'timing': trace}


def read(path):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf8') as f:
        return summarize(map(json.loads, f))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(read(args.log), ensure_ascii=False, indent=2))
    except (KeyError, TypeError, ValueError, OSError, EOFError) as error:
        parser.exit(1, f'기록 확인 불가 · {error}\n')
