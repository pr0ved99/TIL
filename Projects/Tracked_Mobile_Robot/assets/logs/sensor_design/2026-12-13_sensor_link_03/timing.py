"""Compare PC arrival times on USB and WebSocket. A relative delay, not synchronized sensor latency."""
from pathlib import Path
from compare import read, GYRO
import bisect
import csv
import datetime
import json
from statistics import median

def measure(root):
    events=[json.loads(row) for row in read(root,'status.ndjson').splitlines()]
    raw=read(root,'usb.log')
    reads=list(csv.DictReader(read(root,'usb-read.csv').decode().splitlines()))
    offsets=[]
    for row in reads:
        offsets.append((offsets[-1] if offsets else 0)+int(row['bytes']))
    if offsets[-1]!=len(raw):
        raise ValueError('Read byte counts do not match usb.log')
    off=0
    usb={}
    for line in raw.splitlines(keepends=True):
        off+=len(line)
        if line.startswith(b'ENC_SELF_TEST,'):
            usb.clear()
        g=GYRO.fullmatch(line.rstrip(b'\r\n'))
        if g:
            pos=bisect.bisect_left(offsets,off)
            usb[int(g[1]),int(g[2])]=reads[pos]
    first={}
    for i,event in enumerate(events):
        g=event['status']['gyro']
        if g is None:
            continue
        key=g['rx_ms'],g['seq']
        if key not in usb or key in first:
            continue
        row=usb[key]
        wall=datetime.datetime.fromisoformat(event['pc_time']).timestamp()*1000
        first[key]=dict(row=i+1,rx_ms=g['rx_ms'],seq=g['seq'],
                        esp_age_ms=g['age_ms'],usb_elapsed_ms=float(row['elapsed_ms']),
                        pc_ws_minus_usb_ms=round(wall-int(row['pc_epoch_ns'])/1e6,3))
    gaps=[b['elapsed_ms']-a['elapsed_ms'] for a,b in zip(events,events[1:])]
    esp_gaps=[b['status']['uptime_ms']-a['status']['uptime_ms'] for a,b in zip(events,events[1:])]
    i=gaps.index(max(gaps))+1
    k=i
    while k+1<len(events) and events[k+1]['elapsed_ms']-events[i]['elapsed_ms']<1:
        k+=1
    delta=sorted([f['pc_ws_minus_usb_ms'] for f in first.values()])
    return dict(scope='First PC WebSocket callback minus PC read of USB line end, by (rx_ms,seq). PC epoch comparison includes buffering and scheduling.',
                window_rows_1_based=[i,i+1],pc_gap_ms=round(gaps[i-1],3),esp_gap_ms=esp_gaps[i-1],
                esp_max_gap_ms=max(esp_gaps),pc_gaps_above_100ms=sum(g>100 for g in gaps),
                subsequent_burst_rows=[i+1,k+1],burst_span_ms=round(events[k]['elapsed_ms']-events[i]['elapsed_ms'],3),
                unique_paired=len(first),relative_ms_min_median_max=[delta[0],median(delta),delta[-1]],
                relative_above_250ms=sum(v>250 for v in delta),
                example=[f for f in first.values() if i<=f['row']<=k+2])
if __name__=='__main__':
    print(json.dumps(measure(Path(__file__).resolve().parent),indent=2))
