"""Offline only. Check USB boundaries and ESP32 observations of the stopped C-52 attempt."""
from collections import Counter
from datetime import datetime
import gzip
from itertools import groupby
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
CAP = HERE / "usb"
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import diagnostics, page, replay

if not __debug__:
    sys.exit("Run without -O")

raw = (CAP / "raw.bin").read_bytes()
with gzip.open(CAP / "reads.time.gz", "rt") as f:
    assert len(raw) == sum(int(line.split()[1]) for line in f)
lines = raw.splitlines(keepends=True)
assert len(lines) == 29990 and b"AIR48," not in raw
assert lines[7621].startswith(b"TEMP_AVG,seq=90,") and b"IMU_PKT," in lines[7621]
rows, monitor = replay(CAP)
assert (len(rows), monitor.issues, monitor.problem, monitor.air_end) == (5768, 1, "TEMP_AVG", None)
assert len(monitor.gyro_records) == 5751
assert sum("j5_c" in r and "j6_c" in r for r in rows) == 575
boots = raw.split(b"ENC_SELF_TEST,")[1:]
assert len(boots) == 4
changes = []
for b, data in enumerate(boots, 1):
    section = [r for r in rows if r["boot"] == b]
    assert len(section) == [644, 731, 89, 4304][b-1]
    assert all(r["seq"] == n and r["ms"] == section[0]["ms"] + (n-1)*100
               and r["usb_err"] == 0 for n, r in enumerate(section, 1))
    diag = diagnostics(data.splitlines(keepends=True))
    assert len(diag) == [64, 73, 9, 430][b-1]
    assert all(d["err"] == d["irq"] == d["ore"] == int(b == 1) for d in diag)
    assert not any(d[k] for d in diag for k in ("fe", "ne", "pe", "ring", "lost", "reject", "tx"))
    enc = [(int(m[1]), int(m[2]), 32768-int(m[3]), int(m[4])-2147483648)
           for m in re.finditer(rb"^ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r\n", data, re.M)]
    assert len(enc) == [645, 731, 90, 4300][b-1]
    assert enc[0][2:] == (0, 0) and all(e[0] == n for n, e in enumerate(enc, 1))
    changes.extend((b, *e[1:]) for prev, e in zip(enc, enc[1:]) if e[2:] != prev[2:])
    print("STM boot", b, section[0]["pc_time"], section[0]["j7_v"], section[0]["j8_v"])
assert changes == [(1, 56360, 1, -2), (4, 107964, 2, -2)]
high = [r for r in rows if r["k1"] == "BOTH_HIGH"]
assert len(high) == 1435 and high[0] is rows[1079] and high[-1] is rows[2515]
assert all(r["j8_v"] > 12.55 for r in rows[1078:2516])
assert [r["j8_v"] for r in rows if r["k1"] == "REVIEW"] == [10.890193]
assert rows[2516]["j8_v"] == 4.778423
assert rows[2540]["j7_v"] < 10 <= rows[2539]["j7_v"]
assert all(r["k1"] == "BOTH_LOW" for r in rows[3338:])
for key in ("j7_v", "j8_v", "j3_v", "j4_v", "j5_c", "j6_c"):
    values = [r[key] for r in high if key in r]
    print("BOTH_HIGH", key, len(values), min(values), max(values))

http = [json.loads(line) for line in (CAP / "status.jsonl").read_text().splitlines()]
assert len(http) == 3719
assert len(list(groupby(http, lambda a: a["boot_id"]))) == 2
assert all(a["startup_state"] == "READY" and a["pair41"]["mode"] == "AIR048"
           and not a["encoder_arm_valid"] and not a["drop"] for a in http)
