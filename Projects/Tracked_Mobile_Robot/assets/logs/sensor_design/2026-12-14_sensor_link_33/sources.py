"""Read selected, condition-labelled hardware captures. No device or ROS I/O."""
from dataclasses import dataclass
import gzip
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
WIFI = HERE.parents[1] / "wifi_link"
SD = HERE.parent
FILES = {}


def register(key, surface, path):
    assert key not in FILES and path.is_file(), (key, path)
    FILES[key] = (surface, path)


def oct_log(key, surface, folder, file='browser_report.json'):
    register(key, surface, WIFI/('2026-10-'+folder)/file)


for key,place,folder in [
        ('G1a','air','01_tracks_forward_run01'),('G1b','air','01_tracks_forward_run02'),
        ('G2','air','02_tracks_reverse_turns_run01'),('G3','air','03_tracks_active_disarm_run01'),
        ('G4','desk','04_ground_forward_run01'),('G5','early','05_ground_turns_15pct_run01')]:
    oct_log(key, place, '18_g6_'+folder, 'esp_console.txt')
oct_log('G2b','air','18_g6_02_tracks_reverse_turns_run01','esp_console_followup.txt')
oct_log('lift15','air','18_g6_lifted_cps_comparison_run01')
oct_log('floor15','floor','18_g6_wireless_cps_comparison_run01')
for key,folder in [('base','linear15_baseline_run01'),('trim','straight_trim_run01'),
                   ('turn20','turn20_run02'),('combined','combined_trim_run01')]:
    oct_log(key,'floor','18_ground_'+folder)
for direction in ('forward','reverse'):
    oct_log('air20_'+direction,'air','20_encoder_count_'+direction+'_air_run01')
for i in range(1,5):
    oct_log(f'metre{i}','floor',f'23_ground_1m_run0{i}')
oct_log('air23','air','23_home_air_forward_run01','browser_report.json.gz')
oct_log('air24','air','24_handler_timing_air_forward_run01','browser_report.json.gz')
for key,place,folder in [('11','air','13_sensor_link_11'),
                          ('18A','floor','14_sensor_link_18/run03'),
                          ('18W','floor','14_sensor_link_18/run08'),
                          ('19','floor','14_sensor_link_19/run02'),
                          ('25','floor','14_sensor_link_25/run01'),
                          ('ROOM-02','floor','14_room_02/run02')]:
    register(key,place,SD/('2026-12-'+folder)/'status.ndjson.gz')


@dataclass(frozen=True)
class Sample:
    seq: int
    ms: int
    pwm: tuple
    cps: tuple
    count: tuple | None = None
    enc_ms: int | None = None


LINE = re.compile(r'STM TEL #(\d+) t_ms=(\d+) state=(\w+) reason=\w+ '
                  r'pwm=(-?\d+)/(-?\d+) cps=(-?\d+)/(-?\d+) drop=(\d+) err=(\d+)')


def read_file(path, *, previous_err=0, excluded=None):
    if path.suffix == '.txt':
        for line in path.read_text(errors='replace').splitlines():
            if 'STM TEL #' not in line:
                continue
            match = LINE.search(line)
            assert match, (path,line[:125])
            seq,t,state,l,r,x,y,drop,err = match.groups()
            assert drop=='0' and int(err)==previous_err
            assert (l==r=='0') or state=='ARMED'
            yield None, Sample(int(seq),int(t),(int(l),int(r)),(int(x),int(y)))
        return
    assert previous_err==0
    with (gzip.open if path.suffix=='.gz' else open)(path,'rt',encoding='utf-8-sig') as f:
        if 'ndjson' in path.name:
            rows=(r['status'] for r in map(json.loads,f) if 'status' in r)
        else:
            rows=json.load(f)['telemetry']
        for r in rows:
            def pair(field):
                return tuple(r[field]) if field in r else (r['left_'+field],r['right_'+field])
            assert r['drop']==r['err']==0 and (not any(pair('pwm')) or r['state']=='ARMED')
            counts=None
            if 'left_count' in r:
                if not r['encoder_valid']:
                    assert not any(pair('pwm'))
                    if excluded is not None:
                        excluded.add((r['boot_id'],r['tel_count']))
                    continue
                counts=tuple(map(int,pair('count')))
            yield r['boot_id'], Sample(r['tel_count'],r['stm_t_ms'],pair('pwm'),pair('cps'),
                                       counts,r.get('encoder_t_ms'))


def adjacent(a,b):
    return (b.seq==a.seq+1 and 85<=b.ms-a.ms<=115 and
            (a.enc_ms is None or (b.enc_ms is not None and 80<=b.enc_ms-a.enc_ms<=120)))


def collect():
    seen,manifest,captures = {},[],{}
    for key,(place,path) in FILES.items():
        rows=[]
        raw=0
        local=set()
        overlap=0
        excluded=set()
        for boot,s in read_file(path,excluded=excluded):
            raw+=1
            # Browser refreshes and retained history can repeat one STM sample.
            ident=(boot if boot is not None else key, s.seq)
            if ident in seen:
                assert seen[ident]==s, (key,ident,seen[ident],s)
                if ident not in local:
                    overlap+=1
            else:
                seen[ident]=s
                rows.append(s)
            local.add(ident)
        assert rows and all(a.ms<b.ms for a,b in zip(rows,rows[1:])), key
        cuts=sum(not adjacent(a,b) for a,b in zip(rows,rows[1:]))
        manifest.append(dict(run=key,surface=place,invalid_tel=len(excluded),valid_rows=raw,duplicates=raw-len(local),
                             overlap=overlap,unique=len(rows),gaps=cuts,
                             path=path.relative_to(HERE.parents[1]).as_posix()))
        captures[key]=rows
    return captures,manifest


if __name__=='__main__':
    _,sources=collect()
    print(len(sources),sum(x['unique'] for x in sources))
    for s in sources:
        if s['gaps'] or s['overlap']:
            print(s)
