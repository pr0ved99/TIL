"""Replay the two observed lifted starts. Never open a serial or network device."""
import csv
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / '03_Firmware/tests/duty_bench_candidate'))
import trace62

def measure():
    usb = {}
    for line in (HERE/'start_usb.txt').read_text().splitlines():
        hit = re.fullmatch(r'(\S+) ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)', line)
        if hit and '16:22:47' <= hit[1][11:19] <= '16:23:32':
            seq, ms, left, right = map(int, hit.groups()[1:])
            assert seq not in usb
            usb[seq] = (hit[1],ms,left,right)

    rows=[]
    for pm,start,stop in [(90,420,430),(70,842,842)]:
        _,t,l,r = usb[start-1]
        for seq in range(start-2,stop+5):
            stamp,ms,a,b = usb[seq]
            assert ms == t + (seq-start+1)*100
            if seq < start or seq > stop:
                assert (a,b) == usb[start-1 if seq < start else stop][2:]
            rows.append((pm,stamp,seq,ms,ms-t-100,l-a,b-r))
        print(pm, 'counts',l-usb[stop][2],usb[stop][3]-r)
    for seq in range(420,431):
        assert usb[seq-1][2] > usb[seq][2] and usb[seq-1][3] < usb[seq][3]
    assert (usb[419][2]-usb[430][2],usb[430][3]-usb[419][3]) == (531,447)
    assert (usb[841][2]-usb[842][2],usb[842][3]-usb[841][3]) == (2,4)
    with (HERE/'measured.csv').open('w',newline='') as f:
        out = csv.writer(f,lineterminator='\n')
        out.writerow('user_setting_pm,pc_time,seq,stm_ms,from_first_change_ms,left_delta,right_delta'.split(','))
        out.writerows(rows)
    trace = trace62.read(HERE/'compare.jsonl',check_tel=True)
    assert (trace['phase'],trace['reason'],trace['index'])==('ABORTED','point_mismatch',0)
    tel = {r['tel_count']:r for _,_,r in map(json.loads,(HERE/'compare.jsonl').read_text().splitlines())
           if r.get('source')=='STM_UART'}
    assert all(x['left_pwm']==x['right_pwm']==0 for x in tel.values())
    for i in range(841,846):
        row = tel[13832+i-841]
        assert row['stm_t_ms']==usb[i][1]
        assert (int(row['left_count']),int(row['right_count'])) == (32768-usb[i][2],usb[i][3]-2147483648)
    print('stop verified at', trace['timing']['write_to_pair_ms'],'ms')
    (HERE/'stop.json').write_text(json.dumps(trace,indent=2)+'\n')


if __name__=='__main__':
    measure()
