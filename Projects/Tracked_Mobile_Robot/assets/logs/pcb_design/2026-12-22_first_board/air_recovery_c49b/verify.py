"""Replay only the archived C-49b records. No network, serial port, or board commands."""
from collections import Counter
import gzip
from itertools import groupby
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
CAP = HERE / "usb"
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import diagnostics, replay

if not __debug__:
    sys.exit("Run without -O")


def runs(values):
    return [(key, sum(1 for _ in group)) for key, group in groupby(values)]


raw = (CAP / "raw.bin").read_bytes()
with gzip.open(CAP / "reads.time.gz", "rt") as f:
    assert sum(int(line.split()[1]) for line in f) == len(raw)
lines = raw.splitlines(keepends=True)
assert len(lines) == 9160 and all(r.isascii() and r.endswith(b"\r\n") for r in lines)
assert not any(b"AIR48," in r for r in lines)
boundary, = [i for i, line in enumerate(lines) if line.startswith(b"IMU_PKT,")]
assert lines[boundary - 1].startswith(b"SENSOR_LINK,")
assert lines[boundary + 1].startswith(b"IMU_START,")
rows, monitor = replay(CAP)
assert len(rows) == 1761 and monitor.issues == 0
assert runs(r["boot"] for r in rows) == [(1, 658), (2, 1103)]
keys = {}
for b, segment, offset, ntemp, ngyro, expected_err in (
    (1, lines[:boundary], 358, 65, 655, 1),
    (2, lines[boundary:], 234, 110, 1099, 0),
):
    assert segment.count(b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n") == 1
    diag = diagnostics(segment)
    assert len(diag) == (66 if b == 1 else 110)
    for r in diag:
        assert r["err"] == r["irq"] == r["ore"] == expected_err
        assert not any(r[k] for k in ("fe", "ne", "pe", "ring", "lost", "reject", "tx"))
    enc = []
    for line in segment:
        if not line.startswith(b"ENC,"):
            continue
        m = re.fullmatch(rb"ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r\n", line)
        assert m, line
        seq, ms, tim3, tim5 = map(int, m.groups())
        assert seq == len(enc) + 1 and (not enc or ms > enc[-1][0])
        # main.c negates the TIM3 displacement for the left track.
        enc.append((ms, 32768 - tim3, tim5 - 2147483648))
    expected = ([((0, 0), 413), ((-2, -1), 246)] if b == 1
                else [((0, 0), 375), ((1, 1), 728)])
    assert runs(r[1:] for r in enc) == expected
    adc = [r for r in rows if r["boot"] == b]
    assert sum("j5_c" in r and "j6_c" in r for r in adc) == ntemp
    for seq, r in enumerate(adc, 1):
        assert r["seq"] == seq and r["ms"] == offset + seq * 100
        assert r["usb_err"] == 0
    change = enc[expected[0][1]][0]
    edge = next(r["ms"] for r in adc if (r["j7_v"] > 1 if b == 1 else r["j7_v"] < 12))
    assert (edge, change) == ((41658, 41659) if b == 1 else (37734, 37762))
    gyro = [g[2:] for g in monitor.gyro_records if g[1] == b]
    assert len(gyro) == ngyro and all(y[0] > x[0] and (y[1] - x[1]) % 256 == 1
                                      for x, y in zip(gyro, gyro[1:]))
    keys[b] = ({(r["seq"], r["ms"], round(r["j7_v"] * 1e6), round(r["j8_v"] * 1e6),
                 r["k1"]) for r in adc}, set(gyro))
    print(f"STM {b}: ADC {len(adc)}, gyro {len(gyro)}, ENC {len(enc)}, count runs {expected}")

assert runs(r["k1"] for r in rows) == [
    ("PENDING", 1), ("BOTH_LOW", 411), ("UNRESOLVED", 1), ("PENDING", 1), ("J7_ONLY", 244),
    ("PENDING", 1), ("J7_ONLY", 373), ("PENDING", 1), ("UNRESOLVED", 728)]
assert max(r["j8_v"] for r in rows) == 0.015825
assert (rows[-1]["j7_v"], rows[-1]["j8_v"]) == (0.053659, 0.011944)
assert min(r["j7_v"] for r in rows[-728:]) > 0.050
http = [json.loads(r) for r in (CAP / "status.jsonl").read_text().splitlines()]
assert len(http) == 1049
assert runs((r["pair41"]["state"], r["state"], r["reason"]) for r in http) == [
    (("MATCH", "FAULT", "ESTOP_ACTIVE"), 294),
    (("MATCH", "FAULT", "ESTOP_LATCHED"), 70),
    (("STALE", "FAULT", "ESTOP_LATCHED"), 1),
    (("RESTART", "DISARMED", "BOOT"), 50),
    (("MATCH", "DISARMED", "DISARM"), 71),
    (("MATCH", "FAULT", "ESTOP_ACTIVE"), 563)]
assert runs((r["boot_id"], r["pair41"]["stm"], r["last_seq"]) for r in http) == [
    ((75291877, 3190807717, 620021115), 365),
    ((75291877, 3190807717, 0), 50),
    ((3667321890, 1582161461, 2810788185), 634)]
assert all(r["k1"]["state"] == "J7_ONLY" for r in http[294:364] + http[415:568])
assert runs((int(r["left_count"]), int(r["right_count"])) for r in http) == [
    ((0, 0), 199), ((-2, -1), 166), ((0, 0), 204), ((1, 1), 480)]
assert [(r["stm_t_ms"], r["left_cps"], r["right_cps"]) for r in http
        if r["left_cps"] or r["right_cps"]] == [(41758, -20, -10)]
hits = Counter()
for i, r in enumerate(http):
    # RESTART retains the old paired ID, but the STM sensor clock has already restarted.
    b = 1 if i < 365 else 2
    assert r["startup_state"] == "READY" and r["pair41"]["mode"] == "AIR048"
    assert r["err"] == (1 if b == 1 else 0) and r["drop"] == 0
    assert r["encoder_valid"] and not r["encoder_arm_valid"]
    assert all(r[k] == 0 for k in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps"))
    if r["k1"]:
        k = r["k1"]
        assert k["valid"] and tuple(k[n] for n in ("seq", "ms", "j7_uv", "j8_uv", "state")) in keys[b][0]
        hits["k1"] += 1
    if r["gyro"]:
        assert tuple(r["gyro"][n] for n in ("rx_ms", "seq", "x_mrad_s", "y_mrad_s", "z_mrad_s")) in keys[b][1]
        hits["gyro"] += 1
assert hits == {"k1": 1047, "gyro": 1045}
poll_errors = (CAP / "wifi.log").read_text().splitlines()
assert Counter(t.split(" ", 1)[1] for t in poll_errors) == {"timed out": 25, "[Errno 113] No route to host": 3}
assert sum(t < http[0]["local_time"] for t in poll_errors) == 18
assert sum(http[414]["local_time"] < t < http[415]["local_time"] for t in poll_errors) == 10
print("1049 HTTP reports with zero PWM, 1047 K1 and 1045 gyro matches")
print("71 DISARMED/MATCH/J7_ONLY reports. Final J7 53.659 mV, J8 11.944 mV, UNRESOLVED.")

# Compare the earlier motor-isolated C-27 run without mixing its rows into C-49b.
prior = HERE.parent
k27 = [json.loads(row) for row in (prior / "k1_c27_status.jsonl").read_text().splitlines()[1:]]
s27 = {r["k1"]["seq"]: r["k1"] for r in k27 if r["k1"]}
enc27 = [tuple(map(int, m.groups())) for m in re.finditer(
    rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r?$",
    (prior / "k1_c27_233813.bin").read_bytes(), re.MULTILINE)]
assert runs((32768 - e[2], e[3] - 2147483648) for e in enc27) == [
    ((0, 0), 1827), ((1, -1), 455), ((0, 0), 1390)]
assert s27[1827]["j7_uv"] < 50000 and s27[1828]["j7_uv"] > 10000000
assert s27[2282]["j7_uv"] > 10000000 > s27[2283]["j7_uv"]
assert [enc27[n-1][1] - s27[n]["ms"] for n in (1828, 2283)] == [-33, 7]
assert s27[3022]["state"] == "BOTH_LOW" and s27[3022]["ms"] - s27[2283]["ms"] == 73900
print("C-27 also had two count transitions within 100 ms of sampled J7 power changes.")

if sys.argv[1:] == ["--write-page"]:
    from monitor_c46 import page

    # Indices are ADC rows with a matching received status, not switch timestamps.
    marks = [
        (115, "첫 연결", "두 전압이 낮고 STM32가 S0 잠금 신호를 보고했다."),
        (415, "전단 상승", "PWM은 0으로 유지됐다. 전단 상승 때 좌우 누적값이 −2, −1카운트 변했다."),
        (556, "S0 해제", "S0 입력이 해제로 바뀌어도 STM32가 ESTOP_LATCHED 상태를 유지했다."),
        (659, "B2 이후", "STM32는 DISARMED로 시작했다. ESP32가 재기동을 감지해 이전 연결의 선택을 차단했다."),
        (735, "웹 응답 공백", "ESP32 재기동 구간에 웹 응답이 끊겼다. USB에서 전단만 고전압이 유지됐다."),
        (804, "새 연결", "새 기동 번호로 두 보드가 일치했다. 전단만 고전압이고 좌우 출력과 카운트가 0이다."),
        (910, "S0 잠금", "STM32가 ESTOP_ACTIVE로 돌아왔다. 이때까지 후단 전압은 계속 0V 부근이었다."),
        (1035, "전단 하강", "전단 전압이 내려갈 때 좌우 누적값이 각각 +1카운트 변했다. PWM은 0이었다."),
        (1760, "기록 끝", "마지막 J7은 53.659mV다. 양쪽 저전압 복귀 기준인 50mV에 도달하기 전에 기록이 끝났다."),
    ]
    buttons = [f'<button type="button" data-at="{i}" onclick="jump({i})">{label}</button>'
               for i, label, _ in marks]
    notes = ["첫 웹 응답을 받기 전에는 USB 센서만 표시한다."] + [note for _, _, note in marks]
    html = page(rows).replace("C-46", "C-49b").replace("<title>", "<title>C-49b · ")
    html = html.replace("궤도 로봇 센서 모니터", "S0 잠금과 두 보드 재기동")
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
