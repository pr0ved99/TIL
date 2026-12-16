"""Compare only the moving phase. Curves from 66, held-out dynamics assumed."""
from argparse import ArgumentParser
from ctypes import CDLL, POINTER, Structure, byref, c_char, c_int, c_int16, c_int32, c_uint16, c_uint32
from itertools import product
from math import sqrt
from pathlib import Path
from statistics import mean, median
from subprocess import run
from tempfile import TemporaryDirectory

from stage70 import CORE, HERE, OUT, PREV
from check70 import TAGS, table
import speed_p66 as ref

CC = ['gcc', '-std=c11', '-O2', '-Wall', '-Wextra', '-Wconversion', '-Wshadow', '-pedantic',
      '-Werror', '-fsanitize=undefined', '-fno-sanitize-recover=all', '-I', PREV, '-I', CORE/'Inc']


class Controller(Structure):
    _fields_ = [('mode',c_char),('integral', c_int32*2)]


class Result(Structure):
    _fields_ = [('pm', c_int16*2), ('status', c_int)]


def library(work):
    run([*CC,HERE/'speed70.c',HERE/'unit70.c','-o',work/'unit'],check=True)
    run([work/'unit'],check=True)
    so = work/'modes.so'
    run([*CC,'-fPIC','-shared',HERE/'speed70.c','-o',so],check=True)
    calculate = CDLL(str(so)).calculate70
    calculate.argtypes = [POINTER(Controller),c_int32,c_int32,c_int32,c_uint32,c_uint16]
    calculate.restype = Result
    return calculate


def simulate(calc, models, mode, direction, fold, tau, delay, profile=ref.PROFILE, ticks=ref.TICKS):
    sign = ref.RUNS[direction][0]
    start = sign*profile[0]
    initial = ref.command(models[direction,'base','all'], 0, start, start)[0]
    tracks = [ref.Track(models[direction,'dual_'+side,fold], abs(start), start, initial) for side in 'LR']
    ctl = Controller(TAGS[mode].encode())
    trace=[]
    for level in profile:
        for _ in range(ticks):
            goal=sign*level
            out=calc(byref(ctl),goal,*(int(t.measured) for t in tracks),100,100)
            assert out.status==2 and all(0 < sign*v <= 100 for v in out.pm)
            # Never extrapolate or clip a controller to the fitted range. Drop
            # the matched set from ranking if any arm leaves the range.
            if any(abs(v) not in ref.DUTIES for v in out.pm):
                return trace, ((len(trace)+1)*100, *out.pm)
            row=dict(mode=mode, direction=direction, fit=fold, tau_ms=tau, delay_ms=100*delay,
                     end_ms=(len(trace)+1)*100, target=goal)
            for i,(side,t) in enumerate(zip('LR',tracks)):
                row[side+'_pm']=out.pm[i]
                row[side+'_applied']=t.advance(out.pm[i],tau,delay)
                row[side+'_cps']=int(t.measured)
                row[side+'_I_micro']=ctl.integral[i]
            trace.append(row)
    return trace, None


def metric(rows):
    errors = [abs(row['target']-row[side+'_cps']) for row in rows for side in 'LR']
    return dict(mae_cps=round(mean(errors),4), rmse_cps=round(sqrt(mean(x*x for x in errors)),4),
                gap_cps=round(mean(abs(row['L_cps']-row['R_cps']) for row in rows),4),
                peak_cps=max(errors))


