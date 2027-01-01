"""Compare the two archived DV1 straight runs without connecting to a device."""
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

DIGEST = {
    "ros2_forward_14": "88148e89127d44f9ca5134d1c787c57fedb918bfd8ab3939ce341c3eceaf4a88",
    "ros2_reverse_15": "e7522418a4e4cece34bb49988616a91621f24541261bcab4304e5b0b9df732a9",
}
PWM = ("left_pwm_permille", "right_pwm_permille")
CPS = ("left_cps", "right_cps")
COUNTS = ("left_count", "right_count")
MM_PER_COUNT = 1687 / 19500


def usb(z, part):
    with TemporaryDirectory() as temp:
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract(f"{part}/{name}", temp)
        return replay(Path(temp) / part)


def check_reverse(z, pc, h, trial, tel, end):
    esp, stm = pc[0]["boots"]
    assert (esp, stm) == (3429870524, 1931979494)
    assert trial == json.loads(z.read(f'drive/trial-{esp}-{stm}-{trial["base"]}.json'))
    assert h.missing == h.before_start and h.errors == 2
    assert (end["accepted"], end["applied"], end["still"]) == (37, 36, [26138, 26238])
    closing = [(r["ms"], r["received"]) for r in pc
               if r.get("received", {}).get("phase") in ("LINK_STOP", "LINK_OK")]
    assert closing[0][0] == 2860 and closing[0][1]["state"] == "OUTPUT_OFF"
    assert closing[-1] == (3276, end)
    assert all(x["fresh"] and x["source"] == "ros2" and x["reason"] == "TIME_LIMIT"
               and x["session"] == x["owner"] == 1 and x["control"] == trial["dv1_begin"]["control"]
               and (x["boot"], x["stm"]) == (esp, stm) for _, x in closing)

    rows, audit = usb(z, "drive")
    assert len(rows) == 2996 and audit.issues == 1 and audit.problem == "trailing partial USB record"
    assert z.read("drive/raw.bin").endswith(b"IMU_G")
    joined = [x for x in rows if x.get("esp_boot") == esp and x.get("tel_ms", 0) >= 23834 and PWM[0] in x]
    assert len(joined) == 476 and all(x[k] == tel[x["tel_ms"]][k] for x in joined for k in PWM+CPS+COUNTS)
    assert len([x for ms, x in tel.items() if ms >= 25834]) == 461

    # Only use complete counter reports before output and during the stationary interval.
    enc = {}
    for line in z.open("drive/raw.bin"):
        m = re.fullmatch(rb"ENC,seq=\d+,t_ms=(\d+),tim3=(\d+),tim5=(\d+)", line.strip())
        if m:
            ms, l, r = map(int, m.groups())
            if 23763 <= ms <= 26266:
                assert ms not in enc
                enc[ms] = l, r
    left, right = enc[23763]
    assert all((left-enc[t][0], enc[t][1]-right) == (-1264, -1222) for t in (26166, 26266))

    # Trapezoidal integration of USB gyro Z. Match times and sequence numbers to Wi-Fi.
    gyro = [(ms, seq, z) for _, boot, ms, seq, _, _, z in audit.gyro_records
            if boot == 2 and 22741 <= ms <= 26146]
    radio = {x["gyro_ms"]: (x["gyro_seq"], x["z_dps"]) for x in tel.values()}
    assert len(gyro) == 35 and all(radio[t] == (seq, round(math.degrees(z/1000), 5)) for t, seq, z in gyro)
    bias = mean(z for ms, _, z in gyro if ms <= 23834-150)
    segments = [(ms, z-bias) for ms, _, z in gyro if ms >= 23742]
    pairs = list(zip(segments, segments[1:]))
    assert len(pairs) == 24 and all(0 < b-a <= 150 for (a, _), (b, _) in pairs)
    yaw = math.degrees(sum((b-a)*(x+y)/2e6 for (a, x), (b, y) in pairs))
    print("Reverse gyro deg", round(yaw, 2), "bias mrad/s", bias)

    # The 300 s recorder expired during discharge. Preserve the gap between files.
    post, audit = usb(z, "shutdown")
    assert len(post) == 592 and not audit.issues
    assert (rows[-1]["seq"], post[0]["seq"]) == (716, 722)
    assert all(x["k1"] == "BOTH_LOW" and x["reason"] == "ESTOP_ACTIVE"
               and not any(x[k] for k in PWM+CPS) for x in post[-100:])
    status = list(map(json.loads, z.open("shutdown/status.jsonl")))
    assert len(status) == 395 and all(x["boot_id"] == esp and x["pair41"]["stm"] == stm
             and x["pair41"]["state"] == "MATCH" and x["reason"] == "ESTOP_ACTIVE"
             and not any(x[k] for k in ("left_pwm", "right_pwm", *CPS)) for x in status)
    assert all(x["k1"]["state"] == "BOTH_LOW" for x in status[-100:])
    print("Reverse PC stop-to-return ms", closing[-1][0]-closing[0][0], "shutdown last 100 low + locked")


