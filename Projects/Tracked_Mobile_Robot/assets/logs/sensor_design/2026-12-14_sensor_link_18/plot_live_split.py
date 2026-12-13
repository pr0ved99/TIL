"""Timeline of real run06 timestamps. The ESP row is relative to its own clock."""
import gzip
import json
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties
import numpy as np

from analyze import bag, HERE, stamp, when

root = HERE / "run06"
data, _ = bag(root)
with gzip.open(root / "status.ndjson.gz") as f:
    rows = list(map(json.loads,f))
times = np.array([r["monotonic_ns"] for r in rows])
i = np.argmax(np.diff(times))
pc = (times-times[i])/1e6
esp = np.array([r["status"]["uptime_ms"] for r in rows])
esp -= esp[i]
gap = pc[i+1]
navy, teal, orange, grey = "#133454","#007872","#bd4816","#47647b"


def font(n, bold=False):
    weight = "Bold" if bold else "Regular"
    return FontProperties(fname=f"/usr/share/fonts/opentype/noto/NotoSansCJK-{weight}.ttc",size=n)


fig = plt.figure(figsize=(10.8,5.2),facecolor="white",dpi=130)
fig.text(.045,.91,"TMR     /     SENSOR-LINK-18     ·     06회차     /     01시 59분 56초",color=teal,fontproperties=font(11,True))
fig.text(.045,.80,"상태 처리가 403 ms 비어 있는 동안 라이다 스캔 4개가 들어왔다",color=navy,fontproperties=font(17,True))
ax=fig.add_axes([.21,.255,.74,.43])
ax.set_xlim(-160,620)
ax.set_ylim(-.45,3.5)
ax.axvspan(0,gap,color="#fff0db")
for j,ts in enumerate([esp,pc]+[(np.array([stamp(m) for m in data[k]])-when(rows[i]))*1000 for k in ("/c1_live/scan","/odom")]):
    y=3-j
    ax.axhline(y,color="#cbdce6",lw=.9)
    ax.scatter(ts,np.full(len(ts),y),color=[grey,orange,teal,navy][j],s=33,zorder=3)
ax.text(gap/2,3.61,"PC 상태 처리 공백   402.59 ms",ha="center",color=orange,fontproperties=font(11,True))
ax.annotate("7개가 0.81 ms에 몰림",xy=(gap,2),xytext=(gap+15,2.45),color=orange,
            arrowprops=dict(arrowstyle="-",color=orange),fontproperties=font(10,True))
ax.set_yticks([3,2,1,0],["ESP 상태 시각","PC 상태 처리","LiDAR 스캔","EKF 외부 위치"],fontproperties=font(10,True))
ax.tick_params(length=0,colors=navy,pad=9)
ax.set_xticks([-100,0,100,200,300,400,500,600])
ax.spines[:].set_visible(False)
fig.text(.21,.135,"마지막 정상 상태를 기준으로 지난 시간 (ms)",fontproperties=font(10),color=grey)
fig.text(.045,.046,"ESP와 PC는 각자 기준점을 0으로 맞췄다. ESP 시각은 상태 작성 시점이며 실제 무선 송신 시각은 알 수 없다.",fontproperties=font(10),color=grey)
fig.savefig(HERE / "live_gap.png")
