"""Reconcile the two archived TRK183 pivots, including stopped endpoints."""
import csv
import json
import math
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / "05_ROS2_Integration/bench/encoder_odom"))
from compare_motion import GYRO, History, convert, read, replay, require
from monitor_c46 import track183
from monitor_wifi183 import consume
from wheel_odom import track_spacing

PAIRS = [
    ("IMG_0457", "1798536174366", 2131600825, 480, "apply_late", 370),
    ("IMG_0458", "1798536377428", 3772543110, 900, "time", 2000),
]
# Approx. 542 pixels between track centerlines at the half-resolution analysis size.
PX_MM = 542 / (1000 * track_spacing())


def camera(rows, name):
    part = [r for r in rows if r["clip"] == name]
    pre, post = [[r for r in part if r["window"] == tag] for tag in ("pre", "post")]
    require(len(pre) == len(post) == 4 and all(int(r["bg_inliers"]) >= 30 and
            int(r["body_inliers"]) >= 50 for r in part), "incomplete camera fits")

    def change(field):
        a, b = [[float(r[field]) for r in window] for window in (pre, post)]
        return median(b) - median(a)

    yaw = change("yaw_deg")
    shift = math.hypot(change("right_px"), change("down_px"))
    result = dict(video_deg=yaw, right_px=change("right_px"), down_px=change("down_px"),
                  shift_px=shift, shift_mm=shift/PX_MM)
    for half in ("top", "bottom"):
        result[half + "_deg"] = change(half + "_deg")
        result[half + "_mm"] = math.hypot(change(half + "_right_px"),
                                          change(half + "_down_px")) / PX_MM
    # Sensitivity to a reference point displaced by 5 pixels, not a confidence interval.
    result["ref_5px_mm"] = 10*abs(math.sin(math.radians(yaw)/2))/PX_MM
    return result


def check_usb(boots, end, gyro, s):
    tag = f"TRK183,base={end['gd_base']},".encode()
    boot, = [b for b in boots if tag in b]
    result, = [track183(line) for line in boot.splitlines(True) if line.startswith(tag)]
    require(result == end, "USB result")
    imu, ticks = [], []
    for line in boot.splitlines(True):
        m = GYRO.fullmatch(line)
        if m and gyro[0][0] <= int(m[1]) <= gyro[-1][0]:
            imu.append((int(m[1]), int(m[2]), int(m[5])))
        elif line.startswith(b"ENC,"):
            f = dict(v.split(b"=") for v in line.strip().split(b",")[1:])
            if gyro[0][0] <= int(f[b"t_ms"]) <= gyro[-1][0]:
                ticks.append((int(f[b"tim3"]), int(f[b"tim5"])))
    require(imu == gyro and ticks and ticks[0][0]-ticks[-1][0] == s["left_ct"]
            and ticks[-1][1]-ticks[0][1] == s["right_ct"], "USB motion")


def measure(pair, history, boots, rows):
    clip, identifier, base, cap, expected, duration = pair
    data = read(HERE / f"TMR_TRK183_{identifier}.json")
    states = [e["data"] for e in data["events"] if e["kind"] == "state"]
    last = states[-1]
    proof = last["proof47"]
    key = f"{data['boot']}-{proof['stm']}-{base}"
    trial = history.trials[key]
    require(trial == read(HERE / f"trial-{key}.json"), "Wi-Fi replay")
    end, esp = trial["stm_result"], trial["esp_result"]
    require(base == end["gd_base"] == last["start67"]["base"], "trial identity")
    require(proof == dict(stage=3, stm=trial["stm_boot"], stop=esp["stop_seq"],
                          ack=esp["ack_ms"], first=esp["first_ms"], second=esp["second_ms"])
            and esp["proof_stage"] == 3 and end["gd_off"] <= proof["ack"] < proof["first"]
            < proof["second"], "stop proof")
    require(last["reason"] == esp["esp_reason"] == "new_offer"
            and last["phase"] == "LINK_ABORTED" and "new_offer" in data["result"]
            and end["gd_reason"] == expected and end["gd_end"] == end["gd_off"]
            and end["gd_off"] - end["gd_on"] == duration, "terminal state")
    p = next(e for e in trial["events"] if e.get("esp_reason") == "new_offer")
    r, = [e for e in trial["events"] if "gd_reason" in e]
    require(p["stream_id"] + 1 == r["stream_id"], "result order")
    plan = esp["requested"]
    frame = next(e["data"]["frame"] for e in data["events"]
                 if e["kind"] == "request" and e["data"]["op"] == "TX1_RUN")
    require(frame.endswith(",v="+plan["wire"]) and plan["cap_pm"] == [cap, cap]
            and data["initial"] == dict(surface=plan["surface"], mode=plan["mode"],
                dirs=plan["directions"], goal=plan["targets"], cap=plan["cap_pm"],
                ms=plan["boost_ms"], seconds=plan["seconds"], launch=plan["launch_pm"],
                pi=dict(kp=plan["axis_kp"], ki=plan["axis_ki"], ff=plan["ff_pm"],
                        minus=None, plus=None)) and plan["i_bounds_pm"] is None,
            "browser and radio settings")

    s = replay(clip, data, history)["summary"]
    events = [(e["ms"], e["data"]) for e in data["events"] if e["kind"] == "status"]
    _, reports, gyro, *_ = convert(events, data["boot"], False)
    check_usb(boots, end, gyro, s)
    tel = [t for t in history.rows if t and t["esp_boot"] == data["boot"]
           and t["stm_boot"] == proof["stm"] and reports[0]["stm_t_ms"] <= t["ms"]
           <= reports[-1]["stm_t_ms"]]
    require(len(tel) == len(reports) and len({t["wifi_gap"] for t in tel}) == 1
            and not any(t["err"] or t["drop"] for t in tel), "link coverage")
    for t, report in zip(tel, reports):
        require(all(t[key + "_permille"] == report[key] for key in ("left_pwm", "right_pwm"))
                and all(t[key] == report[key] for key in ("left_cps", "right_cps")), "TEL")
    require(all(end["gd_on"] <= t["ms"] < end["gd_off"] for t in tel
                if t["left_pwm_permille"] or t["right_pwm_permille"]), "output timing")
    out = dict(clip=clip, base=base, cap_pct=cap/10, reason=expected, pwm_ms=duration,
               peak_l_pct=max(t["left_pwm"] for t in reports)/10,
               peak_r_pct=min(t["right_pwm"] for t in reports)/10,
               left_ct=s["left_ct"], right_ct=s["right_ct"], enc_deg=s["enc_deg"],
               gyro_deg=s["gyro_deg"], odom_mm=math.hypot(s["x_mm"], s["y_mm"]),
               enc_samples=s["enc_samples"], gyro_samples=s["gyro_samples"],
               **camera(rows, clip))
    return {k: round(v, 5) if isinstance(v, float) else v for k, v in out.items()}


if __name__ == "__main__":
    history = History()
    with ZipFile(HERE / "capture.zip") as z:
        for line in z.open("wifi/wire.jsonl"):
            consume(history, json.loads(line))
        boots = z.read("usb/raw.bin").split(b"ENC_SELF_TEST")
    with (HERE / "video.csv").open() as f:
        rows = list(csv.DictReader(f))
    results = [measure(pair, history, boots, rows) for pair in PAIRS]
    with (HERE / "summary.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=results[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(results)
    print(*results, sep="\n")
