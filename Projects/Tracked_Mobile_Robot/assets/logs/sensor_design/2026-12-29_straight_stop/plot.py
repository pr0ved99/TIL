"""Plot the optical reference and the displacement on the same camera timeline."""
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

from analyze import HERE, process

ink, grey, red, teal, blue = '#112e44', '#466076', '#bf4b32', '#007665', '#365db5'
mpl.rcParams.update({'font.family':'Noto Sans CJK JP', 'font.size':11, 'text.color':ink,
                     'axes.labelcolor':grey, 'xtick.color':grey, 'ytick.color':grey,
                     'axes.spines.top':False, 'axes.spines.right':False,
                     'axes.spines.left':False, 'axes.edgecolor':'#c6d4de'})
fig = plt.figure(figsize=(12, 7.4), facecolor='white')
fig.text(.065, .938, '카펫 직진    /    2026.12.21     •     목표 400 CPS     •     5초     •     30 fps',
         size=11, weight='bold', color=teal)
fig.text(.063, .867, '두 영상 모두 표시등이 어두워진 다음 프레임에서 가장 멀리 전진했다',
         size=18, weight='bold')
fig.text(.065, .814, '가로축 0은 두 빨간 LED의 색 신호가 처음 50% 아래로 내려간 프레임이다.  한 칸은 약 33 ms다.', color=grey)
for col, (data, red_signal, pos) in enumerate(process()):
    x, width = .085 + .47*col, .394
    top = fig.add_axes([x, .555, width, .13])
    bottom = fig.add_axes([x, .245, width, .235])
    t = np.arange(data['frames']) - data['red_edges_by_percent'][50][0][1]
    c = (blue, teal)[col]
    rows = data['pads']['by_reference']
    fig.text(x, .737, f"{data['run']}회    {data['source']}     /     기준 프레임 {rows[1]['frame']}",
             color=c, size=12, weight='bold')
    for ax in (top, bottom):
        ax.set_xlim(-3.25, 6.25)
        ax.set_xticks(range(-3, 7))
        ax.tick_params(axis='both', length=0, pad=5)
        ax.grid(axis='y', color='#e1e9f0', lw=.8)
        ax.axvline(0, color=grey, ls='--', lw=1)
    top.tick_params(labelbottom=False)
    top.set(ylim=(-8, 127), yticks=[0,50,100], ylabel='빨간 LED (%)')
    top.axhline(50, color=red, lw=.8, ls=':')
    top.plot(t, red_signal[:, 0]*100, 'o-', color=red, ms=4)
    top.plot(t, red_signal[:, 1]*100, 's--', color='#80435a', ms=4, mfc='white', lw=1)
    top.text(2, 79, '●  화면 왼쪽    □  화면 오른쪽', color=grey, size=10)
    delta = pos['pads']-data['pads']['final_mm']
    bottom.set(ylim=(-3.9, 1.55), yticks=[-3,-2,-1,0,1], ylabel='최종 위치 기준 (mm)',
               xlabel='기준에서 지난 프레임 수')
    bottom.axhspan(-.3, .3, color='#e5f3ef', zorder=0)
    bottom.axhline(0, lw=.8, color=teal)
    bottom.plot(t, delta, 'o-', ms=4, lw=2, color=c)
    bottom.scatter([1], [delta[t==1][0]], color=c, edgecolor='white', s=75, zorder=4)
    bottom.text(1.45, .73, f"최대 +{data['pads']['peak_minus_final_mm']:.2f} mm", weight='bold', color=c)
    bottom.text(.05, -1.78, f"0번 위치 → 최대    +{rows[1]['to_peak_mm']:.2f} mm", weight='bold')
    bottom.text(.05, -2.78, f"직전 위치 → 최대    +{rows[0]['to_peak_mm']:.2f} mm", color=grey)
fig.text(.065, .094, '옅은 녹색 띠는 최종 위치 ±0.3 mm다.  영상 속 기판 위치를 추적했고 배경 움직임을 뺐다.', color=grey)
fig.text(.065, .047, 'STM32 정지 결정과 영상 사이의 시차는 미확정이다. 이 값을 Nav2 정지 여유로 적용하지 않는다.',
         weight='bold', color=ink)
fig.savefig(HERE/'stop.png', dpi=135)
