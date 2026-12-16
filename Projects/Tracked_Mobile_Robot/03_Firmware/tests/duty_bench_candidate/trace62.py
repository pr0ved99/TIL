"""Read one passive trial. Old t58 keeps its original 300 ms rule. No device I/O."""
import argparse
import gzip
import json
from pathlib import Path
import re
import struct

import trace58

MASK = trace58.MASK
FRAME = struct.Struct('>H14I')
PAIR = 128
LEFT_SAME, RIGHT_SAME = 512, 1024
BOTH = LEFT_SAME | RIGHT_SAME


def decode(raw):
    """Decode a t62 report. STM times are never subtracted from ESP times."""
    if not isinstance(raw, str) or not re.fullmatch('[0-9a-f]{116}', raw):
        raise ValueError('t62 length or encoding')
    words = list(FRAME.unpack(bytes.fromhex(raw)))
    flags = words[0]
    pair = bool(flags & PAIR)
    if flags & BOTH != (BOTH if pair else 0):
        raise ValueError('t62 missing or unexpected encoder comparison')
    # Restore the first tick for the common t58 field and clock checks.
    # The packed word contains the two STM offsets from the matching DISARM ACK.
    words[0] &= ~BOTH
    if pair:
        first, second = divmod(words[-3], 65536)
        if not flags & 32 or second - first != 100 or second >= 500:
            raise ValueError('t62 invalid STM pair')
        words[-3] = (words[8] + first) & MASK
    data = trace58.decode(FRAME.pack(*words).hex())
    ack = data['write_to_ack_ms']
    off = data['write_to_off_ms']
    end = data['write_to_end_ms']
    if ack is not None and ack >= 300:
        raise ValueError('t62 late DISARM ACK')
    if off is not None and (ack is None or not ack <= off < 300 or off > end or
                            ((data['off_stm'] - data['ack_stm']) & MASK) >= 300):
        raise ValueError('t62 invalid zero-output report')
    if pair and not (off <= data['write_to_zero_ms'] < end < 500):
        raise ValueError('t62 invalid ESP pair')
    return data | {
        'format': 't62', 'counts_equal': True if pair else None,
        'second_stm': (data['ack_stm'] + second) & MASK if pair else None,
        'second_esp': data['end_esp'] if pair else None,
        'write_to_pair_ms': end if pair else None,
    }


def summarize(rows, *, require_t62=False):
    """Apply the existing identity and verdict checks to both versions."""
    version = raw = None
    started = False

    def checked():
        nonlocal version, raw, started
        for row in rows:
            x = row[2]
            if x.get('kind') == 'pv_state':
                phase = x['phase']
                started |= phase == 'RUNNING'
                if started and 't62' in x and (phase not in trace58.TERMINAL or
                                               't58' in x or x.get('target') is None):
                    raise ValueError('unexpected t62 field')
                if started and phase in trace58.TERMINAL:
                    field = 't62' if 't62' in x else 'legacy'
                    if version and version != field:
                        raise ValueError('trial timing format changed')
                    if field == 't62':
                        if version and raw != x['t62']:
                            raise ValueError('terminal t62 snapshot changed')
                        raw = x['t62']
                    version = field
            yield row

    result = trace58.summarize(checked())
    if version == 't62':
        proof = decode(raw)
        if (result['phase'] in ('PASS', 'ABORTED')) != (proof['write_to_pair_ms'] is not None):
            raise ValueError('t62 verdict and proof disagree')
        result['timing'] = proof
    elif require_t62:
        raise ValueError('no t62 stop evidence')
    return result


def check_pair(samples, boot, proof):
    """Compare t62 with raw STM reports, skipping repeated observer snapshots."""
    if not proof or not proof.get('counts_equal'):
        raise ValueError('no confirmed pair to compare')
    ticks = (proof['zero_stm'], proof['second_stm'])
    found = {}
    for x in samples:
        if x.get('source') != 'STM_UART' or x.get('stm_t_ms') not in ticks:
            continue
        t = x['stm_t_ms']
        if (x['boot_id'] != boot or x['state'] != 'DISARMED' or x['reason'] != 'DISARM' or
                x['last_seq'] != proof['arm_seq'] + 4094 or x['encoder_valid'] is not True or
                ((t - x['encoder_t_ms']) & MASK) > 20 or
                ((x['encoder_t_ms'] - proof['ack_stm']) & MASK) >= 500 or
                any(x[k] != 0 for k in ('left_pwm','right_pwm','left_cps','right_cps',
                                         'vx_mmps','w_mradps'))):
            raise ValueError('STM report contradicts t62')
        row = (x['tel_count'], x['encoder_t_ms'], x['err'], x['drop'],
               int(x['left_count']), int(x['right_count']))
        if found.setdefault(t, row) != row:
            raise ValueError('conflicting copies of STM report')
    if len(found) != 2:
        raise ValueError('missing original STM report')
    a, b = (found[t] for t in ticks)
    if ((b[0] - a[0]) & MASK) != 1 or a[2:] != b[2:]:
        raise ValueError('nonconsecutive reports or changed counters')


def read(path, *, require_t62=False, check_tel=False):
    opener = gzip.open if path.suffix == '.gz' else open
    with opener(path, 'rt', encoding='utf8') as data:
        result = summarize(map(json.loads, data), require_t62=require_t62 or check_tel)
    if check_tel:
        with opener(path, 'rt', encoding='utf8') as data:
            check_pair((row[2] for row in map(json.loads, data)), result['boot'], result['timing'])
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('log', type=Path)
    parser.add_argument('--require-t62', action='store_true')
    parser.add_argument('--check-tel', action='store_true', help='require raw matching STM reports')
    args = parser.parse_args()
    try:
        print(json.dumps(read(args.log, require_t62=args.require_t62, check_tel=args.check_tel), ensure_ascii=False, indent=2))
    except (IndexError, KeyError, TypeError, ValueError, OSError, EOFError) as error:
        parser.exit(1, f'기록 확인 불가 · {error}\n')
