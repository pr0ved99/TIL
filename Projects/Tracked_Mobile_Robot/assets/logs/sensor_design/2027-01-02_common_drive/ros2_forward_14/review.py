"""Replay DV1 manual forward 14. Reads the archived files only."""
import hashlib
import json
import math
from pathlib import Path
import re
from statistics import mean
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183
from monitor_wifi183 import History, consume
from wifi183 import settings

DIGEST = "88148e89127d44f9ca5134d1c787c57fedb918bfd8ab3939ce341c3eceaf4a88"
PWM = ("left_pwm_permille", "right_pwm_permille")
CPS = ("left_cps", "right_cps")
COUNTS = ("left_count", "right_count")
MM_PER_COUNT = 1687 / 19500


def read():
    path = HERE / "capture.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == DIGEST
    with ZipFile(path) as z, TemporaryDirectory() as temp:
        pc = list(map(json.loads, z.open("drive/turn.jsonl")))
        esp, stm = pc[0]["boots"]
        assert (esp, stm) == (2860087076, 1287319513)
        h, ids = History(), []
        for page in map(json.loads, z.open("drive/wire.jsonl")):
            consume(h, page)
            rows = page.get("body", "").splitlines()
            if rows and rows[0].startswith(f"W183,1,{esp},"):
                ids.extend(int(row.split(",")[0]) for row in rows[1:])
        assert ids == list(range(1, 4729)) and h.errors == 0 and h.missing == h.before_start
        (trial,) = h.trials.values()
        assert (trial["esp_boot"], trial["stm_boot"]) == (esp, stm)
        assert trial == json.loads(z.read(f'drive/trial-{esp}-{stm}-{trial["base"]}.json'))
        tel = {x["tel_ms"]: x for x in h.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)}
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract("drive/" + name, temp)
        usb, audit = replay(Path(temp) / "drive")
        assert len(usb) == 1938 and not audit.issues
        raw = z.read("drive/raw.bin").splitlines()
        (result,) = [track183(line) for line in z.open("drive/raw.bin") if line.startswith(b"TRK183,")]
        assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
        tail = list(map(json.loads, z.open("drive/status.jsonl")))[-100:]
        assert len(tail) == 100 and all(x["boot_id"] == esp and x["pair41"]["stm"] == stm
            and x["pair41"]["state"] == "MATCH" and x["reason"] == "ESTOP_ACTIVE"
            and x["k1"]["state"] == "BOTH_LOW" and not any(x[k] for k in ("left_pwm", "right_pwm", *CPS))
            for x in tail)
    assert all(x["k1"] == "BOTH_LOW" and x["reason"] == "ESTOP_ACTIVE"
               and not any(x[k] for k in PWM + CPS) for x in usb[-100:])
    joined = [x for x in usb if x.get("esp_boot") == esp and x.get("tel_ms", 0) >= result["gd_on"]
              and PWM[0] in x]
    assert len(joined) == 954 and all(x[k] == tel[x["tel_ms"]][k] for x in joined for k in PWM + CPS + COUNTS)
    return pc, trial, tel, raw, audit.gyro_records


def session(pc, trial):
    profile = settings(pc[0]["plan"])
    assert pc[0]["direction"] == "FORWARD" and not pc[0]["drop_control"]
    assert (profile["directions"], profile["targets"], profile["seconds"]) == ("FF", [500, 500], 2)
    assert (profile["launch_pm"], profile["boost_ms"], profile["cap_pm"]) == ([150]*2, 250, [180]*2)
    assert (profile["axis_kp"], profile["axis_ki"], profile["ff_pm"]) == ([100]*2, [200]*2, [150]*2)
    assert profile["i_bounds_pm"] is None and profile["mode"] == "I" and profile["surface"] == "G"
    sent = [x["sent"] for x in pc if "sent" in x]
    assert len(sent) == 45 and sent[0] == "HELLO" and sent[1].endswith(",v=" + pc[0]["plan"])
    assert sent[1].startswith("BV,DV1_RUN,") and all(
        s.startswith(f'BV,DV1_SET,b={trial["esp_boot"]},s=1,q={q},') and ",sel=1,l=500,r=500,age=" in s
        for q, s in enumerate(sent[2:], 2))
    rx = [(x["ms"], x["received"]) for x in pc if "received" in x]
    acks = [x for _, x in rx if x.get("kind") == "pv_ack"]
    assert [x["q"] for x in acks] == list(range(1, 45)) and all(x["accepted"] for x in acks)
    targets = [x for x in trial["events"] if x.get("dv1") == "SET"]
    assert [x["target_seq"] for x in targets] == list(range(1, 44))
    assert all(x["targets"] == [500, 500] for x in targets)
    closing = [(ms, x) for ms, x in rx if x.get("phase") in ("LINK_STOP", "LINK_OK")]
    assert [(ms, x["phase"], x["state"]) for ms, x in (closing[0], closing[-1])] == [
        (2875, "LINK_STOP", "OUTPUT_OFF"), (3427, "LINK_OK", "STOPPED")]
    assert all(x["source"] == "ros2" and x["fresh"] and x["reason"] == "TIME_LIMIT"
               and [x["boot"], x["stm"]] == pc[0]["boots"] and x["owner"] == x["session"] == 1
               and x["control"] == trial["dv1_begin"]["control"] and (x["accepted"], x["applied"]) == (43, 41)
               for _, x in closing)
    end = closing[-1][1]
    assert not any(end[k] for k in ("left", "right", "lc", "rc"))
    assert pc[-1]["done"] and pc[-1]["reason"] == end["reason"]
    print("SET 43/43, last applied", end["applied"], "PC stop-to-return ms", closing[-1][0]-closing[0][0])
    return end


