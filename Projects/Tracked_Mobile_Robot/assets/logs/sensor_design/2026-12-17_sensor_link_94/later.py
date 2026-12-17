"""Group later joint movement by encoder sign only. Never issue commands."""
import contextlib
import io
import sys
from pair_window import HERE, read, DIRECTIONS, check_continuity
from analyze94 import write_csv

BUTTONS = {'W':'M1A+M2B', 'S':'M1B+M2A', 'D':'M1A+M2A', 'A':'M1B+M2B'}
SIGN_KEYS = {v:k for k,v in DIRECTIONS.items()}
START = '22:52:35'


def sign(n):
    return (n > 0)-(n < 0)


def movements(rows):
    part = []
    mode = None
    for r in rows:
        key = SIGN_KEYS.get((sign(r[4]),sign(r[5]))) if min(abs(r[6]),abs(r[7])) >= 100 else None
        if part and (key != mode or r[1] != part[-1][1]+1 or r[2]-part[-1][2] != r[3]):
            yield mode, part
            part = []
        if key:
            part.append(r)
        mode = key
    if part:
        yield mode, part


def stats(key, part):
    check_continuity(part)
    peak = max(part,key=lambda x: min(abs(x[6]),abs(x[7])))
    info = dict(start_bin_end=part[0][0],end_bin_end=part[-1][0],first_seq=part[0][1],
                last_seq=part[-1][1],direction=key,expected_buttons=BUTTONS[key],
                overlap_ms=sum(x[3] for x in part),pair_peak_seq=peak[1],
                pair_left=round(peak[6],2),pair_right=round(peak[7],2),
                peak_abs_left=round(max(abs(x[6]) for x in part),2),
                peak_abs_right=round(max(abs(x[7]) for x in part),2))
    for n in (10,20):
        tag='mid_'+str(n//10)+'s'
        ms=left=right=None
        if len(part)>=n+2:
            i=(len(part)-n)//2
            common=part[i:i+n]
            ms=sum(x[3] for x in common)
            left,right=(round(sum(x[j] for x in common)*1000/ms,3) for j in (4,5))
        info[tag+'_ms'],info[tag+'_left'],info[tag+'_right']=ms,left,right
    return info


def read_later():
    with contextlib.redirect_stdout(io.StringIO()):
        rows=[r for r in read(HERE/'after_report_usb.txt') if r[0]>=START]
    if not rows:
        return [], []
    groups = [stats(k,p) for k,p in movements(rows)]
    return rows, groups


if __name__ == '__main__':
    rows, groups=read_later()
    if rows:
        print('end',rows[-1], 'changes',sum(any(x[4:6]) for x in rows))
    for g in groups[-12:]:
        print(*g.values())
    if '--save' in sys.argv and groups:
        write_csv('later_runs.csv',groups)
        cols='kst_end seq stm_ms dt_ms dl dr left_cps right_cps'.split()
        write_csv('later_intervals.csv', [dict(zip(cols,r)) for r in rows if any(r[4:6])])
