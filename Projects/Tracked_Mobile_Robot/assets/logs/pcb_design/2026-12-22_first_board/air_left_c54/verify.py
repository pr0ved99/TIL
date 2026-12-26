"""Check the C-54 capture offline, keeping board clocks distinct from PC receipt time."""
import gzip
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import page, replay

if not __debug__:
    sys.exit("Run without -O")

usb = ROOT / "usb"
raw = (usb / "raw.bin").read_bytes()
with gzip.open(usb / "reads.time.gz", "rt") as stream:
    assert sum(int(s.split()[1]) for s in stream) == len(raw)
rows, monitor = replay(usb)
reports = [json.loads(line) for line in (usb / "status.jsonl").read_text().splitlines()]
web = json.loads((ROOT / "TMR_C48_1798282868149.json").read_text())
assert len(rows) == 5436 and len(reports) == 3538
assert [r["seq"] for r in rows] == [*range(1, 896), *range(1, 4542)]
assert monitor.issues == 2 and monitor.problem == "gyro gap"
assert [i for i, r in enumerate(rows) if i and r["issues"] != rows[i - 1]["issues"]] == [895, 2013]
assert all(r["left_pwm"] == r["right_pwm"] == 0 for r in reports)
assert all(r["drop"] == 0 for r in reports)
keys = {(r["seq"], r["ms"], round(r["j7_v"] * 1e6), round(r["j8_v"] * 1e6), r["k1"])
        for r in rows}
relayed = [r["k1"] for r in reports if r["k1"]]
assert len(relayed) == 3537
assert all((k["seq"], k["ms"], k["j7_uv"], k["j8_uv"], k["state"]) in keys for k in relayed)
high = [r for r in rows if r["k1"] == "BOTH_HIGH"]
assert len(high) == 675 and high == rows[2260:2935]
assert all(r["imu"] == "OK" and r["gyro_age_ms"] <= 100 and r["usb_err"] == 0 for r in high)
assert all(r["left_cps"] == r["right_cps"] == int(r["left_count"]) == int(r["right_count"]) == 0
           for r in reports if r["k1"] and r["k1"]["state"] == "BOTH_HIGH")
assert any(r["boot_id"] == web["boot"] and r["pair41"]["state"] == "MATCH" and
           r["state"] == "DISARMED" and r["k1"]["state"] == "J7_ONLY" for r in reports if r["k1"])

# The USB AIR48 event persists in derived rows. Only one is on the wire.
assert raw.count(b"AIR48,") == 1
event = next(r for r in rows if "air_end" in r)
assert event == rows[2612] and event["seq"] == 1718
assert event["air_end"] == event["ms"] == 172034 and event["air_reason"] == "sensors"
assert event["air_phase"] == 2 and event["air_on"] == event["air_off"] == 0
assert event["air_tag"] == "MXULF090050143" and event["gyro_age_ms"] == 50
assert [r["ms"] for r in rows[2611:2615]] == [171934, 172034, 172134, 172234]
armed, = [r for r in reports if r["state"] == "ARMED"]
assert armed["stm_t_ms"] == armed["k1"]["ms"] == event["air_end"]
assert armed["encoder_arm_seq"] == armed["last_seq"] == event["air_base"] + 1
assert armed["err"] == 0 and armed["encoder_arm_valid"]
assert armed["pair41"]["ms"] - event["air_end"] == 56
assert armed["pair41"]["state"] == "CANCEL"

assert (web["schema"], web["side"], web["boot"]) == (48, "L", armed["boot_id"])
assert [r["op"] for r in web["events"] if r["event"] == "request"] == ["AS1_W", "AS1_HOLD"]
assert [r["accepted"] for r in web["events"] if r["event"] == "ack"] == [True, True]
final = [r for r in web["events"] if r["event"] == "state"][-1]
assert (final["phase"], final["reason"], final["echoes"]) == ("LINK_ABORTED", "new_offer", 2)
proof = final["proof47"]
assert proof["stage"] == 3 and proof["stm"] == armed["pair41"]["stm"]
assert proof["stop"] == event["air_base"] + 4095
assert (proof["ack"], proof["first"], proof["second"]) == (172113, 172134, 172234)
assert any(r["stm_t_ms"] == proof["second"] and r["last_seq"] == proof["stop"]
           and r["state"] == "DISARMED" for r in reports)
