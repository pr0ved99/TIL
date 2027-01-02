"""Replay this one forward drive offline. No ROS, device or network access."""
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from statistics import mean
from tempfile import TemporaryDirectory
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "04_PC_Serial_Control/tools"))
from monitor_c46 import replay, track183
from monitor_wifi183 import History, consume
from wifi183 import settings

DIGEST = "5224d6471a97060a500f83923360e3035c85552a4b0b2b544a83c24522c78fbb"
MM = 1687 / 19500
PWM = ("left_pwm_permille", "right_pwm_permille")
SPEED = ("left_cps", "right_cps")


def check_session(pc, trial):
    request = pc[0]
    plan = settings(request["plan"])
    assert request["boots"] == [trial["esp_boot"], trial["stm_boot"]]
    assert request["direction"] == "FORWARD" and not request["drop_control"]
    assert (plan["directions"], plan["mode"], plan["surface"]) == ("FF", "I", "G")
    assert (plan["targets"], plan["seconds"], plan["boost_ms"]) == ([500, 500], 2, 250)
    assert plan["launch_pm"] == plan["ff_pm"] == [150, 150] and plan["cap_pm"] == [180, 180]
    assert plan["axis_kp"] == [100, 100] and plan["axis_ki"] == [200, 200]
    assert plan["i_bounds_pm"] is None
    sent = [x["sent"] for x in pc if "sent" in x]
    assert sent[0] == "HELLO" and sent[1].endswith(",v=" + request["plan"])
    assert len(sent) == 44 and sent[1].startswith("BV,DV1_RUN,")
    assert all(s.startswith("BV,DV1_SET,") and ",sel=1,l=500,r=500," in s for s in sent[2:-1])
    assert sent[-1].startswith("BV,RELEASE,") and pc[-1]["done"]
    ack = [x["received"] for x in pc if x.get("received", {}).get("kind") == "pv_ack"]
    assert [(v["q"], v["accepted"]) for v in ack] == [(q, q <= 41) for q in range(1, 44)]
    sets = [x for x in trial["events"] if x.get("dv1") == "SET"]
    assert [x["target_seq"] for x in sets] == list(range(1, 41))
    assert all(x["targets"] == [500, 500] for x in sets)
    off, = [x for x in trial["events"] if x.get("state") == "OUTPUT_OFF"]
    last = trial["dv1_ws_set"]
    assert off["end_reason"] == "TIME_LIMIT" and (last["q"], last["decision"]) == (42, "owner")
    assert last["ws_rx_ms"] - off["esp_rx_ms"] == 28
    returned = [x["received"] for x in pc if x.get("received", {}).get("phase") == "LINK_OK"][-1]
    assert returned["fresh"] and returned["state"] == "STOPPED" and returned["reason"] == "TIME_LIMIT"
    assert (returned["accepted"], returned["applied"]) == (40, 39)
    assert not any(returned[k] for k in ("left", "right", "lc", "rc"))
    return returned


