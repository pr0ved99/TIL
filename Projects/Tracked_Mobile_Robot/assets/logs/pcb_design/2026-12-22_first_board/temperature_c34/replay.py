"""Replay C-34. Retain raw counts, discontinuities and unverified first partial means."""
import csv
import gzip
from hashlib import sha256
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_adc_blocks import load_ntc_table, ntc_temperature
from export_temperature_adc import read_temperature, read_current


def read_part(number):
    folder = HERE / ('recheck' if number == 3 else f'part{number:02d}')
    raw = (folder / 'raw.bin').read_bytes()
    with gzip.open(folder / 'reads.time.gz', 'rt') as reads:
        assert sum(int(s.split()[1]) for s in reads) == len(raw)
    times = (folder / 'rx.time').read_text().splitlines()[1:-1]
    assert len(times) == raw.count(b'\n')
    complete = raw[:raw.rfind(b'\n') + 1]
    assert len(raw)-len(complete) == {1:12, 2:45, 3:36}[number]
    current = read_current(BytesIO(complete))
    temp = read_temperature(BytesIO(complete))
    expected = {1:(1, 2401, 10, 2400), 2:(2542, 3134, 2550, 3130), 3:(1, 726, 10, 720)}
    assert (current[0]['seq'], current[-1]['seq'], temp[0]['seq'], temp[-1]['seq']) == expected[number]
    assert temp[0]['observed_blocks'] == (9 if number == 2 else 10)
    assert all(t['observed_blocks'] == 10 for t in temp[1:])
    status = [json.loads(s) for s in (folder / 'status.jsonl').read_bytes().splitlines()]
    valid = [s for s in status if s['stm_connected'] and not s['stm_stale']
             and s.get('k1') and s['k1']['valid']]
    keys = {(r['seq'],r['board_ms']) for r in current}
    unmatched = []
    for s in valid:
        k = s['k1']
        assert s['reason'] == 'ESTOP_ACTIVE' and k['state'] in ('PENDING', 'BOTH_LOW')
        assert all(s[key] == 0 for key in ('left_pwm', 'right_pwm', 'left_cps', 'right_cps'))
        if (k['seq'], k['ms']) not in keys:
            unmatched.append(k['seq'])
    assert unmatched == ([2540] if number == 2 else [])
    enc = re.findall(rb'^ENC,seq=\d+,t_ms=\d+,tim3=(\d+),tim5=(\d+)\r$', complete, re.M)
    assert set(enc) == {(b'32768', b'2147483648')}
    print(folder.name, len(current), 'ADC blocks,', len(temp), 'temperature frames,',
          len(enc), 'ENC, K1 matched / valid / total', len(valid)-len(unmatched), len(valid), len(status))
    table = load_ntc_table()
    data = []
    for row in temp:
        stamp, line = times[row['source_line']-1].split()
        assert int(line) == row['source_line']
        values = dict(part=number, rx_time=stamp, source_line=line, seq=row['seq'],
                      board_ms=row['board_ms'], observed_blocks=row['observed_blocks'])
        for pin in ('pc2', 'pc3'):
            adc = row[pin+'_counts']
            t = ntc_temperature(float(adc), 10000, table)
            if row['observed_blocks'] != 10:
                flag = 'partial'
            elif t is None:
                flag = 'outside_rt_table'
            else:
                flag = 'nominal'
            values[pin+'_counts'] = adc
            values[pin+'_nominal_c'] = f"{t:.5f}" if flag == 'nominal' else ''
            values[pin+'_status'] = flag
        data.append(values)
    return data, current


def summary(data):
    for pin in ('pc2', 'pc3'):
        key = pin+'_nominal_c'
        samples = [r for r in data if r[key]]
        peak = max(samples, key=lambda r:float(r[key]))
        print(pin, 'first 180 counts', min(float(r[pin+'_counts']) for r in data[:180]),
              max(float(r[pin+'_counts']) for r in data[:180]))
        print('max nominal', peak[key], 'at seq',peak['seq'], 'approximate final 10s mean',
              round(mean(float(r[key]) for r in data[-10:]),3))