assert reports[-1]["reason"] == "ESTOP_ACTIVE" and rows[-1]["k1"] == "BOTH_LOW"
print("C-54: 5436 ADC pairs, 3538 zero-PWM replies, ARM sensors -> new_offer, stop proof 3")

if sys.argv[1:] == ["--write-page"]:
    # Every jump uses an ADC row. An HTTP state may reach the PC several rows later.
    marks = [
        (0, "기동", "USB 전압·전류 기록 시작. ESP32는 아직 연결 전이다."),
        (604, "전단 상승", "J7만 높다. 전단 상승 부근에 좌 −2, 우 −1카운트가 관측됐다."),
        (898, "재기동 감지", "STM32가 다시 시작했다. ESP32가 RESTART를 보고했다."),
        (2080, "보드 일치", "ESP32 재기동 뒤 MATCH와 DISARMED가 함께 확인됐다. J8은 낮다."),
        (2260, "양쪽 고전압", "양쪽 전압이 배터리 수준에 도달했다. 두 모터의 PWM은 0이다."),
        (2611, "직전 표본", "ADC 순번 1717. 약 100ms 뒤 다음 표본과 같은 시각에 시험이 중단된다."),
        (2612, "ARM 중단", "STM32 172034ms · ADC 1718 · sensors. PWM은 시작되지 않았다. 아래 Wi-Fi 상태는 이때까지 PC가 받은 마지막 보고다."),
        (2614, "상태 수신", "같은 172034ms에 만들어진 ARMED 보고가 뒤늦게 도착했다. ESP32는 172090ms의 새 제안을 받아 CANCEL을 표시했다."),
        (2615, "정지 회신", "브라우저 JSON에서 정지 응답과 두 표본을 확인했다. 최종 표시는 ‘중단 · 정지 확인 · new_offer’다."),
        (2936, "후단 하강", "J8이 내려가고 S0 잠금이 보고됐다. 전단은 아직 높다."),
        (3019, "전단 하강", "J7이 내려간다. 이 부근에서 좌우 누계가 각각 1카운트 증가했다."),
        (3820, "저전압 복귀", "이 시점부터 마지막 표본까지 양쪽 저전압이 유지됐다."),
    ]
    buttons = "".join(f'<button data-at="{n}" onclick="jump({n})">{label}</button>'
                      for n, label, _ in marks)
    notes = json.dumps([item[2] for item in marks], ensure_ascii=False)
    html = page(rows).replace("C-46", "C-54").replace("sensor-c46.csv", "air-left-c54.csv")
    html = html.replace("궤도 로봇 센서 모니터", "C-54 · 왼쪽 전진 준비 중단")
    html = html.replace("<main>", f"""<main>
<section class="row" id="steps" aria-label="측정 시점">{buttons}</section>
<p id="note54"></p>""")
    html = html.replace("</style>", """
#steps{gap:6px}#steps button[aria-pressed=true]{background:#125359;color:white}
#note54{margin:12px 0;font-weight:500}
</style>""")
    html = html.replace("function paint(){", """function paint(){
 const steps=[...$("steps").children],at=steps.findLastIndex(b=>+b.dataset.at<=i);
 steps.forEach((b,n)=>b.setAttribute("aria-pressed",String(n===at)));
 put("note54",""" + notes + """[at]);""")
    html = html.replace("if(i<0)i=data.length-1;", "i=2612;")
    (ROOT / "monitor.html").write_text(html, encoding="utf-8")