def fixed_goals(calc, models, out):
    # Seven updates from an already rolling state. The initial speed equals
    # the requested speed on each side. All three methods share that state.
    scores, samples, paired = [], [], []
    for d,fold,tau,delay,level in product(ref.RUNS,ref.FITS,ref.TAUS,ref.DELAYS,(280,300,320)):
        conditions=dict(direction=d,fit=fold,tau_ms=tau,delay_ms=100*delay,goal=level*ref.RUNS[d][0])
        pair={}
        for m in TAGS:
            rows, error=simulate(calc,models,m,d,fold,tau,delay,(level,),7)
            assert error is None and len(rows)==7, (m,conditions,error)
            stats=metric(rows)
            scores.append(dict(mode=m,**conditions,**stats))
            samples.extend(rows)
            pair[m]=stats['mae_cps']
        paired.append(dict(**conditions,**pair))
    summary=[]
    for m in TAGS:
        for lag in ('all',0,100):
            group=[r for r in scores if r['mode']==m and (lag=='all' or r['delay_ms']==lag)]
            pairs=[r for r in paired if lag=='all' or r['delay_ms']==lag]
            summary.append(dict(mode=m,delay_ms=lag,n=len(group),
                **{k:round(mean(r[k] for r in group),3) for k in ('mae_cps','gap_cps','rmse_cps')},
                median_mae=round(median(r['mae_cps'] for r in group),3),
                better_off=sum(p[m]<p['OFF'] for p in pairs),same_off=sum(p[m]==p['OFF'] for p in pairs),
                worse_off=sum(p[m]>p['OFF'] for p in pairs),
                better_p=sum(p[m]<p['P'] for p in pairs),same_p=sum(p[m]==p['P'] for p in pairs),
                worse_p=sum(p[m]>p['P'] for p in pairs)))
    for name,rows in [('fixed',scores),('fixed_trace',samples),('fixed_pairs',paired),('fixed_summary',summary)]:
        table(out,name,rows)
    print('Fixed targets, 7 moving updates per method')
    print((out/'fixed_summary.csv').read_text())


def compare(out):
    out.mkdir(exist_ok=True, parents=True)
    levels, _ = ref.recover()
    models, _ = ref.curves(levels)
    scores, traces, matrix = [], [], []
    with TemporaryDirectory() as folder:
        calc = library(Path(folder))
        fixed_goals(calc, models, out)
        for d,fold,tau,delay in product(ref.RUNS,ref.FITS,ref.TAUS,ref.DELAYS):
            trials = {m:simulate(calc,models,m,d,fold,tau,delay) for m in TAGS}
            stop = {m:end for m,(_,end) in trials.items()}
            fields = {}
            for m, reason in stop.items():
                ms, lp, rp = reason or ('', '', '')
                fields.update({m+'_exit_ms':ms, m+'_L_pm':lp, m+'_R_pm':rp})
            matrix.append(dict(direction=d,fit=fold,tau_ms=tau,delay_ms=100*delay,**fields))
            if any(stop.values()):
                continue
            for m,(trace,_) in trials.items():
                assert len(trace)==120
                if m!='PI':
                    prior=ref.simulate(models,d,fold,tau,delay,0 if m=='OFF' else 0.1)
                    for a,b in zip(trace,prior,strict=True):
                        for side in 'LR':
                            assert a[side+'_pm']==b[side+'_request'] and a[side+'_cps']==b[side]
                scores.append(dict(mode=m,direction=d,fit=fold,tau_ms=tau,delay_ms=100*delay,**metric(trace)))
                traces.extend(trace)
    assert scores
    summary=[]
    for delay in (0,100):
        for m in TAGS:
            group=[row for row in scores if row['mode']==m and row['delay_ms']==delay]
            if group:
                summary.append(dict(mode=m,delay_ms=delay,n=len(group),
                    **{k:round(mean(row[k] for row in group),3) for k in ('mae_cps','gap_cps','rmse_cps')},
                    worst_peak_cps=max(row['peak_cps'] for row in group)))
    out.mkdir(exist_ok=True, parents=True)
    for name,rows in [('scores',scores),('traces',traces),('exclusions',matrix),('summary',summary)]:
        table(out,name,rows)
    print(f'Complete OFF/P/PI sets: {len(scores)//3}/{len(matrix)}. Valid curve range 60..79 permille.')
    print((out/'summary.csv').read_text())


if __name__=='__main__':
    if not __debug__:
        raise SystemExit('Assertions required')
    parser=ArgumentParser()
    parser.add_argument('--out',type=Path,default=OUT)
    compare(parser.parse_args().out)
