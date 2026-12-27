"""C-80. Replay the rail transitions without sending commands to either board."""
import csv
from io import StringIO
from itertools import pairwise
import json
from pathlib import Path
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
from sensor_quality_c74.verify import checked, inferred_counts, MOTION
from export_current_adc import FRAME, read_current
from export_adc_blocks import read_capture
from monitor_c46 import replay

# Saved C-48-family captures with a complete high interval in one boot and no
# reported PWM. The first J7 rise may be in a different boot from the J8 rise.
TRIALS = {
    "C-49c": ("air_recovery_c49c/usb", 2, 256, 346),
    "C-51": ("motor_supply_c51/usb", 1, 1744, 1797),
    "C-54": ("air_left_c54/usb", 2, 1366, 2041),
    "C-65": ("air_right_c65/usb2", 1, 570, 1725),
}
KEYS = ("j7_v", "j8_v", "j3_mv", "j4_mv", "vdda_mv", "pb0", "pc0", "pc1", "vrefint")


def legacy():
    """Check the older J8-only experiment before considering it as a control."""
    source = BASE / "adc_j8_12v_021348.log"
    raw = source.with_suffix(".bin").read_bytes().splitlines()
    assert [line for line in raw if line.startswith(b"ADC_BLOCK,")] == source.read_bytes().splitlines()
    data = read_capture(source)
    assert len(data) == 4200
    assert all(r["valid"] == "1" and int(r["seq"]) == i and
               int(r["board_ms"]) == 503 + 100*i for i, r in enumerate(data, 1))
    assert [int(r["seq"]) for r in data if float(r["pb0_counts"]) >= 1900] == list(range(782, 982))
    for a, b in [(752, 771), (792, 811), (952, 971), (4181, 4200)]:
        part = data[a-1:b]
        stats = {p: mean(float(r[p+"_counts"]) for r in part) for p in ("pa4", "pb0", "pc0", "pc1")}
        yield dict(first_seq=a, last_seq=b, **stats)


def read_trial(trial):
    name, boot, on, off = TRIALS[trial]
    folder = BASE / name
    lines, _ = checked(folder)
    records, _ = replay(folder)
    joined = {(r["boot"], r["seq"]): r for r in records}
    assert len(joined) == len(records)
    assert [(r["boot"], r["seq"]) for r in records if r["k1"] == "BOTH_HIGH"] == [
        (boot, seq) for seq in range(on, off)]
    # Split by actual boot marker, including C-65's capture attached mid-boot.
    starts = [i for i, s in enumerate(lines) if s.startswith(b"ENC_SELF_TEST,")]
    if not starts:
        starts = [0]
    assert len(starts) == boot
    packets = {}
    for n, (a, b) in enumerate(pairwise(starts + [len(lines)]), 1):
        for line in lines[a:b]:
            match = FRAME.fullmatch(line)
            if match:
                key = n, int(match[1])
                assert key not in packets
                packets[key] = line

    def segment(n, start, count):
        keys = [(n, seq) for seq in range(start, start+count)]
        adc = read_current([packets[k] for k in keys])
        rows = [joined[k] for k in keys]
        assert len({r["issues"] for r in rows}) == 1
        points = []
        for r, a in zip(rows, adc, strict=True):
            assert r["ms"] == a["board_ms"] and r["seq"] == a["seq"]
            assert r["usb_err"] == 0 and a["vrefint_cal_counts"] == 1508
            assert all(r[f"j{p+3}_v"] == float(a[f"pc{p}_pin_v"]) for p in (0, 1))
            points.append(dict(r, j3_mv=r["j3_v"]*1000, j4_mv=r["j4_v"]*1000,
                               vdda_mv=float(a["vdda_v"])*1000,
                               pb0=inferred_counts(round(r["j8_v"] * 1e6), a),
                               **{p: float(a[p+"_counts"]) for p in KEYS[-3:]}))
        return points

    j7 = next(r["seq"] for r in records if r["boot"] == 1 and r["k1"] == "J7_ONLY")
    if trial != "C-65":
        yield "J7_up", j7, segment(1, j7-30, 60)
    else:
        assert min(s for n, s in joined if n == 1) == j7
    # Check all reported motion between both edges, including the gap.
    span = segment(boot, on-30, off-on+60)
    assert all(r[k] == 0 for r in span for k in MOTION)
    assert len({(r["left_count"], r["right_count"]) for r in span}) == 1
    yield "J8_up", on, span[:60]
    yield "J8_down", off, span[-60:]
    # Compare two windows after the relay opened, while J7 is still high.
    # The last 20 records run from off+60 through off+79.
    if trial != "C-65":
        yield "tail", off, segment(boot, off+10, 70)
    else:
        assert joined[boot, off+40]["j7_v"] < 10