def plot(series):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    plt.rcParams.update({'font.family':'Noto Sans CJK JP','axes.unicode_minus':False,
                         'font.size':10, 'text.color':'#192f45', 'axes.labelcolor':'#192f45'})
    fig, axes = plt.subplots(3, 1, figsize=(11,8.1), sharex=True,
                             gridspec_kw={'height_ratios':[1.2,1.4,.9]})
    fig.subplots_adjust(left=.1,right=.95, bottom=.14, top=.83,hspace=.44)
    fig.text(.052,.93,'C-34   |   1호 쉴드 온도 입력과 전류 입력',weight='bold',fontsize=19)
    fig.text(.052,.889,'2026.12.23    /    STM32 기동 기준    /    회색 구간은 PC 수신 공백',color='#4a6173',fontsize=11)
    colors=['#007b80','#be4e17']
    for part, current in series:
        for i, color in enumerate(colors):
            pin = ('pc2','pc3')[i]
            t = [r['board_ms']/1000 for r in part]
            adc = [float(r[pin+'_counts']) for r in part]
            c = [float(r[pin+'_nominal_c']) if r[pin+'_nominal_c'] else float('nan') for r in part]
            axes[0].plot(t,adc,lw=1.75,color=color)
            axes[1].plot(t,c,lw=1.8,color=color)
            axes[2].plot([r['board_ms']/1000 for r in current],
                         [float(r[('pc0','pc1')[i]+'_counts']) for r in current],
                         color=color,lw=1.55)
    for ax,title,labels in zip(axes,('온도 입력   ·   1초 평균','온도 환산   ·   명목 10 kΩ 풀업과 전압비 1 가정','전류 입력   ·   100 ms 평균'),
                                (('J5 · PC2','J6 · PC3'),('센서 1','센서 2'),('J3 · PC0','J4 · PC1'))):
        ax.set_title(title,loc='left',weight='bold',fontsize=11,pad=9)
        ax.legend(ax.lines[:2],labels, loc='lower right',bbox_to_anchor=(1.01,1),
                  ncol=2,frameon=False,borderpad=0)
        ax.set_axisbelow(True)
        ax.axvspan(240.383,254.483, color='#dedfe3',alpha=.75,zorder=0)
        ax.spines[['right','left','top','bottom']].set_visible(False)
        ax.tick_params(length=0,pad=6,colors='#425a71')
        ax.grid(axis='both',color='#e3e8ec',lw=.7)
        ax.set_xlim(0,316)
        ax.set_xticks(range(0,316,30))
        ax.set_ylabel('°C' if ax is axes[1] else 'ADC 카운트',labelpad=10)
    axes[0].set_ylim(1450,4450)
    axes[0].text(5,3600,'J5 약 180초간 개방 수준',color=colors[0])
    axes[1].set_ylim(4,36)
    axes[1].set_yticks((5,10,15,20,25,30,35))
    axes[1].text(187,32.3,'31.23°C',color=colors[0],weight='bold')
    axes[1].text(257,32.3,'31.31°C',color=colors[1],weight='bold')
    axes[1].text(235,6,'순간 변동',ha='right',color=colors[1])
    axes[2].set_xlabel('경과 시간 (초)',labelpad=9)
    fig.text(.052,.038,'온도 환산 범위 밖의 값과 불완전한 평균은 온도 선에서 제외했다. 전류 센서 분리 후의 ADC 카운트는 전류로 해석하지 않는다.',color='#43576b',fontsize=10)
    fig.savefig(HERE/'response.png',dpi=130)
    plt.close(fig)


def verify_csv(data, path):
    output = StringIO()
    writer = csv.DictWriter(output, fieldnames=list(data[0]), lineterminator='\n')
    writer.writeheader()
    writer.writerows(data)
    if '--write' in sys.argv and not path.exists():
        with path.open('x', encoding='utf-8', newline='') as f:
            f.write(output.getvalue())
    assert path.read_text(encoding='utf-8') == output.getvalue(), path


def main():
    if not __debug__:
        raise RuntimeError('Run without -O for evidence checks')
    for line in (HERE / 'SHA256SUMS').read_text().splitlines():
        digest, name = line.split('  ', 1)
        assert sha256((HERE / name).read_bytes()).hexdigest() == digest, name
    series = [read_part(1),read_part(2)]
    data = series[0][0]+series[1][0]
    verify_csv(data, HERE / 'temperature.csv')
    check, _ = read_part(3)
    verify_csv(check, HERE / 'recheck/temperature.csv')
    assert len(check) == 72
    for pin in ('pc2','pc3'):
        assert all(row[pin+'_status'] == 'nominal' for row in check)
        values = [float(row[pin+'_nominal_c']) for row in check]
        codes = [float(row[pin+'_counts']) for row in check]
        jump = max(abs(a-b) for a,b in zip(values,values[1:]))
        print('recheck',pin, 'counts', min(codes),max(codes),
              'nominal range',min(values),max(values),'largest step', round(jump,5),
              'first/last 10 s',round(mean(values[:10]),3), round(mean(values[-10:]),3))
    print('First boot only')
    summary(data)
    if '--plot' in sys.argv:
        plot(series)


if __name__ == '__main__':
    main()