def check_run(folder, sign, n_set):
    path = HERE.parent / folder / "capture.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == DIGEST[folder]
    with ZipFile(path) as z:
        pc = list(map(json.loads, z.open("drive/turn.jsonl")))
        profile = settings(pc[0]["plan"])
        assert not pc[0]["drop_control"] and pc[0]["direction"] == ("FORWARD" if sign > 0 else "REVERSE")
        assert profile["directions"] == ("FF" if sign > 0 else "RR")
        assert profile["mode"] == "I" and profile["targets"] == [500]*2 and profile["seconds"] == 2
        assert profile["i_bounds_pm"] is None and profile["ff_pm"] == [150]*2
        assert profile["axis_kp"] == [100]*2 and profile["axis_ki"] == [200]*2
        esp, stm = pc[0]["boots"]
        commands = [row["sent"] for row in pc if "sent" in row]
        goal = sign * 500
        assert len(commands) == n_set+2 and commands[0] == "HELLO"
        assert commands[1].startswith("BV,DV1_RUN,") and commands[1].endswith(",v="+pc[0]["plan"])
        assert all(s.startswith(f"BV,DV1_SET,b={esp},s=1,q={i},") and f",sel=1,l={goal},r={goal},age=" in s
                   for i, s in enumerate(commands[2:], 2))
        rx = [r["received"] for r in pc if "received" in r]
        acks = [x for x in rx if x.get("kind") == "pv_ack"]
        assert [x["q"] for x in acks] == list(range(1, n_set+2)) and all(x["accepted"] for x in acks)
        (end,) = [x for x in rx if x.get("phase") == "LINK_OK"]
        assert pc[-1]["done"] and end["state"] == "STOPPED" and end["reason"] == "TIME_LIMIT"
        assert not any(end[k] for k in ("left", "right", "lc", "rc"))
        h, ids = History(), []
        for page in map(json.loads, z.open("drive/wire.jsonl")):
            consume(h, page)
            lines = page.get("body", "").splitlines()
            if lines and lines[0].startswith(f"W183,1,{esp},"):
                assert not any(",X," in s for s in lines[1:])
                ids.extend(int(s.split(",")[0]) for s in lines[1:])
        assert ids == list(range(1, 4729 if sign > 0 else 2886))
        (trial,) = h.trials.values()
        assert (trial["esp_boot"], trial["stm_boot"]) == (esp, stm)
        targets = [x for x in trial["events"] if x.get("dv1") == "SET"]
        assert [x["target_seq"] for x in targets] == list(range(1, n_set+1))
        assert all(x["targets"] == [goal]*2 for x in targets)
        (result,) = [track183(line) for line in z.open("drive/raw.bin") if line.startswith(b"TRK183,")]
        assert result == trial["stm_result"] and result["gd_base"] == trial["base"]
        tel = {x["tel_ms"]: x for x in h.rows if (x["esp_boot"], x["stm_boot"]) == (esp, stm)}
        if sign < 0:
            check_reverse(z, pc, h, trial, tel, end)

    on, off = result["gd_on"], result["gd_off"]
    assert (off-on, result["gd_reason"], result["gd_updates"]) == (2000, "time", 17)
    active = [x for ms, x in tel.items() if on <= ms < off]
    assert len(active) == 20 and all(0 < sign*x[k] <= 180 for x in active for k in PWM)
    assert all(not x[k] for ms, x in tel.items() if ms >= off for k in PWM)
    before = tel[max(ms for ms in tel if ms < on)]
    assert not any(before[k] for k in PWM+CPS) and 0 < on-before["tel_ms"] <= 100
    assert off < end["still"][0] < end["still"][1]
    for ms in end["still"]:
        assert tel[ms]["state"] == "DISARMED" and not any(tel[ms][k] for k in CPS)
        assert [tel[ms][k] for k in COUNTS] == end["counts"]
    delta = tuple(int(b) - int(before[k]) for k, b in zip(COUNTS, end["counts"]))
    assert delta == ((1299, 1230) if sign > 0 else (-1264, -1222))
    late = [x for x in active if x["tel_ms"] >= off-1000]
    assert len(late) == 10 and all(sign*x[k] > 500 for k in CPS for x in late)
    # Conditional prediction. The STM32 only reports rounded PWM, not its integrator.
    for i in range(2):
        for x in late:
            err = profile["targets"][i] - sign*x[CPS[i]]
            predicted = ((profile["ff_pm"][i]-10)*1000 + profile["axis_kp"][i]*err + 500)//1000
            assert predicted == sign*x[PWM[i]]
    print(folder, "delta", delta, "mean mm", round(mean(delta)*MM_PER_COUNT, 2),
          "encoder yaw deg", round(math.degrees((delta[1]-delta[0])*MM_PER_COUNT/233), 2))
    print("Final 1 s CPS", [mean(x[k] for x in late) for k in CPS],
          "PWM %", [round(mean(x[k] for x in late)/10, 2) for k in PWM], "I floor matches 20/20")
    return {k: v for k, v in profile.items() if k not in ("wire", "directions")}


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to check the evidence.")
    forward = check_run("ros2_forward_14", 1, 43)
    reverse = check_run("ros2_reverse_15", -1, 37)
    assert forward == reverse