def motion(trial, tel, raw, gyro, end, pc_plan):
    result = trial["stm_result"]
    on, off = result["gd_on"], result["gd_off"]
    assert (on, off, result["gd_reason"], result["gd_updates"]) == (23635, 25635, "time", 17)
    active = [tel[ms] for ms in sorted(tel) if on <= ms < off]
    assert len(active) == 20 and all(0 < x[k] <= 180 for x in active for k in PWM)
    after = [x for ms, x in tel.items() if ms >= off]
    assert len(after) == 935 and all(not x[k] for x in after for k in PWM)
    assert end["still"] == [off + 401, off + 501]
    for ms in end["still"]:
        assert not any(tel[ms][k] for k in CPS) and tel[ms]["state"] == "DISARMED"
        assert [tel[ms][k] for k in COUNTS] == end["counts"]
    start = tel[on - 100]
    assert not any(start[k] for k in CPS + PWM)
    delta = tuple(int(b) - int(start[k]) for k, b in zip(COUNTS, end["counts"]))
    # Raw TIM3 decreases for left forward, TIM5 increases for right forward.
    enc = {}
    for row in raw:
        m = re.fullmatch(rb"ENC,seq=\d+,t_ms=(\d+),tim3=(\d+),tim5=(\d+)", row)
        if m:
            ms, left, right = map(int, m.groups())
            assert ms not in enc
            enc[ms] = left, right
    l0, r0 = enc[on]
    assert all((l0-enc[ms][0], enc[ms][1]-r0) == delta == (1299, 1230) for ms in (26053, 26153))
    late = [x for x in active if x["tel_ms"] >= off-1000]
    assert len(late) == 10 and all(x[k] > 500 for x in late for k in CPS)
    # Hypothesis only. The accumulator itself is not sent. Use permille
    # and half-up rounding, as in track_compute_duty_permille().
    profile = settings(pc_plan)
    for i, axis in enumerate(CPS):
        def at_lower_limit(cps):
            p_milli = profile["axis_kp"][i] * (profile["targets"][i] - cps)
            return ((profile["ff_pm"][i] - 10) * 1000 + p_milli + 500) // 1000

        assert at_lower_limit(500) == 140
        assert all(at_lower_limit(x[axis]) == x[PWM[i]] for x in late)
    print("Final 1 s: 20/20 PWM samples consistent with I = -10 permille")
    print("PWM ms", off-on, "post-off zero PWM samples", len(after), "still", end["still"])
    print("final 1 s mean CPS / PWM %", [mean(x[k] for x in late) for k in CPS],
          [round(mean(x[k] for x in late)/10, 2) for k in PWM])
    print("net counts", delta, "mean mm", round(mean(delta)*MM_PER_COUNT, 2))
    # Fixed recording window. Use only boot 2, compare Z with the radio reports.
    samples = [(ms, seq, z) for _, boot, ms, seq, _, _, z in gyro if boot == 2 and 22617 <= ms <= 26118]
    radio = {x["gyro_ms"]: (x["gyro_seq"], x["z_dps"]) for x in tel.values()}
    assert len(samples) == 36 and all(radio[t] == (seq, round(math.degrees(z/1000), 5))
                                      for t, seq, z in samples)
    bias = mean(z for ms, _, z in samples if ms <= on-150)
    moving = [(ms, z-bias) for ms, _, z in samples if ms >= 23617]
    intervals = list(zip(moving, moving[1:]))
    assert len(intervals) == 25 and all(0 < b-a <= 150 for (a, _), (b, _) in intervals)
    yaw = sum((b-a)*(x+y)/2e6 for (a, x), (b, y) in intervals)
    print("yaw deg, encoder / gyro", round(math.degrees((delta[1]-delta[0])*MM_PER_COUNT/233), 2),
          round(math.degrees(yaw), 2), "gyro bias mrad/s", bias)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the evidence.")
    records, drive, states, lines, readings = read()
    motion(drive, states, lines, readings, session(records, drive), records[0]["plan"])
