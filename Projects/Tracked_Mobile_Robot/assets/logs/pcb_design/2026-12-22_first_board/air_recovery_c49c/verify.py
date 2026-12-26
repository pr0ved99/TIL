"""Offline consistency checks for this C-49c capture only. No device I/O."""
from collections import Counter
import gzip
from itertools import groupby
import json
from pathlib import Path
import re
from statistics import mean
import sys

HERE = Path(__file__).resolve().parent
CAP = HERE / "usb"
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import diagnostics, page, replay

if not __debug__:
    sys.exit("Run without -O")


def runs(values):
    return [(key, sum(1 for _ in group)) for key, group in groupby(values)]


data = (CAP / "raw.bin").read_bytes()
with gzip.open(CAP / "reads.time.gz", "rt") as f:
    assert len(data) == sum(int(s.split()[1]) for s in f)
lines = data.splitlines(keepends=True)
assert len(lines) == 19044 and b"AIR48," not in data
# Keep both interrupted USB lines verbatim. Never splice samples across a reset.
assert lines[7401] == b"SENSOR_LINK,poll_max_ms=1,enc_max_mIMU_PKT,len=276,ch=0,seq=0,data0=00\r\n"
assert lines[-1] == b"SENSOR_LINK,poll_max_ms=1,enc"
rows, monitor = replay(CAP)
assert (len(rows), monitor.issues, monitor.problem) == (3662, 2, "trailing partial USB record")
assert runs(r["issues"] for r in rows) == [(0, 1423), (1, 2239)]
volt, gyro = {}, {}
for b, part, count, offset, ngyro, expected in (
    (1, lines[:7401], 1423, 358, 1420, [((0, 0), 914), ((-2, 0), 510)]),
    (2, lines[7402:-1], 2239, 234, 2235, [((0, 0), 622), ((1, 0), 1617)]),
):
    diag = diagnostics(part)
    assert len(diag) == (142 if b == 1 else 224)
    assert all(d["err"] == d["irq"] == d["ore"] == 2-b for d in diag)
    assert not any(d[k] for d in diag for k in ("fe", "ne", "pe", "ring", "lost", "reject", "tx"))
    counts = [(int(x[1]), int(x[2]), 32768-int(x[3]), int(x[4])-2147483648)
              for x in re.finditer(rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r\n",
                                   b"".join(part), re.M)]
    assert all(t[0] == i+1 for i, t in enumerate(counts))
    assert runs(t[2:] for t in counts) == expected
    a = [r for r in rows if r["boot"] == b]
    assert len(a) == count and sum("j5_c" in r and "j6_c" in r for r in a) == count//10
    assert all(t["seq"] == i and t["ms"] == offset+100*i and t["usb_err"] == 0
               for i, t in enumerate(a, 1))
    g = [m[2:] for m in monitor.gyro_records if m[1] == b]
    assert len(g) == ngyro
    assert all(y[0] > x[0] and (y[1]-x[1]) % 256 == 1 for x, y in zip(g, g[1:]))
    volt[b] = {(n["seq"], n["ms"], round(n["j7_v"]*1e6), round(n["j8_v"]*1e6), n["k1"]) for n in a}
    gyro[b] = set(g)
    print(f"STM {b}: {count} ADC pairs, {len(g)} gyro, {len(counts)} encoders, {expected}")
    for key, seg in groupby(a, lambda r: r["k1"]):
        rec = list(seg)
        if len(rec) >= 10 and key in ("BOTH_LOW", "J7_ONLY", "BOTH_HIGH"):
            print(key, len(rec), rec[0]["pc_time"], "J3..J8 means",
                  *(round(mean(t[k] for t in rec if k in t), 6)
                    for k in ("j3_v", "j4_v", "j5_c", "j6_c", "j7_v", "j8_v")))

high = [r for r in rows if r["k1"] == "BOTH_HIGH"]
assert len(high) == 90 and (high[0]["ms"], high[-1]["ms"]) == (25834, 34734)
assert round(max(abs(x["j7_v"]-x["j8_v"]) for x in high)*1e6) == 6237
assert a[345]["j8_v"] == 0.831441 and a[346]["j8_v"] == 0.009413
assert a[621]["k1"] == "PENDING" and a[622]["j7_v"] < 10
assert a[1407]["ms"] - a[622]["ms"] == 78500
assert len(a[1407:]) == 832 and all(r["k1"] == "BOTH_LOW" for r in a[1407:])
assert (a[-1]["j7_v"], a[-1]["j8_v"]) == (0.024302, 0.012945)

http = [json.loads(l) for l in (CAP / "status.jsonl").read_text().splitlines()]
assert len(http) == 2280
assert runs((r["boot_id"], r["pair41"]["stm"], r["last_seq"]) for r in http) == [
    ((197163308, 3771518070, 1601898091), 852), ((197163308, 3771518070, 0), 41),
    ((1505994139, 3209208081, 4125925492), 1387)]
assert runs((r["pair41"]["state"], r["reason"]) for r in http) == [
    (("MATCH", "ESTOP_ACTIVE"), 711), (("MATCH", "ESTOP_LATCHED"), 139),
    (("RX", "ESTOP_LATCHED"), 2), (("RESTART", "BOOT"), 41),
    (("MATCH", "DISARM"), 141), (("MATCH", "ESTOP_ACTIVE"), 1246)]
assert runs(r["k1"]["state"] for r in http[893:1034]) == [
    ("J7_ONLY", 80), ("UNRESOLVED", 1), ("PENDING", 1), ("BOTH_HIGH", 59)]
