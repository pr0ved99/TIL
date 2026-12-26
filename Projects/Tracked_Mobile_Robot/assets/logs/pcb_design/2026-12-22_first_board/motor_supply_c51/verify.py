"""Check this no-command C-51 recording offline using the existing C-46 decoder."""
from datetime import datetime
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
    return [(k, sum(1 for _ in g)) for k, g in groupby(values)]


data = (CAP / "raw.bin").read_bytes()
with gzip.open(CAP / "reads.time.gz", "rt") as f:
    assert len(data) == sum(int(line.split()[1]) for line in f)
lines = data.splitlines(keepends=True)
assert len(lines) == 18118 and b"AIR48," not in data
assert lines[-1] == b"SENSOR_LINK,poll_max_ms=2,enc_max_ms=5,gyro_n=3480,imu="
rows, monitor = replay(CAP)
assert (len(rows), monitor.issues, monitor.problem) == (3485, 1, "trailing partial USB record")
assert all(r["boot"] == 1 and r["seq"] == n and r["ms"] == 358 + 100*n
           and not r["issues"] and not r["usb_err"] for n, r in enumerate(rows, 1))
assert sum("j5_c" in r and "j6_c" in r for r in rows) == 348

diag = diagnostics(lines[:-1])
assert len(diag) == 348 and all(d["err"] == d["irq"] == d["ore"] == 1 for d in diag)
assert not any(d[k] for d in diag for k in ("fe", "ne", "pe", "ring", "lost", "reject", "tx"))
enc = [(int(m[1]), int(m[2]), 32768-int(m[3]), int(m[4])-2147483648)
       for m in re.finditer(rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r\n", data, re.M)]
assert all(r[0] == n for n, r in enumerate(enc, 1))
assert runs(r[2:] for r in enc) == [((0, 0), 1644), ((2, -1), 313), ((3, -3), 1527)]
assert [r[1:] for p, r in zip(enc, enc[1:]) if r[2:] != p[2:]] == [
    (164847, 2, -1), (196188, 3, -3)]
gyro = [r[2:] for r in monitor.gyro_records]
assert len(gyro) == 3480 and all(b[0] > a[0] and (b[1]-a[1]) % 256 == 1
                                 for a, b in zip(gyro, gyro[1:]))
gyro_keys = set(gyro)
volts = {(r["seq"], r["ms"], round(r["j7_v"]*1e6), round(r["j8_v"]*1e6), r["k1"])
         for r in rows}

assert runs(r["k1"] for r in rows) == [
    ("PENDING", 1), ("BOTH_LOW", 1643), ("PENDING", 2), ("J7_ONLY", 95),
    ("UNRESOLVED", 1), ("PENDING", 1), ("BOTH_HIGH", 53), ("REVIEW", 1),
    ("UNRESOLVED", 876), ("PENDING", 1), ("UNRESOLVED", 1), ("PENDING", 1),
    ("BOTH_LOW", 809)]
for state, group in groupby(rows, key=lambda r: r["k1"]):
    part = list(group)
    if len(part) >= 10 and state != "UNRESOLVED":
        print(state, len(part), part[0]["ms"], part[-1]["ms"], "J3..J8 means",
              *(round(mean(r[k] for r in part if k in r), 6)
                for k in ("j3_v", "j4_v", "j5_c", "j6_c", "j7_v", "j8_v")))

high = [r for r in rows if r["k1"] == "BOTH_HIGH"]
assert (high[0]["ms"], high[-1]["ms"]) == (174758, 179958)
assert round(max(abs(r["j7_v"]-r["j8_v"]) for r in high)*1e6) == 5353
assert (1797, 180058, 12586868, 12248775, "REVIEW") in volts
assert data.count(b"state=REVIEW,reason=pair_gap") == 1
assert (1798, 180158, 12605354, 3195772, "UNRESOLVED") in volts
# These intervals use sampled voltages only. Neither switch press is timestamped.
for channel, fall, low in (("j8_v", 180158, 207058), ("j7_v", 196258, 267758)):
    after = [r for r in rows if r["ms"] > high[-1]["ms"]]
    assert next(r["ms"] for r in after if r[channel] < 10) == fall
    assert next(r["ms"] for r in after if r[channel] <= .05) == low
    print(channel, "10 V to first <=50 mV (ms)", low-fall)
assert next(r["ms"] for r in after if r["k1"] == "BOTH_LOW") == 268058

http = [json.loads(line) for line in (CAP / "status.jsonl").read_text().splitlines()]
assert len(http) == 2209
assert len({(r["boot_id"], r["pair41"]["stm"], r["last_seq"]) for r in http}) == 1
assert runs(r["reason"] for r in http) == [
    ("ESTOP_ACTIVE", 1011), ("ESTOP_LATCHED", 75), ("ESTOP_ACTIVE", 1123)]
assert http[1085]["stm_t_ms"] == 179958 and http[1086]["stm_t_ms"] == 180158
assert [(r["stm_t_ms"], r["left_cps"], r["right_cps"]) for r in http
        if r["left_cps"] or r["right_cps"]] == [(164958, 20, -10)]
for r in http:
    assert r["pair41"]["mode"] == "AIR048" and r["pair41"]["state"] == "MATCH"
    assert r["startup_state"] == "READY" and r["state"] == "FAULT"
    assert r["stm_connected"] and not r["stm_stale"] and r["encoder_valid"]
    assert not r["encoder_arm_valid"] and r["err"] == 1 and r["drop"] == 0
    assert all(r[k] == 0 for k in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps"))
    k = r["k1"]
    assert k["valid"] and tuple(k[n] for n in ("seq", "ms", "j7_uv", "j8_uv", "state")) in volts
    assert tuple(r["gyro"][n] for n in ("rx_ms", "seq", "x_mrad_s", "y_mrad_s", "z_mrad_s")) in gyro_keys
errors = (CAP / "wifi.log").read_text().splitlines()
assert len(errors) == 26 and all(t < http[0]["local_time"] for t in errors)
times = [datetime.fromisoformat(r["local_time"]) for r in http]
print("Largest HTTP receipt gap (s)", max((b-a).total_seconds() for a, b in zip(times, times[1:])))
print("2209 zero PWM reports, K1 and gyro match. Two changes in encoder counts. Final BOTH_LOW.")

if sys.argv[1:] == ["--write-page"]:
    # Row numbers below are zero-based. The network column uses the latest received report.
    marks = [
        (166, "첫 연결", "두 보드 통신 확인. S0 잠금 신호와 좌우 PWM 0이 보인다."),
        (1646, "전단 상승", "J7 상승 때 엔코더가 좌 +2, 우 −1카운트 변했다. J8은 아직 낮다."),
        (1685, "S0 해제", "두 보드의 기동 번호가 그대로다. STM32가 비상정지 잠금을 유지했다."),
        (1743, "K1 전환", "양쪽 고전압으로 판정한 53표본이 시작된다. 이 구간에서 엔코더 카운트는 일정하다."),
        (1796, "전압차 338 mV", "J8 하강에 걸친 한 표본에서 전압차가 100 mV를 넘었다. 이 화면의 통신 상태는 직전 수신값이다."),
        (1798, "S0 재잠금", "재잠금이 처음 보고된 STM32 시각은 180158 ms다. 당시 J8은 3.196 V였고 전압이 계속 내려갔다."),
        (1960, "전단 하강", "전단 하강 때 좌 +1, 우 −2카운트 변화. J8은 이미 0.2 V 미만이다."),
        (2066, "후단 50 mV 이하", "J8이 10 V 미만이 된 첫 표본으로부터 26.9초 뒤다. 궤도 정지 시간은 이 값으로 알 수 없다."),
        (2676, "양쪽 저전압", "J7이 10 V 미만이 된 첫 표본에서 71.8초 후 두 전압이 모두 저전압 판정으로 돌아왔다."),
        (3484, "마지막 전압", "USB 분리 전 마지막 완전한 전압 표본이다. 바로 뒤의 진단 한 줄은 중간에서 잘렸다."),
    ]
    buttons = [f'<button type="button" data-at="{i}" onclick="jump({i})">{label}</button>'
               for i, label, _ in marks]
    notes = ["첫 웹 응답을 받기 전에는 USB 센서만 표시한다."] + [note for _, _, note in marks]
    html = page(rows).replace("C-46", "C-51").replace("<title>", "<title>C-51 · ")
    html = html.replace("궤도 로봇 센서 모니터", "B+선 복원 후 무입력 정지")
    html = html.replace("<main>", """<main>
<section id="steps" class="row" aria-label="저장 시점으로 이동">
""" + "\n".join(buttons) + """
</section>
<p id="note51" style="margin-top:10px"></p>""")
    html = html.replace("</style>", """
#steps{gap:7px}#steps button[aria-pressed=true]{background:#125359;color:white;border-color:#125359}
</style>""")
    html = html.replace("function paint(){", """function paint(){
 const steps=[...document.querySelectorAll("#steps button")];
 const mark=steps.reduce((n,button,j)=>i>=Number(button.dataset.at)?j:n,-1);
 steps.forEach((button,j)=>button.setAttribute("aria-pressed",String(j===mark)));
 put("note51", """ + json.dumps(notes, ensure_ascii=False) + """[mark+1]);""")
    # The general monitor labels every non-ACTIVE reason as unconfirmed.
    old, = [s for s in html.splitlines() if s.strip().startswith('badge("stop",')]
    html = html.replace(old, """ badge("stop",!net?"S0 미확인":
 r.reason==="ESTOP_ACTIVE"?"S0 잠금 신호":
 r.reason==="ESTOP_LATCHED"?"S0 해제 · STM32 잠금 유지":
 r.state==="DISARMED"?"STM32 · DISARMED":"상태 미확인","quiet");""")
    (HERE / "monitor.html").write_text(html, encoding="utf-8")