def summarize(points):
    assert all(r["pair"] == "MATCH" and all(r[k] == 0 for k in MOTION) for r in points)
    assert len({(r["left_count"], r["right_count"]) for r in points}) == 1
    assert len({r["k1"] for r in points}) == 1
    return dict(first_seq=points[0]["seq"], last_seq=points[-1]["seq"],
                state=points[0]["k1"], **{k: mean(r[k] for r in points) for k in KEYS},
                j3_sd_mv=stdev(r["j3_mv"] for r in points), j4_sd_mv=stdev(r["j4_mv"] for r in points))


def analyze():
    windows, contrasts, traces = [], [], []
    for trial in TRIALS:
        for event, anchor, pts in read_trial(trial):
            meta = dict(trial=trial, boot=pts[0]["boot"], event=event, anchor_seq=anchor)
            expected_offset = 10 if event == "tail" else -30
            assert all(p["seq"] == anchor+expected_offset+i for i,p in enumerate(pts))
            a, b = summarize(pts[:20]), summarize(pts[-20:])
            if event == "J7_up":
                assert (a["state"], b["state"]) == ("BOTH_LOW", "J7_ONLY")
            else:
                assert all(p["j7_v"] > 10 for p in pts)
                if event == "J8_up":
                    assert (a["state"], b["state"]) == ("J7_ONLY", "BOTH_HIGH")
                elif event == "J8_down":
                    assert a["state"] == "BOTH_HIGH" and b["j8_v"] < 2
                else:
                    assert all(p["reason"] == "ESTOP_ACTIVE" for p in pts)
            windows.extend([dict(meta, part="A", **a), dict(meta, part="B", **b)])
            delta = {"d_"+k: b[k]-a[k] for k in KEYS}
            if event == "J8_up":
                assert delta["d_pb0"] > 0 and delta["d_pc1"] < delta["d_pc0"] < 0
            # Recompute both windows at exactly the same inferred VDDA to
            # separate the numerical reference factor from raw count changes.
            rail = mean(p["vdda_mv"] for p in pts[:20]+pts[-20:])
            fixed = {f"fixed_j{i+3}_mv": rail * delta[f"d_pc{i}"] / 4095 for i in (0, 1)}
            # Compare the halves nearest the transition (10 blocks per side).
            short = {f"short_{k}": mean(r[k] for r in pts[-20:-10])-mean(r[k] for r in pts[10:20])
                     for k in ("j3_mv", "j4_mv")}
            contrasts.append(dict(meta, **delta, **fixed, **short))
            traces.append(dict(meta, a=a, b=b, samples=[
                [p["seq"], p["ms"], *[round(p[k], 6) for k in KEYS[:5]]] for p in pts]))
    assert (len(windows), len(contrasts)) == (28, 14)
    return windows, contrasts, traces


def table(rows):
    stream = StringIO()
    out = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
    out.writeheader()
    for r in rows:
        out.writerow({k: f"{v:.7f}" if isinstance(v, float) else v for k,v in r.items()})
    return stream.getvalue()


def main():
    if not __debug__ or sys.argv[1:] not in ([], ["--write"]):
        sys.exit("usage: python3 -B verify.py [--write]")
    windows, contrasts, traces = analyze()
    results = {"windows.csv": table(windows), "changes.csv": table(contrasts),
               "legacy.csv": table(list(legacy()))}
    payload = json.dumps(traces, allow_nan=False, separators=(",", ":"))
    template = (HERE / "template.html").read_text()
    assert template.count("__DATA__") == 1
    results["review.html"] = template.replace("__DATA__", payload)
    for name, content in results.items():
        path = HERE / name
        if "--write" in sys.argv:
            path.write_bytes(content.encode())
        assert path.read_bytes() == content.encode(), name
    print("C-80 OK. 4 captures, 14 contrasts, 28 windows, 4 legacy windows")


if __name__ == "__main__":
    main()
