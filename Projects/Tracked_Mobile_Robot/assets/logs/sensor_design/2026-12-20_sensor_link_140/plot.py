"""One-page comparison of recorded carpet order, side speeds and command duty."""
from pathlib import Path
import csv
import json
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.font_manager import FontProperties

HERE = Path(__file__).resolve().parent
data = json.loads((HERE/"summary.json").read_text())
runs = data["runs"]
with (HERE/"samples.csv").open() as src:
    samples = [r for r in csv.DictReader(src) if r["batch"] == "140"]
fonts = [FontProperties(fname=f"/usr/share/fonts/opentype/noto/NotoSansCJK-{w}.ttc")
         for w in ("Regular", "Bold")]
ink, muted, grid = "#113448", "#4A6678", "#D9E4E8"
blue, amber, green = "#075D9E", "#B44213", "#138075"
fig = plt.figure(figsize=(12.3, 8.7), facecolor="white")


def label(x, y, text, size=10, color=ink, bold=False):
    fig.text(x, y, text, fontsize=size, color=color, fontproperties=fonts[bold])


def chart(rect, x, y, ticks):
    ax = fig.add_axes(rect)
    ax.set(xlim=x, ylim=y, yticks=ticks)
    ax.tick_params(labelsize=9, colors=muted, length=0, pad=5)
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", color=grid, lw=.65)
    return ax


label(.048,.95,"TRACKED MOBILE ROBOT     /     SENSOR-LINK 140     •     2026.12.20",10,muted,True)
label(.048,.889,"카펫에서 출력은 더 높았지만 평균 속도는 목표에 못 미쳤다",21,ink,True)
label(.048,.841,"전진 400 CPS · 5초   /   후반 3초의 좌우 평균   /   기존 6건과 변경 후 3건",11,muted)
label(.66,.841,"▲  135   +10‰",10,green,True)
label(.758,.841,"■  137   +10‰",10,blue,True)
label(.86,.841,"●  140   +12‰",10,amber,True)
prior, now = [data["groups"][key]["late"] for key in ("before","140")]
for col, (key, name, ylimits, ticks, digits) in enumerate([
        ("cps", "엔코더 속도 (CPS)", (364,402), [370,380,390,400], 2),
        ("pwm_pm", "PWM 명령 (‰)", (89,95), [89,91,93,95], 2)]):
    x = .085+.477*col
    label(x, .769, name,13,ink,True)
    label(x+.17, .769, f"기존 {prior[key]:.{digits}f}    →    이번 {now[key]:.{digits}f}",11,ink,True)
    ax = chart([x,.513,.376,.216],(.76,3.24),ylimits,ticks)
    ax.set_xticks([1,2,3],["1회","2회","3회"],fontproperties=fonts[0])
    if key == "cps":
        ax.axhline(400,ls="--",color=ink,lw=1)
    for g, (color, marker, ls) in enumerate(((green,"^",":"),(blue,"s","--"),(amber,"o","-"))):
        values = [r["late"][key] for r in runs[g*3:g*3+3]]
        ax.plot([1,2,3], values, marker=marker, ls=ls, lw=2 if g==2 else 1.4,
                ms=7, mfc=color if g==2 else "white", color=color)
        if g == 2:
            for i,v in enumerate(values):
                ax.annotate(f"{v:.{1 if not col else 2}f}", (i+1,v), xytext=(0,-15 if not col else 8),
                            textcoords="offset points",ha="center",fontsize=9,color=color,weight="bold")
label(.048,.431,"이번 세 건의 좌우 속도 (CPS)",13,ink,True)
label(.46,.431,"━  왼쪽",10,blue,True)
label(.54,.431,"━  오른쪽",10,green,True)
label(.65,.431,"점선은 목표 400, 음영은 후반 3초",10,muted)
for i, run in enumerate(runs[-3:]):
    x = .078+.309*i
    rows = [p for p in samples if int(p["session"]) == run["session"]]
    edges = [(int(p["ms"])-int(rows[0]["ms"]))/1000 for p in rows]
    label(x,.372,f"{i+1}회    후반 좌 {run['late']['left']:.1f}  /  우 {run['late']['right']:.1f}",10.5,ink,True)
    ax = chart([x,.179,.26,.163],(0,4.6),(220,510),[250,300,350,400,450,500])
    ax.set_xticks([0,1,2,3,4,4.6])
    ax.axvspan(1.6,4.6,color="#F0F6F7",zorder=-1)
    ax.axhline(400,color=ink,ls="--",lw=.9)
    for side,c in zip("LR",(blue,green)):
        ax.stairs([int(p["cps_"+side]) for p in rows[1:]],edges,baseline=None,color=c,lw=1.25)
    label(x,.114,f"10% 출력 도달    {run['pwm_max']} / 94회",10,muted,True)
label(.048,.061,"하단 가로축은 첫 보정 이후 시간(초)이다. 10% 도달 횟수는 좌우 명령 47쌍을 따로 세었다.",10,muted)
label(.048,.026,"기존 시험은 대리석 주행 뒤에, 이번 시험은 첫 저장부터 카펫에서 진행했다. 순서가 다르고 전압 기록이 없어 설정 효과를 분리할 수 없다.",10,muted)
fig.savefig(HERE/"carpet140.pdf",metadata={"CreationDate":None})
fig.savefig(HERE/"carpet140.png",dpi=145)