assert not any(a[k] for a in http for k in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps"))
assert sum(a["stm_stale"] for a in http) == 4
assert sum(bool(a["left_cps"] or a["right_cps"]) for a in http) == 2
# Check full tuples. The sequence/tick alone can be repeated after a reset.
volts = {(r["seq"], r["ms"], round(r["j7_v"]*1e6), round(r["j8_v"]*1e6), r["k1"])
         for r in rows}
gyro = {g[2:] for g in monitor.gyro_records}
for name, fields, keys, total in (
        ("k1", "seq ms j7_uv j8_uv state", volts, 3708),
        ("gyro", "rx_ms seq x_mrad_s y_mrad_s z_mrad_s", gyro, 3705)):
    reports = [a[name] for a in http if a[name] is not None]
    assert len(reports) == total and all(tuple(o[k] for k in fields.split()) in keys for o in reports)
assert len((CAP / "wifi.log").read_text().splitlines()) == 30
times = [datetime.fromisoformat(r["local_time"]) for r in http]
assert max((b-a).total_seconds() for a, b in zip(times, times[1:])) == 9.971
assert not any(a["pair41"]["state"] == "MATCH" and a["state"] == "DISARMED" for a in http)
paired = [a for a in http if a["boot_id"] == http[-1]["boot_id"] and a["pair41"]["state"] == "MATCH"]
assert all(a["state"] == "FAULT" and not a["stm_stale"] for a in paired)
assert Counter((a["reason"], a["k1"]["state"]) for a in paired) == {
    ("ESTOP_ACTIVE", "J7_ONLY"): 90, ("ESTOP_LATCHED", "J7_ONLY"): 33,
    ("ESTOP_LATCHED", "PENDING"): 1, ("ESTOP_LATCHED", "BOTH_HIGH"): 196}
assert all(a["pair41"]["state"] == "RESTART" for a in http[-2874:])
assert sum(a["state"] == "DISARMED" and not a["stm_stale"] for a in http[-2874:]) == 726
print("No MATCH + DISARMED, no AIR48 record, all reported PWM zero. Final BOTH_LOW.")

if sys.argv[1:] == ["--write-page"]:
    marks = [
        (100, "USB 연결", "양쪽 저전압. STM32가 S0 잠금 신호를 보고했다."),
        (575, "전단 상승", "J7만 높다. 기동 1에서 엔코더는 좌 +1, 우 −2카운트 변했다."),
        (660, "첫 재기동", "STM32 기동 2. ESP32가 재기동을 감지했고 S0 잠금 신호도 계속 들어온다."),
        (910, "보드 일치", "ESP32가 새로 기동해 두 보드가 일치한다. STM32는 여전히 S0 잠금을 보고한다."),
        (1035, "S0 해제 신호", "입력은 풀렸지만 STM32의 비상정지 잠금이 남았다. J8이 오르기 전에 이미 확인할 수 있다."),
        (1090, "두 전압 상승", "전단과 후단이 모두 높고 보드가 일치해도 STM32의 잠금 때문에 준비할 수 없다."),
        (1385, "두 번째 재기동", "STM32 기동 3. STM32는 대기 상태지만 ESP32가 재기동을 감지해 선택을 막았다."),
        (1470, "세 번째 재기동", "STM32 기동 4. J8이 높고 재기동 차단이 남았다. 직전 기동의 마지막 온도 한 줄은 불완전하다."),
        (2517, "S0 재잠금", "S0 잠금이 다시 보고됐다. 후단 전압이 내려간다. 스위치의 정확한 조작 시각은 알 수 없다."),
        (2542, "전단 하강", "J7 하강 때 좌 +2, 우 −2카운트 변화가 기록됐다. 사용자는 양쪽 정지를 확인했다."),
        (3344, "저전압 복귀", "두 채널이 저전압으로 돌아왔다. 수신한 모든 좌우 PWM은 0이다."),
        (5767, "기록 종료", "마지막 완전한 전압 표본이다. 왼쪽 9% 전진과 제동은 시험하지 못했다."),
    ]
    buttons = "\n".join(f'<button type="button" data-at="{n}" onclick="jump({n})">{label}</button>'
                        for n, label, _ in marks)
    notes = ["두 보드의 첫 상태를 대조하는 중이다."] + [note for _, _, note in marks]
    html = page(rows).replace("C-46", "C-52").replace("궤도 로봇 센서 모니터", "C-52 · 왼쪽 전진 준비 중단")
    html = html.replace("<title>", "<title>C-52 · ").replace("<main>", f"""<main>
<section id="steps" class="row" aria-label="구간별 재생">{buttons}</section>
<p id="note52" style="margin:12px 0"></p>""")
    html = html.replace("</style>", """
#steps{gap:6px}#steps button[aria-pressed=true]{background:#125359;color:white;border-color:#125359}
</style>""")
    html = html.replace('function paint(){', '''function paint(){
 const steps=[...$("steps").children],at=steps.findLastIndex(b=>+b.dataset.at<=i);
 steps.forEach((b,n)=>b.setAttribute("aria-pressed",String(n===at)));
 put("note52",''' + json.dumps(notes, ensure_ascii=False) + '''[at+1]);''')
    html = html.replace("if(i<0)i=data.length-1;", "i=1090;")
    (HERE / "monitor.html").write_text(html)
