"""Audit saved live evidence and size a hypothetical, ratio-preserving CPS limit."""
import csv
import json
import math
from pathlib import Path
import sys

from run_live import verify, HERE
from bridge import SPACING_MM, mapped, track_targets, convert, INPUT_EXPIRY_MS

sys.path.insert(0, str(HERE.parent / "encoder_odom"))
from wheel_odom import WheelOdometry

# This is the comparison point tested in the air, not a ground speed rating.
BENCH_CPS = 320


def common_limit(left, right):
    scale = BENCH_CPS / max(BENCH_CPS, abs(left), abs(right))
    return left * scale, right * scale


def read_csv(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def analyze(folder, mm_per_count):
    metrics, result = verify("arrive" if folder.name == "arrive" else "cancel", folder)
    assert metrics == json.loads((folder / "motion.json").read_text())
    commands = read_csv(folder / "targets.csv")
    source = json.loads((folder / "source.json").read_text())
    native = read_csv(folder / "native.csv")
    assert result["commands"] == len(commands) == len(native) - 5
    assert native[-3]["event"] == "DISARM" and native[-2]["event"] == "REPLAY_REJECTED"
    assert int(native[-3]["ms"]) == result["stop_ms"] + 250
    assert all((r["state"],r["left_pwm"],r["right_pwm"]) == ("DISARMED","0","0")
               for r in native[-3:])
    rows = []
    prev_t = prev_n = -100
    for r, ack in zip(commands, native[2:-3], strict=True):
        n, t = int(r["sample"]), int(r["ms"])
        owner, number, stamp, twist, reason, received = source[n-1]
        assert owner == 1 and n == number > prev_n and reason == "forward"
        assert t - prev_t >= 80 and stamp <= received <= t < result["stop_ms"]
        assert t - stamp == int(r["age_ms"]) < INPUT_EXPIRY_MS
        prev_t, prev_n = t, n
        v, w = convert(twist)
        assert (int(r["vx_mmps"]),int(r["w_mradps"])) == (v,w)
        assert (int(ack["vx_mmps"]),int(ack["w_mradps"]),int(ack["ms"])) == (v,w,t+250)
        assert ack["event"] == "CMD" and ack["state"] == "ARMED"
        pwm = int(ack["left_pwm"]), int(ack["right_pwm"])
        assert mapped(v,w) == pwm == (int(r["left_pwm"]),int(r["right_pwm"]))
        speeds = track_targets(v,w)
        raw = track_targets(twist[0]*1000,twist[5]*1000)
        for i, side in enumerate(("left","right")):
            assert math.isclose(float(r[side+"_mm_s"]),speeds[i],abs_tol=1e-6)
            assert pwm[i]*speeds[i] >= 0 and pwm[i]*raw[i] >= 0
        left, right = (x / mm_per_count for x in speeds)
        a,b = common_limit(left,right)
        assert math.isclose(a*right,b*left,abs_tol=1e-9) and max(abs(a),abs(b)) <= BENCH_CPS+1e-9
        rows.append((t,n,left,right,a,b))
    with (folder / "cps.csv").open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["host_ms","sample","ideal_left","ideal_right","scaled_left","scaled_right"])
        writer.writerows([t,n,*(round(x,4) for x in values)] for t,n,*values in rows)
    different = sum(l != r for _,_,l,r,_,_ in rows)
    assert result["different"] == different
    return dict(commands=len(rows), different=different,
                peak_cps=max(max(abs(l),abs(r)) for _,_,l,r,_,_ in rows),
                either_above_320=sum(max(abs(l),abs(r)) > 320 for _,_,l,r,_,_ in rows),
                both_above_320=sum(min(abs(l),abs(r)) > 320 for _,_,l,r,_,_ in rows),
                scaled_min_cps=min(min(abs(l),abs(r)) for *_,l,r in rows),
                scaled_below_280=sum(min(abs(l),abs(r)) < 280 for *_,l,r in rows))


def main(root):
    model = WheelOdometry()
    assert math.isclose(SPACING_MM, model.spacing*1000)
    k = float(model.mm_per_count)
    assert common_limit(0,0) == (0,0) and common_limit(80,-96) == (80,-96)
    assert common_limit(-640,320) == (-320,160) and common_limit(0,-480) == (0,-320)
    report = dict(mm_per_count=k, bench_320_mm_s=k*BENCH_CPS)
    for mode in ("arrive", "cancel", "cancel100"):
        folder = root / mode
        report[mode] = analyze(folder, k)
        if mode != "arrive":
            log = (folder / "ros/bt_navigator.log").read_text()
            assert "Goal canceled" in log
            assert "Cancellation was successful" in (folder / "ros/controller_server.log").read_text()
            report[mode]["halt_result_error"] = "Failed to get result for follow_path" in log
            if mode == "cancel100":
                assert json.loads((folder/"override.json").read_text()) == {
                    "bt_navigator": ["default_cancel_timeout:=100"]}
                assert "[ERROR]" not in log and "[FATAL]" not in log
    faults = {}
    for name, reason in (("silent","expired"), ("rival","identity_or_age"),
                         ("duplicate","identity_or_age"), ("killed","owner_closed"),
                         ("reversal","opposite_track")):
        folder = root/"faults"/name
        native = read_csv(folder/"native.csv")
        result = json.loads((folder/"receiver.json").read_text())
        assert len(native) == 6 and int(native[2]["left_pwm"]) > 0 and int(native[2]["right_pwm"]) > 0
        assert native[3]["event"] == ("OWNER_CLOSED" if name == "killed" else "DISARM")
        assert native[4]["event"] == "REPLAY_REJECTED" and result["reason"] == reason
        assert all((r["state"], r["left_pwm"], r["right_pwm"]) == ("DISARMED","0","0")
                   for r in native[-3:])
        faults[name] = result["stop_ms"]
    report["input_to_stop_host_ms"] = faults
    text = json.dumps(report, indent=2)+"\n"
    (root/"summary.json").write_text(text)
    print(text)


if __name__ == "__main__":
    if not __debug__ or len(sys.argv) != 2:
        sys.exit("Specify an existing test output directory, without -O")
    main(Path(sys.argv[1]))
