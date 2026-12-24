"""Offline, capture-specific C-49a audit. No devices, network or firmware builds."""
from collections import Counter
from itertools import groupby
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CAP = HERE / "usb"
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import diagnostics, replay

if not __debug__:
    sys.exit("Run without -O")

raw = (CAP / "raw.bin").read_bytes()
with gzip.open(CAP / "reads.time.gz", "rt") as reads:
    assert sum(int(row.split()[1]) for row in reads) == len(raw)
lines = raw.splitlines(keepends=True)
assert len(lines) == 3194 and all(line.endswith(b"\r\n") for line in lines)
assert not any(b"AIR48," in line for line in lines)
# B2 interrupted this line. Do not turn the partial count or packet into a sample.
boundary, = [i for i, line in enumerate(lines) if not line.isascii()]
assert boundary == 669
assert lines[boundary].startswith(b"ENC,seq=130,t_ms=13259,tim3=32768,ti\xffIMU_PKT,")
rows, audit = replay(CAP)
assert len(rows) == 613 and audit.issues == 0
assert {r["boot"] for r in rows} == {1, 2}
volts, gyros = {}, {}
for boot, segment, nenc, nadc, offset, ntemp, ngyro, err in (
    (1, lines[:boundary], 129, 128, 358, 12, 126, 1),
    (2, lines[boundary+1:], 486, 485, 242, 48, 482, 0),
):
    assert segment.count(b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS\r\n") == 1
    enc = [r for r in segment if r.startswith(b"ENC,")]
    assert len(enc) == nenc
    for i, line in enumerate(enc, 1):
        assert line.startswith(f"ENC,seq={i},t_ms=".encode())
        assert line.endswith(b",tim3=32768,tim5=2147483648\r\n")
    diag = diagnostics(segment)
    adc_end = offset + nadc * 100
    assert [r["ms"] for r in diag] == list(range(1000, adc_end + 1, 1000))
    for r in diag:
        assert r["err"] == r["irq"] == r["ore"] == err
        assert not any(r[key] for key in ("lost", "ring", "fe", "ne", "pe", "tx", "reject"))
    adc = [r for r in rows if r["boot"] == boot]
    assert len(adc) == nadc and sum("j5_c" in r and "j6_c" in r for r in adc) == ntemp
    for i, r in enumerate(adc, 1):
        assert (r["seq"], r["ms"]) == (i, offset + i * 100)
        assert r["k1"] == ("PENDING" if i == 1 else "BOTH_LOW")
        assert r["usb_err"] == 0
    volts[boot] = {(r["seq"], r["ms"], round(r["j7_v"] * 1e6), round(r["j8_v"] * 1e6),
                    r["k1"]) for r in adc}
    g = [r[2:] for r in audit.gyro_records if r[1] == boot]
    assert len(g) == ngyro and all(b[0] > a[0] and (b[1] - a[1]) % 256 == 1
                                   for a, b in zip(g, g[1:]))
    gyros[boot] = set(g)
    print(f"STM {boot}: stationary ENC {nenc}, ADC {nadc}, temp {ntemp}, gyro {ngyro}, ORE {err}")

http = [json.loads(row) for row in (CAP / "status.jsonl").read_text().splitlines()]
groups = [(key, list(group)) for key, group in groupby(http, lambda r: r["pair41"]["state"])]
assert [(k, len(g)) for k, g in groups] == [("MATCH", 78), ("RX", 4), ("RESTART", 90), ("MATCH", 190)]
assert groups[1][1][-1]["stm_t_ms"] == 13158 and groups[2][1][0]["stm_t_ms"] == 442
# While in RESTART the identity cached on the old ESP still refers to STM 1.
# The K1/gyro payload has already switched to STM 2, as shown by the clock.
hits = Counter()
for (phase, group), (boot, esp, paired_stm, seq) in zip(groups, (
    (1, 4170475824, 2356738679, 2328266194),
    (1, 4170475824, 2356738679, 2328266194),
    (2, 4170475824, 2356738679, 0),
    (2, 2456286432, 3695866477, 2107347367),
), strict=True):
    for r in group:
        p = r["pair41"]
        assert (r["boot_id"], p["stm"], r["last_seq"]) == (esp, paired_stm, seq)
        assert p["mode"] == "AIR048" and p["drive"] is True
        assert (r["startup_state"], r["state"], r["reason"]) == ("READY", "FAULT", "ESTOP_ACTIVE")
        assert r["err"] == (1 if boot == 1 else 0) and r["drop"] == 0
        assert r["encoder_valid"] and not r["encoder_arm_valid"]
        assert all(int(r[k]) == 0 for k in ("left_pwm", "right_pwm", "left_cps", "right_cps",
                                           "left_count", "right_count", "vx_mmps", "w_mradps"))
        if phase != "RX":
            assert r["stm_connected"] and not r["stm_stale"]
        if r["k1"] is not None:
            v = r["k1"]
            assert v["valid"] and v["state"] == "BOTH_LOW"
            assert tuple(v[k] for k in ("seq", "ms", "j7_uv", "j8_uv", "state")) in volts[boot]
            hits["voltage"] += 1
        else:
            assert phase == "RX"
        if r["gyro"] is not None:
            assert tuple(r["gyro"][k] for k in ("rx_ms", "seq", "x_mrad_s", "y_mrad_s", "z_mrad_s")) in gyros[boot]
            hits["gyro"] += 1
        else:
            assert phase in ("RX", "RESTART")
assert hits == {"voltage": 358, "gyro": 357}
timeouts = (CAP / "wifi.log").read_text().splitlines()
assert all(t.endswith(" timed out") for t in timeouts)
assert sum(t < http[0]["local_time"] for t in timeouts) == 2
assert sum(http[171]["local_time"] < t < http[172]["local_time"] for t in timeouts) == 9
assert len(timeouts) == 11
print(f"HTTP {len(http)} stationary, MATCH -> RX -> RESTART -> MATCH, paired USB voltage 358, gyro 357")
print("Excluded: USB line 670 across B2. HTTP timeouts at startup 2, between RESTART and MATCH 9.")

if sys.argv[1:] == ["--write-page"]:
    from monitor_c46 import page

    # Jump to measured ADC samples, not estimated button-press times.
    jumps = [
        ("첫 연결", "MATCH", 1),
        ("B2 후 차단", "RESTART", 2),
        ("ESP32 응답 공백", None, 2),
        ("새 연결", "MATCH", 2),
    ]
    buttons = []
    start = 0
    for label, pair, boot in jumps:
        start = next(i for i in range(start, len(rows)) if rows[i]["boot"] == boot
                     and rows[i].get("pair") == pair)
        at = rows[start]["pc_time"][11:19]
        buttons.append(f'<button type="button" data-at="{start}" onclick="jump({start})">'
                       f'{at}　{label}</button>')
    html = page(rows).replace("C-46", "C-49a").replace("<title>", "<title>C-49a · ")
    html = html.replace("궤도 로봇 센서 모니터", "두 보드 재기동 기록")
    html = html.replace("<main>", """<main>
<section id="steps" class="row" aria-label="기동 구간 이동">
""" + "\n".join(buttons) + """
<small>한국 시각 · 해당 구간의 첫 ADC 표본으로 이동</small>
</section>
<p id="note49" style="margin-top:10px"></p>""")
    html = html.replace("</style>", """
#steps button[aria-pressed=true]{background:#125359;color:white;border-color:#125359}
</style>""")
    html = html.replace('function paint(){', '''function paint(){
 const steps=[...document.querySelectorAll("#steps button")];
 const mark=steps.reduce((n,button,j)=>i>=Number(button.dataset.at)?j:n,-1);
 steps.forEach((button,j)=>button.setAttribute("aria-pressed", String(j===mark)));
 put("note49",[
  "STM32가 전압을 기록하기 시작했고 ESP32의 첫 응답을 기다리는 구간이야.",
  "첫 연결에서 S0 잠금이 유지됐어. B2 경계에서 끊긴 엔코더 한 줄은 제외했어.",
  "STM32가 다시 시작됐어. ESP32는 기동 변경을 감지하고 이전 연결에서 시험 선택을 막았어.",
  "ESP32가 다시 연결되는 동안 웹 응답이 없었어. STM32의 USB 기록은 계속됐어.",
  "새 기동 번호로 두 보드가 다시 연결됐어. S0 잠금과 양쪽 저전압이 유지됐어."
 ][mark+1]);''')
    (HERE / "monitor.html").write_text(html, encoding="utf-8")