assert http[1034]["stm_t_ms"] == http[1034]["k1"]["ms"] == 34834
assert all(r["k1"]["state"] == "BOTH_LOW" for r in http[-539:])
assert [(r["stm_t_ms"], r["left_cps"], r["right_cps"]) for r in http
        if r["left_cps"] or r["right_cps"]] == [(62634, 10, 0)]
# The paired STM identifier is stale during RESTART. Split by the STM clock.
assert [i for i in range(1, len(http)) if http[i]["stm_t_ms"] < http[i-1]["stm_t_ms"]] == [852]
hits = Counter()
for i, r in enumerate(http):
    b = 1 if i < 852 else 2
    assert r["pair41"]["mode"] == "AIR048" and r["startup_state"] == "READY"
    assert r["err"] == 2-b and r["drop"] == 0 and not r["encoder_arm_valid"]
    assert all(r[k] == 0 for k in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps"))
    if r["k1"]:
        k = r["k1"]
        assert k["valid"] and tuple(k[n] for n in ("seq", "ms", "j7_uv", "j8_uv", "state")) in volt[b]
        hits["k1"] += 1
    if r["gyro"]:
        assert tuple(r["gyro"][n] for n in ("rx_ms", "seq", "x_mrad_s", "y_mrad_s", "z_mrad_s")) in gyro[b]
        hits["gyro"] += 1
assert hits == {"k1": 2277, "gyro": 2276}
errors = (CAP / "wifi.log").read_text().splitlines()
assert len(errors) == 37 and sum(t < http[0]["local_time"] for t in errors) == 22
assert sum(http[892]["local_time"] < t < http[893]["local_time"] for t in errors) == 10
assert not any(http[975]["local_time"] < t < http[1035]["local_time"] for t in errors)
print("2280 HTTP reports with zero PWM. 2277 K1 and 2276 gyro matches. Final BOTH_LOW.")
print("Known gaps: STM reset and USB disconnect partial lines, 37 HTTP failures.")

if sys.argv[1:] == ["--write-page"]:
    # Links to actual received blocks, not estimates of button press times.
    marks = [
        (152, "첫 연결", "두 보드가 연결됐다. S0 잠금 신호와 좌우 PWM 0이 보인다."),
        (915, "전단 상승", "J7만 높고 왼쪽 엔코더는 −2카운트 변했다. 사용자는 궤도 정지를 확인했다."),
        (1216, "S0 해제", "S0 해제 뒤에도 STM32가 잠금을 유지한다."),
        (1425, "재기동", "STM32가 재기동했다. 여기부터 보이는 불일치 누계 1건은 재기동 경계의 잘린 진단 줄이다."),
        (1556, "새 연결", "기동 번호를 다시 확인했다. J7만 높고 좌우 PWM은 0이다."),
        (1681, "양쪽 고전압", "J8 상승 후 양쪽 고전압이 90표본 이어졌다. 준비 버튼은 계속 비활성이었다는 사용자 보고가 있다."),
        (1769, "S0 복귀", "S0 잠금이 처음 보고된 시각의 J8은 0.831V였다. 버튼을 누른 시점과 전압 하강의 정확한 선후는 알 수 없다."),
        (2048, "전단 하강", "J7 하강 때 왼쪽 엔코더가 +1카운트 변했다. 좌우 PWM은 0이다."),
        (2832, "양쪽 저전압", "J7이 10V 미만으로 내려간 첫 표본부터 78.5초 뒤 두 전압이 모두 저전압으로 판정됐다."),
        (3661, "마지막 표본", "양쪽 저전압 832표본을 확보했다. USB를 분리할 때 마지막 진단 한 줄이 중간에 끊겼다."),
    ]
    buttons = [f'<button type="button" data-at="{i}" onclick="jump({i})">{label}</button>'
               for i, label, _ in marks]
    notes = ["첫 웹 응답을 받기 전에는 USB 센서만 표시한다."] + [note for _, _, note in marks]
    html = page(rows).replace("C-46", "C-49c").replace("<title>", "<title>C-49c · ")
    html = html.replace("궤도 로봇 센서 모니터", "K1 전환과 S0 재잠금")
    html = html.replace("<main>", """<main>
<section id="steps" class="row" aria-label="저장 시점으로 이동">
""" + "\n".join(buttons) + """
</section>
<p id="note49" style="margin-top:10px"></p>""")
    html = html.replace("</style>", """
#steps{gap:7px}#steps button[aria-pressed=true]{background:#125359;color:white;border-color:#125359}
</style>""")
    html = html.replace("function paint(){", """function paint(){
 const steps=[...document.querySelectorAll("#steps button")];
 const mark=steps.reduce((n,button,j)=>i>=Number(button.dataset.at)?j:n,-1);
 steps.forEach((button,j)=>button.setAttribute("aria-pressed",String(j===mark)));
 put("note49", """ + json.dumps(notes, ensure_ascii=False) + """[mark+1]);""")
    # The general monitor labels every non-ACTIVE reason as unconfirmed.
    old, = [s for s in html.splitlines() if s.strip().startswith('badge("stop",')]
    html = html.replace(old, """ badge("stop",!net?"S0 미확인":
 r.reason==="ESTOP_ACTIVE"?"S0 잠금 신호":
 r.reason==="ESTOP_LATCHED"?"S0 해제 · STM32 잠금 유지":
 r.state==="DISARMED"?"STM32 · DISARMED":"상태 미확인","quiet");""")
    (HERE / "monitor.html").write_text(html, encoding="utf-8")
