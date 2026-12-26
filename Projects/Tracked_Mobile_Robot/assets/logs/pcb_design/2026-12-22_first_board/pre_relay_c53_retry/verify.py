"""Replay the two C-53 retry captures separately. No connection to either board."""
from datetime import datetime
import gzip
from itertools import groupby
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import Monitor, replay

if not __debug__:
    sys.exit("Run without -O")


def read_segment(name):
    folder = ROOT / name
    raw = (folder / "raw.bin").read_bytes()
    with gzip.open(folder / "reads.time.gz", "rt") as stream:
        assert sum(int(line.split()[1]) for line in stream) == len(raw)
    assert b"AIR48," not in raw
    rows, monitor = replay(folder)
    reports = [json.loads(line) for line in (folder / "status.jsonl").read_text().splitlines()]
    assert all(r["left_pwm"] == r["right_pwm"] == 0 for r in reports)
    assert all(r["err"] == r["drop"] == 0 for r in reports)
    assert all(r["j8_v"] < 0.05 for r in rows)
    assert not any(r["k1"] == "BOTH_HIGH" for r in rows)
    print(name, len(rows), "ADC pairs,", len(reports), "status replies,",
          monitor.issues, "parser issues, max J8 (V)", max(r["j8_v"] for r in rows))
    return rows, reports


def matches(r):
    return (r["pair41"]["state"] == "MATCH" and r["state"] == "DISARMED"
            and r.get("k1") and r["k1"]["state"] == "J7_ONLY")


def check_window(rows, reports):
    # The first tail samples may refer to the gap. Count only exact matches.
    keys = {(r["seq"], r["ms"], round(r["j7_v"] * 1e6), round(r["j8_v"] * 1e6))
            for r in rows if r["k1"] == "J7_ONLY"}
    valid = []
    for r in reports:
        if not matches(r):
            continue
        k = r["k1"]
        assert k["valid"] and r["stm_connected"] and not r["stm_stale"] and r["encoder_valid"]
        assert r["startup_state"] == "READY" and r["pair41"]["mode"] == "AIR048"
        assert r["left_cps"] == r["right_cps"] == 0
        assert int(r["left_count"]) == int(r["right_count"]) == 0
        if (k["seq"], k["ms"], k["j7_uv"], k["j8_uv"]) in keys:
            valid.append(r)
    assert len({(r["boot_id"], r["pair41"]["stm"]) for r in valid}) == 1
    stamps = [datetime.fromisoformat(r["local_time"]) for r in valid]
    assert all(0 < (b - a).total_seconds() < 0.5 for a, b in zip(stamps, stamps[1:]))
    assert (stamps[-1] - stamps[0]).total_seconds() >= 3
    print("Matched ADC and status:", len(valid), stamps[0], stamps[-1])
    return len(valid)


# A K1 row without its preceding CURRENT_ADC row increments the PC counter.
prefix = (ROOT / "usb/raw.bin").read_bytes().split(b"\n", 2)
probe = Monitor()
assert not prefix[0].isascii() and prefix[1].startswith(b"K1,seq=8964,")
for line in prefix[:2]:
    probe.usb("2026-12-26T19:42:50.430+09:00", line + b"\n")
assert probe.issues == 1 and probe.problem == "K1 frame"

first, before = read_segment("usb")
assert [k for k, _ in groupby(before, lambda x: x["reason"])] == [
    "ESTOP_ACTIVE", "ESTOP_LATCHED", "BOOT", "DISARM"]
assert [k for k, _ in groupby(before, lambda x: x["pair41"]["state"])] == [
    "MATCH", "STALE", "RX", "RESTART", "MATCH"]
assert before[0]["boot_id"] != before[-1]["boot_id"]
assert before[0]["pair41"]["stm"] != before[-1]["pair41"]["stm"]
assert check_window([r for r in first if r["boot"] == 2], before) == 691
last, after = read_segment("tail")
assert len(first) == 3000 and len(last) == 1056
assert len(before) == 1964 and len(after) == 701
assert all(after[0][k] == before[-1][k] for k in ("boot_id", "last_seq"))
assert after[0]["pair41"]["stm"] == before[-1]["pair41"]["stm"]
assert (first[-1]["seq"], last[0]["seq"]) == (1122, 1132)
assert last[0]["ms"] - first[-1]["ms"] == 1000
assert check_window(last, after) == 81
assert [r["reason"] for r in after] == ["DISARM"] * 82 + ["ESTOP_ACTIVE"] * 619
assert [(r["left_cps"], r["right_cps"]) for r in before + after
        if r["left_cps"] or r["right_cps"]] == [(0, 10), (20, 10)]