def read(z):
    pc = list(map(json.loads, z.open("drive/turn.jsonl")))
    esp, stm = pc[0]["boots"]
    saved = json.loads(z.read(f"drive/trial-{esp}-{stm}-2741901840.json"))
    status = list(map(json.loads, z.open("drive/status.jsonl")))
    stale = [x for x in status if x["pair41"]["state"] == "STALE"]
    assert len(stale) == 16 and max(x["stm_age_ms"] for x in stale) == 74
    assert all(x["pair41"]["age_ms"] >= 300 for x in stale)
    assert all(x["pair41"]["state"] == "MATCH" and x["reason"] == "ESTOP_ACTIVE"
               and x["k1"]["state"] == "BOTH_LOW" and not any(x[k] for k in ("left_pwm", "right_pwm", *SPEED))
               for x in status[-100:])
    all_boots, current = History(), History()
    stream = []
    for page in map(json.loads, z.open("drive/wire.jsonl")):
        consume(all_boots, page)
        if page.get("body", "").startswith(f"W183,1,{esp},"):
            consume(current, page)
            stream.extend(int(x.split(",", 1)[0]) for x in page["body"].splitlines()[1:])
    assert stream == list(range(64, 6940))
    trial, = all_boots.trials.values()
    assert trial == saved and (trial["wifi_gap"], trial["invalid_total"]) == (63, 1)
    assert current.before_start == current.missing == 63 and current.errors == 0
    active, = current.trials.values()
    assert active["events"] == trial["events"] and active["stm_result"] == trial["stm_result"]
    assert all(r["stm_boot"] == stm for r in current.rows)
    tel = {r["tel_ms"]: r for r in current.rows}
    result, = [track183(x) for x in z.open("drive/raw.bin") if x.startswith(b"TRK183,")]
    assert result == trial["stm_result"]
    with TemporaryDirectory() as tmp:
        for name in ("raw.bin", "rx.time", "status.jsonl"):
            z.extract("drive/" + name, tmp)
        rows, audit = replay(Path(tmp) / "drive")
    assert len(rows) == 3001 and audit.issues == 2
    usb = {r["ms"]: r for r in rows if r["boot"] == 2}
    assert all(b - a == 100 for a, b in zip(usb, list(usb)[1:]))
    assert all(x["k1"] == "BOTH_LOW" and x["reason"] == "ESTOP_ACTIVE"
               and not any(x[k] for k in PWM + SPEED) for x in rows[-100:])
    gyro = {r[2]: r[3:] for r in audit.gyro_records if r[1] == 2}
    raw = z.read("drive/raw.bin").split(b"ENC_SELF_TEST,")[-1]
    enc = {int(t): (32768 - int(l), int(r) - 2147483648)
           for t, l, r in re.findall(rb"ENC,seq=\d+,t_ms=(\d+),tim3=(\d+),tim5=(\d+)", raw)}
    return tel, result, usb, gyro, enc, check_session(pc, trial)


def check_motion(tel, result, usb, gyro, enc, end):
    on, off = result["gd_on"], result["gd_off"]
    assert (on, off, result["gd_reason"]) == (17134, 19134, "time")
    assert end["still"] == [off + 300, off + 400]
    for t in range(on, end["still"][-1] + 1, 100):
        x = tel[t]
        assert all(x[k] == usb[t][k] for k in ("seq", "j7_v", "j8_v", "j3_v", "j4_v", "k1"))
        seq, *xyz = gyro[x["gyro_ms"]]
        assert x["gyro_seq"] == seq and all(
            x[k] == round(math.degrees(v / 1000), 5) for k, v in zip(("x_dps", "y_dps", "z_dps"), xyz))
    assert all(0 < tel[t][k] <= 180 for t in range(on, off, 100) for k in PWM)
    assert all(x[k] == 0 for t, x in tel.items() if t > off for k in PWM)
    for t in end["still"]:
        assert not any(tel[t][k] for k in SPEED + PWM)
        assert [tel[t]["left_count"], tel[t]["right_count"]] == end["counts"]
    final = tuple(map(int, end["counts"]))
    assert enc[on] == (0, 0) and final == enc[19250] == enc[19551] == (1283, 1263)
    before = result["gd_last_l_count"], result["gd_last_r_count"]
    assert before == (1265, 1244) and tel[off]["encoder_ms"] == off - 2
    assert before == tuple(int(tel[off][k]) for k in ("left_count", "right_count"))
    assert enc[off + 11] == (1272, 1252)
    late = [tel[t] for t in range(off - 1000, off, 100)]
    for k, pwm in zip(SPEED, PWM):
        assert all(x[k] > 500 and x[pwm] == (140000 + 100 * (500 - x[k]) + 500) // 1000 for x in late)
        print(k, mean(x[k] for x in late), "PWM %", round(mean(x[pwm] for x in late) / 10, 2))
    print("25 matched samples, 2000 ms, STOPPED / LINK_OK", final)
    print("track mm, at rest / since -2 ms / since +11 ms",
          *(round((mean(final) - mean(start)) * MM, 3) for start in (enc[on], before, enc[off + 11])))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O")
    path = HERE / "capture.zip"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == DIGEST
    with ZipFile(path) as archive:
        check_motion(*read(archive))
