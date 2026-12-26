"""Offline C-56 check. Use --render to regenerate the annotated replay."""
import gzip
import json
from pathlib import Path
import re
from statistics import mean
import sys

from_dir = Path(__file__).resolve().parent
usb = from_dir / "usb"
sys.path.insert(0, str(from_dir.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import page, replay

if not __debug__:
    sys.exit("Run without -O")

raw = (usb / "raw.bin").read_bytes()
with gzip.open(usb / "reads.time.gz", "rt") as reads:
    assert sum(int(line.split()[1]) for line in reads) == len(raw)
rows, audit = replay(usb)
http = [json.loads(line) for line in (usb / "status.jsonl").read_text().splitlines()]
assert len(rows) == 3811 and len(http) == 2451 and not audit.issues
assert len((usb / "wifi.log").read_text().splitlines()) == 19
for boot, offset, size in [(1, 358, 788), (2, 234, 3023)]:
    samples = [r for r in rows if r["boot"] == boot]
    assert [(r["seq"], r["ms"]) for r in samples] == [(i, offset+100*i) for i in range(1, size+1)]
assert all(r["left_pwm"] == r["right_pwm"] == r["drop"] == 0 for r in http)
assert rows[790]["pair"] == "RESTART" and rows[927]["pair"] == "MATCH"
run = [r for r in http if r["boot_id"] == 260571867]
assert run and all(r["err"] == 0 and r["pair41"]["mode"] == "AIR048" for r in run)
pre = [r for r in run if r["pair41"]["state"] == "MATCH" and r["k1"] and r["k1"]["state"] == "J7_ONLY"]
assert len(pre) == 146 and all(r["state"] == "DISARMED" for r in pre)
high = [r for r in rows if r["k1"] == "BOTH_HIGH"]
assert high == rows[1146:1877] and all(r["gyro_age_ms"] <= 89 and not r["usb_err"] for r in high)
assert all(abs(r["j7_v"] - r["j8_v"]) < .1 for r in high)
volts = {(r["seq"], r["ms"], round(1e6*r["j7_v"]), round(1e6*r["j8_v"])) for r in rows}
assert all(tuple(k[key] for key in ("seq","ms","j7_uv","j8_uv")) in volts for r in run if (k := r["k1"]))

# One event on the wire, subsequently repeated in the derived monitor rows.
assert raw.count(b"AIR48,") == 1 and raw.split(b"\n")[7140].startswith(b"AIR48,")
event = next(r for r in rows if "air_end" in r)
assert event == rows[1372] and event["ms"] == 58734
assert (event["air_tag"], event["air_base"]) == ("MXULF090050143", 1082158814)
assert (event["air_phase"], event["air_reason"]) == (5, "idle_moved")
assert event["air_on"] == 58695 and event["air_off"] == event["air_end"] == 58730
assert event["air_off"] - event["air_on"] == 35
assert (event["air_pub"],event["air_dma"],event["air_ndtr"],event["air_sync"]) == (584,584,1470,2)
assert not any(event["air_on"] <= r["stm_t_ms"] < event["air_off"] for r in run)
arm = [r for r in run if r["state"] == "ARMED"]
assert arm and all(r["last_seq"] >= event["air_base"] + 1 for r in arm)
cancel = next(r for r in run if r["pair41"]["state"] == "CANCEL")
assert (cancel["stm_t_ms"], cancel["encoder_t_ms"], cancel["left_count"], cancel["right_count"]) == (58734,58730,"0","-1")
assert cancel["state"] == "DISARMED" and cancel["pair41"]["ms"] == 58730
stops = [r for r in run if r["last_seq"] == event["air_base"] + 4095]
assert [(r["stm_t_ms"], r["right_cps"]) for r in stops[:3]] == [(58834,-10),(59034,0),(59134,0)]
assert all(r["left_cps"] == 0 and (r["left_count"],r["right_count"]) == ("0","-1") for r in stops[:3])
assert next(r["stm_t_ms"] for r in run if r["reason"] == "ESTOP_ACTIVE") == 109334
assert all(r["k1"] == "BOTH_LOW" for r in rows[2701:]) and rows[-1]["reason"] == "ESTOP_ACTIVE"

# Raw counter changes, including the two power transitions and MCU restart.
pairs = [(int(t),int(l),int(r)) for t,l,r in re.findall(
    rb"(?m)^ENC,seq=\d+,t_ms=(\d+),tim3=(\d+),tim5=(\d+)\r$", raw)]
edges = [e for i,e in enumerate(pairs) if not i or e[1:] != pairs[i-1][1:]]
assert edges == [(359,32768,2147483648),(55082,32770,2147483647),(234,32768,2147483648),
                 (58765,32768,2147483647),(113116,32766,2147483645)]
ref = [r for r in high if 56000 <= r["ms"] < 58000]
assert len(ref) == 20
for k in ("j3_v", "j4_v"):
    base = mean(r[k] for r in ref)
    print(f"{k}: pre {base:.7f} V, overlapping 100 ms block {event[k]:.6f} V, delta {1000*(event[k]-base):.3f} mV")
print(f"{len(rows)} ADC pairs, {len(http)} HTTP reports, {len(pairs)} encoder records; 35 ms idle_moved")

if "--render" in sys.argv:
    marks = [
        (548, "전단 상승", "첫 기동 · PWM 명령 전 J7 상승 부근에서 좌 −2, 우 −1카운트."),
        (790, "재기동", "STM32가 다시 기동하면서 두 누계가 0으로 초기화됐다."),
        (927, "보드 일치", "ESP32 재기동 뒤 MATCH와 DISARMED가 복귀했다. 후단은 저전압이다."),
        (1146, "모터 전원", "전단·후단 고전압 첫 표본. 왼쪽과 오른쪽 누계는 모두 0이다."),
        (1371, "시작 직전", "58,634ms ADC 표본. 왼쪽 PWM 시작 61ms 전이다."),
        (1372, "35ms 중단", "STM32 58,695~58,730ms · 왼쪽 9% 명령 중 오른쪽 −1카운트로 정지. 아래 Wi-Fi 값은 58,534ms 보고라 이 구간이 보이지 않는다."),
        (1373, "우측 −1", "58,730ms 엔코더 표본이 담긴 58,734ms 보고가 PC에 도착했다. 왼쪽 누계는 0이다."),
        (1377, "속도 0", "59,034ms와 59,134ms의 양쪽 속도 0, 누계 0 / −1. 브라우저 JSON은 없다."),
        (1880, "S0 잠금", "후단 전압이 내려가고 S0 잠금 신호가 보인다. 실제 스위치 조작 시각은 알 수 없다."),
        (1918, "전단 하강", "전단 하강 부근에서 추가로 좌 +2, 우 −2카운트가 관측됐다."),
        (2701, "저전압", "전단·후단이 모두 저전압으로 복귀했다."),
    ]
    buttons = "".join(f'<button data-at="{idx}" onclick="jump({idx})">{label}</button>' for idx,label,_ in marks)
    notes = json.dumps([text for _,_,text in marks], ensure_ascii=False)
    html = page(rows).replace("C-46", "C-56").replace("sensor-c46.csv","air-left-c56.csv")
    html = html.replace("궤도 로봇 센서 모니터","C-56 · 왼쪽 전진 중단")
    html = html.replace("<main>", f'<main><section class="row" id="steps" aria-label="기록 시점">{buttons}</section><p id="note56"></p>')
    html = html.replace("</style>", """
#steps{gap:6px;flex-wrap:wrap}#steps button[aria-pressed=true]{background:#125359;color:white}
#note56{margin:12px 0;font-weight:500;line-height:1.55}
</style>""")
    html = html.replace("function paint(){", """function paint(){
 const steps=[...$("steps").children],at=steps.findLastIndex(b=>+b.dataset.at<=i);
 steps.forEach((b,n)=>b.setAttribute("aria-pressed",String(n===at)));
 put("note56",""" + notes + """[at]??"첫 기동 · 전단과 후단이 모두 낮은 구간부터 기록했다.");""")
    html = html.replace("if(i<0)i=data.length-1;", "i=1372;")
    (from_dir / "monitor.html").write_text(html)