assert (last[-1]["j7_v"], last[-1]["j8_v"], last[-1]["k1"]) == (0.085263, 0.012475, "UNRESOLVED")
assert sum(matches(r) is True for r in before + after) == 773
assert sum(r["pair41"]["state"] == "RESTART" and r["state"] == "DISARMED"
           for r in before) == 20
assert [n for n, r in enumerate(first) if r.get("pair") == "RESTART"] == list(range(1880, 1911))
assert all(r["state"] == "DISARMED" and r["issues"] == 1 and r["tel_age_ms"] < 500
           for r in first[1880:1911])
assert all("pair" not in r for r in first[1911:1959])
assert first[1959]["pair"] == "MATCH" and first[1959]["state"] == "DISARMED"
assert all(r["issues"] == 1 for r in first) and all(r["issues"] == 0 for r in last)
print("20 RESTART reports, 31 display rows. 773 target-state reports; 2665 zero-PWM reports.")

if sys.argv[1:] == ["--write-page"]:
    from monitor_c46 import page

    # The recorder reopened, but the STM boot and its clock continued. Keep the gap.
    data = first + [dict(r, boot=2) for r in last]
    marks = [
        (0, "수신 시작", "첫 K1 표본의 전류 기록이 없어 누계가 1건이 됐다. 이후 첫 파일 끝까지 늘지 않았다."),
        (1600, "전단 상승", "J7만 배터리 전압으로 올랐다. 전단 상승 부근에서 왼쪽 −2, 오른쪽 +2카운트가 변했다."),
        (1798, "S0 해제", "S0 입력이 풀린 뒤 STM32가 ESTOP_LATCHED를 보고했다."),
        (1880, "재기동 감지", "ESP32는 RESTART, STM32는 DISARMED를 동시에 보고했다. PC 기록 불일치 누계는 여전히 1건이다."),
        (1911, "상태 수신 공백", "ESP32가 재기동하는 동안 PC는 이전 상태를 숨겼다. STM32 USB에서 전단과 후단 전압은 계속 수신됐다."),
        (1959, "보드 일치", "ESP32가 새로 기동했다. 보드 대조는 MATCH로 바뀌었고 STM32는 DISARMED를 유지했다."),
        (3000, "기록기 재연결", "PC가 5분 기록을 마치고 다시 열었다. STM32 순번 1123~1131은 비어 있다. 파일별 불일치 누계도 여기서 다시 시작한다."),
        (3123, "S0 재잠금", "STM32가 ESTOP_ACTIVE를 보고했다. J7은 아직 높고 J8은 낮다."),
        (3280, "오른쪽 +1", "S0 잠금 신호가 들어온 뒤 전단이 높은 동안 오른쪽 카운트가 1 증가했다. 원인은 확인되지 않았다."),
        (3448, "전단 하강", "전단 전압이 내려갔다. 이 부근에서 왼쪽 +2, 오른쪽 +1카운트가 변했다."),
        (4055, "기록 끝", "마지막 완전한 전압 표본에서 J7은 85.263mV였다. 양쪽 저전압 판정 전 USB 수신이 끝났다."),
    ]
    buttons = "".join(f'<button data-at="{at}" onclick="jump({at})">{label}</button>'
                      for at, label, _ in marks)
    notes = [note for _, _, note in marks]
    html = page(data).replace("C-46", "C-53").replace("궤도 로봇 센서 모니터", "C-53 · S2 전 상태 대조")
    html = html.replace("<main>", f"""<main>
<section id="steps" class="row" aria-label="저장된 시점으로 이동">{buttons}</section>
<p id="note53"></p>""")
    html = html.replace("</style>", """
#steps{gap:6px}#steps button[aria-pressed=true]{background:#125359;color:white;border-color:#125359}
#note53{margin:12px 0;font-weight:500}
</style>""")
    html = html.replace('function paint(){', '''function paint(){
 const steps=[...$("steps").children],at=steps.findLastIndex(b=>+b.dataset.at<=i);
 steps.forEach((b,n)=>b.setAttribute("aria-pressed",String(n===at)));
 put("note53",''' + json.dumps(notes, ensure_ascii=False) + '''[at]);''')
    html = html.replace("if(i<0)i=data.length-1;", "i=1895;")
    (ROOT / "monitor.html").write_text(html, encoding="utf-8")
