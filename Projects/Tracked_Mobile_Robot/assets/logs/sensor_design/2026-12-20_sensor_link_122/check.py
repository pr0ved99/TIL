"""Check session 122 responses offline. Power source and physical stop are user observations."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def read(file):
    return [json.loads(line) for line in file.read_text().splitlines() if line]


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def summarize(path):
    pairs = read(path)
    rows = [x for stamp, x in pairs]
    require(len(rows) == 5, path.name)
    require(all(x['source'] == 'STM_UART' and x['startup_state'] == 'READY'
                and x['state'] == 'FAULT' and x['reason'] == 'ESTOP_ACTIVE'
                and x['stm_connected'] and not x['stm_stale'] and x['encoder_valid']
                and x['left_pwm'] == x['right_pwm'] == x['left_cps'] == x['right_cps'] == 0
                for x in rows), 'link or output condition')
    require(all(a['boot_id'] == b['boot_id'] and a['tel_count'] < b['tel_count']
                and a['stm_t_ms'] < b['stm_t_ms'] for a, b in zip(rows, rows[1:])), 'clock or boot')
    require(len({(x['left_count'], x['right_count']) for x in rows}) == 1, 'encoder changes')
    return dict(file=path.name, start=pairs[0][0], end=pairs[-1][0], n=len(rows),
                boot=rows[0]['boot_id'], tel=[rows[0]['tel_count'], rows[-1]['tel_count']],
                stm_ms=[rows[0]['stm_t_ms'], rows[-1]['stm_t_ms']],
                counts=[int(rows[0][k+'_count']) for k in ('left', 'right')],
                gyros=sum(x.get('gyro') is not None for x in rows),
                drop=sorted({x['drop'] for x in rows}), err=sorted({x['err'] for x in rows}),
                max_age_ms=max(x['stm_age_ms'] for x in rows))


def check():
    page = json.loads((ROOT / 'page_171657.json').read_text())
    prior = ROOT.parent / '2026-12-20_sensor_link_120' / 'page_165347.json'
    require(page['page_sha256'] == json.loads(prior.read_text())['page_sha256']
            and page['version'] == ['119'] and page['matches_119_build']
            and page['page_bytes'] == 25968, 'page comparison')
    before, first, later = [summarize(path) for path in sorted(ROOT.glob('telemetry_*.jsonl'))]
    require(before['boot'] != first['boot'] == later['boot'], 'new boot')
    require(first['tel'][1] < later['tel'][0] and first['stm_ms'][1] < later['stm_ms'][0], 'progress')
    for g in first, later:
        require(g['drop'] == g['err'] == [0] and g['counts'] == [0, 0], 'battery sample')
    usb = read(ROOT / 'usb.jsonl')
    require(usb[0]['stm32'] and usb[0]['esp32'], 'initial USB')
    off = next(i for i, row in enumerate(usb) if not row['stm32'] and not row['esp32'])
    require(usb[off]['time'] < first['start'] and usb[-1]['time'] > later['end']
            and all(not r['stm32'] and not r['esp32'] for r in usb[off:]), 'USB observations')
    return dict(usb_before=before, battery=[first, later], page_sha256=page['page_sha256'])


if __name__ == '__main__':
    print(json.dumps(check(), indent=2))
