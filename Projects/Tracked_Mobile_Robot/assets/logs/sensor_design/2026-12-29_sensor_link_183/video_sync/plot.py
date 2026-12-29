"""Show the two independent time references and the observed chassis angle."""
import csv
from pathlib import Path
import sys

import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4]/'04_PC_Serial_Control/tools'))
from trk183_video import replay

ink, grey, red, blue, teal = '#132d43', '#465e73', '#bd4528', '#365db5', '#007665'
mpl.rcParams.update({'font.family': 'Noto Sans CJK JP', 'font.size': 11, 'text.color': ink,
                     'axes.labelcolor': grey, 'xtick.color': grey, 'ytick.color': grey,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.spines.left': False, 'axes.edgecolor': '#c6d4de'})
fig = plt.figure(figsize=(12.6, 7.3), facecolor='white')
fig.text(.06, .933, 'TRK183     /     카펫 우회전     •     2026.12.29     •     30 fps', color=teal, weight='bold')
fig.text(.058, .861, '모터 표시등과 STM32 기록으로 찾은 출력 종료 장면', size=21, weight='bold')
fig.text(.06, .803, '파란 띠는 점등 시점과 STM32 구동 시간으로 계산한 구간이다.  주황색 윤곽은 실제로 표시등이 어두워진 두 프레임 사이다.', color=grey)

with (HERE/'angles.csv').open() as f:
    angles = list(csv.DictReader(f))
for j, (r, lamps, part) in enumerate(replay(HERE, HERE.parent/'pivot_video')):
    left, width = .081+.472*j, .402
    name = Path(r['file']).stem
    heading = '갱신 지연' if r['reason'] == 'apply_late' else '설정 시간 도달'
    fig.text(left, .734, f"{name}      {heading}   ·   {r['reason']}", size=13, weight='bold', color=teal)
    fig.text(left, .686, f"STM32  {r['stm_duration_ms']:,} ms      영상  {r['indicator_ms']:,.0f} ms      차이  {r['difference_ms']:.0f} ms")
    top = fig.add_axes([left, .475, width, .161])
    bot = fig.add_axes([left, .224, width, .188])
    edge = r['off_pair'][1]
    n = [int(row['frame']) for row in part]
    for ax in (top, bot):
        ax.set_xlim(edge-4.3, edge+6.3)
        ax.set_xticks(range(edge-4, edge+7))
        ax.tick_params(axis='both', length=0, pad=5)
        ax.grid(axis='y', color='#e1e9f0', lw=.8)
        ax.axvspan(*r['predicted_off_frames'], color='#c6dafc', alpha=.7)
        ax.axvspan(*r['off_pair'], facecolor='none', lw=1.5, edgecolor=red)
    top.tick_params(labelbottom=False)
    top.set(ylabel='빨간 LED (%)', ylim=(-5, 117), yticks=[0, 50, 100])
    top.axhline(50, color=red, lw=1, ls=':')
    top.plot(n, lamps[:, 0]*100, 'o-', color=red, ms=4)
    top.plot(n, lamps[:, 1]*100, 's--', color='#80435a', ms=4, mfc='white', lw=1)
    top.text(edge+1.4, 81, '●  표시등 A    □  표시등 B', color=grey, size=10)
    data = [a for a in angles if a['clip']==name]
    frame = np.array([int(a['frame']) for a in data])
    yaw = -np.array([float(a['yaw_deg']) for a in data])
    peak = yaw.argmax()
    bot.plot(frame, yaw, 'o-', color=teal, ms=4, lw=2)
    bot.scatter(frame[peak], yaw[peak], s=70, color=teal, edgecolor='white', zorder=4)
    bot.set(xlabel='원본 프레임 번호', ylabel='우회전 각도 (°)',
            ylim=(np.min(yaw[frame >= edge-4])-.1, yaw[peak]+.28))
    bot.text(edge+.55, np.mean(bot.get_ylim()), f'최대 {yaw[peak]:.2f}°  ·  {frame[peak]}번', color=teal, weight='bold')
fig.text(.06, .089, '두 영상 모두 두 표시등의 신호가 50% 아래로 내려간 첫 프레임에서 차체의 우회전 각도가 가장 컸다.', weight='bold')
fig.text(.06, .042, '영상 한 프레임은 약 33 ms다. 표시등 지연과 카메라 노출 시각을 별도로 측정하지 않아 실제 제동 지연은 알 수 없다.', color=grey)
fig.savefig(HERE/'sync.png', dpi=115)
