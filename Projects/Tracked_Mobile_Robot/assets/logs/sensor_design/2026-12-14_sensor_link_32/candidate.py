"""Compare two signed duty ratios in memory. Never convert a prediction to a command."""
from collections import Counter
import csv
import json
from records import HERE, folder, mapped, SPACING_MM, track_targets
from measure import MODES, write_csv


def ratio(v, w, old):
    # Hold peak PWM constant to isolate steering. Preserve calibrated straight trims.
    if v==0 or w==0:
        return old
    l,r = 2000*v-SPACING_MM*w, 2000*v+SPACING_MM*w
    scale = max(abs(l),abs(r))
    peak = max(map(abs,old))
    # Use the existing mixer's integer truncation toward zero.
    return tuple((-1 if x<0 else 1)*(abs(x)*peak//scale) for x in (l,r))


def row(v,w):
    old=mapped(v,w)
    new=ratio(v,w,old)
    return dict(v=v,w=w,ideal_left=track_targets(v,w)[0],ideal_right=track_targets(v,w)[1],
                old_l=old[0],old_r=old[1],new_l=new[0],new_r=new[1])


def compare(measured):
    counts = {'old':Counter(),'new':Counter()}
    def add(v,w):
        ideal = (2000*v-SPACING_MM*w, 2000*v+SPACING_MM*w)
        old = mapped(v,w)
        new = ratio(v,w,old)
        assert max(map(abs,new))==max(map(abs,old))
        for key,pair in [('old',old),('new',new)]:
            c = counts[key]
            c['pairs'] += 1
            c['opposite'] += int(any(x*y<0 for x,y in zip(ideal,pair)))
            c['both_zero_moving'] += int(bool(v or w) and pair==(0,0))
            c['one_zero'] += int((pair[0]==0)!=(pair[1]==0))
            c['one_low_or_more'] += int(any(0<abs(x)<=50 for x in pair))
            c['seen_pair'] += int(pair in measured)
            c['changed'] += int(pair!=old)
        return old
    return counts,add


def run():
    with (HERE/'blocks.csv').open() as f:
        measured = {(int(r['pwm_l']),int(r['pwm_r'])) for r in csv.DictReader(f)
                    if r['mode']!='quiet' and int(r['accepted'])}
    grid,add = compare(measured)
    for v in range(-100,101):
        for w in range(-390,391):
            add(v,w)
    assert grid['new']['opposite']==0
    reference = json.loads((folder(31)/'results/sweep.json').read_text())
    for key,prior in [('pairs','pairs'),('opposite','opposite'),('one_zero','one_track_zero'),
                      ('both_zero_moving','both_zero_nonzero_input')]:
        assert grid['old'][key]==reference[prior]
    nav,add = compare(measured)
    sample = []
    files = sorted((folder(31)/'results').glob('*/conversion.csv'))
    assert len(files)==7
    for file in files:
        with file.open() as f:
            for r in csv.DictReader(f):
                v,w=int(r['vx_mmps']),int(r['w_mradps'])
                assert (v or w) and add(v,w)==(int(r['stm_left_permille']),int(r['stm_right_permille']))
                sample.append(dict(run=file.parent.name,elapsed_ms=int(r['elapsed_ms']),**row(v,w)))
    assert nav['old']['pairs']==530
    write_csv(HERE/'replay.csv',sample)
    examples = [dict(mode=mode,**row(*key)) for key,mode in MODES.items() if mode!='quiet']
    examples += [dict(mode='example',**row(60,390)),dict(mode='tiny',**row(0,1))]
    summary=dict(grid=grid,nav=nav,examples=examples)
    (HERE/'comparison.json').write_text(json.dumps(summary,indent=2)+'\n')
    print('grid',grid,'nav',nav)


if __name__=='__main__':
    run()
