"""Rebuild the straight-run comparison from two archived DV1 trials. Offline only."""
import argparse
import csv
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import mean
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path[:0] = [str(ROOT / "04_PC_Serial_Control/tools"), str(ROOT / "03_Firmware/tests")]
from analyze_encoder_distance import DEFAULT_MODEL, coefficient
from monitor_c46 import track183
from monitor_wifi183 import History, consume
from wifi183 import settings

SOURCES = {
    "ros2_forward_14": "88148e89127d44f9ca5134d1c787c57fedb918bfd8ab3939ce341c3eceaf4a88",
    "ros2_reverse_15": "e7522418a4e4cece34bb49988616a91621f24541261bcab4304e5b0b9df732a9",
}
SCALE = coefficient(json.loads(DEFAULT_MODEL.read_text(encoding="utf-8-sig")))
ENC = re.compile(rb"ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)")


def diff(a, b):
    return [x - y for x, y in zip(a, b, strict=True)]


def mm(pair):
    return round(mean(pair) * float(SCALE), 4)


def load(folder):
    path = HERE.parent / folder / "capture.zip"
    assert sha256(path.read_bytes()).hexdigest() == SOURCES[folder]
    with ZipFile(path) as z:
        pc = list(map(json.loads, z.open("drive/turn.jsonl")))
        history = History()
        for page in map(json.loads, z.open("drive/wire.jsonl")):
            consume(history, page)
        raw = z.read("drive/raw.bin").splitlines(keepends=True)
    trial, = history.trials.values()
    assert [trial["esp_boot"], trial["stm_boot"]] == pc[0]["boots"]
    result, = (track183(line) for line in raw if line.startswith(b"TRK183,"))
    assert result == trial["stm_result"] and trial["base"] == result["gd_base"]
    # Only the reboot containing the matching TRK183 result. Earlier boots can reuse ticks.
    reset, = (i for i, line in enumerate(raw) if line.startswith(b"ENC_SELF_TEST,"))
    assert any(line.startswith(b"TRK183,") for line in raw[reset:])
    tel = [r for r in history.rows if [r["esp_boot"], r.get("stm_boot")] == pc[0]["boots"]]
    return pc, trial, tel, raw[reset:]


def usb_samples(raw, on, off, stop, sign, origin, final):
    # The two hardware counters run in opposite senses and do not wrap in these logs.
    samples = []
    for line in raw:
        match = ENC.fullmatch(line.rstrip(b"\r\n"))
        if match:
            seq, t, tim3, tim5 = map(int, match.groups())
            if on - 100 <= t <= stop + 100:
                absolute = [32768 - tim3, tim5 - 2147483648]
                pos = [sign * c for c in diff(absolute, origin)]
                samples.append((seq, t - off, pos))
    assert all(q == p+1 and 100 <= b-a <= 120
               for (p, a, _), (q, b, _) in zip(samples, samples[1:]))
    assert samples[0][2] == [0, 0] and samples[-1][2] == final
    assert samples[-1][1] >= stop - off
    return [(t, pos) for _, t, pos in samples]


def analyze(folder, sign):
    pc, trial, tel, raw = load(folder)
    profile = settings(pc[0]["plan"])
    assert profile["mode"] == "I" and profile["targets"] == [500, 500]
    assert profile["ff_pm"] == [150, 150] and profile["seconds"] == 2
    assert profile["directions"] == ("FF" if sign > 0 else "RR")
    requests = [e["targets"] for e in trial["events"] if e.get("dv1") == "SET"]
    assert requests and all(t == [sign * 500] * 2 for t in requests)
    result = trial["stm_result"]
    on, off = result["gd_on"], result["gd_off"]
    assert off - on == 2000 and result["gd_reason"] == "time"
    returned, = (e["received"] for e in pc if e.get("received", {}).get("phase") == "LINK_OK")
    assert returned["state"] == "STOPPED" and returned["reason"] == "TIME_LIMIT"
    still = returned["still"]
    assert off < still[0] < still[1] and still[1] - still[0] == 100
    rows = [r for r in tel if on - 100 <= r["tel_ms"] <= still[1]]
    assert on - 100 <= rows[0]["tel_ms"] < on
    assert all(95 <= b["tel_ms"] - a["tel_ms"] <= 105 for a, b in zip(rows, rows[1:]))
    assert [r["tel_ms"] for r in rows[-2:]] == still
    origin = [int(rows[0][k + "_count"]) for k in ("left", "right")]
    final = [sign * c for c in diff(list(map(int, returned["counts"])), origin)]
    points = []

    def pair(r, key):
        return [sign * int(r[k + key]) for k in ("left", "right")]

    for r in rows:
        t = r["tel_ms"] - off
        assert r["encoder_valid"] and 0 <= r["tel_ms"] - r["encoder_ms"] <= 20
        pos = diff(pair(r, "_count"), [sign * c for c in origin])
        cps, pwm = pair(r, "_cps"), pair(r, "_pwm_permille")
        if -2000 <= t < 0:
            assert all(0 < v <= 180 for v in pwm)
        else:
            assert pwm == [0, 0]
        points.append(dict(tel_ms=t, enc_ms=r["encoder_ms"]-off, pos=pos, cps=cps, pwm=pwm))
    assert all(p["pos"] == final and p["cps"] == [0, 0] for p in points[-2:])
    active = [p for p in points if -2000 <= p["tel_ms"] < 0]
    late = [p["cps"] for p in active if p["tel_ms"] >= -1000]
    assert len(active) == 20 and len(late) == 10 and min(map(min, late)) > 500
    speed = [mean(axis) for axis in zip(*late)]
    usb = usb_samples(raw, on, off, still[1], sign, origin, final)
    # Keep encoder and report clocks separate. No synthetic sample at the time of cutoff.
    observations = sorted([(p["enc_ms"], p["pos"], "TEL") for p in points]
                          + [(t, pos, "USB") for t, pos in usb])
    ideal = profile["targets"][0] * profile["seconds"]
    first_over = next(i for i, (_, pos, _) in enumerate(observations) if mean(pos) > ideal)
    assert first_over > 0 and observations[first_over][0] < 0
    around_ideal = [obs[0] for obs in observations[first_over-1:first_over+1]]
    after = [(t, pos, src) for t, pos, src in observations if 0 < t <= still[1]-off]
    reference = [sign * result["gd_last_" + k + "_count"] for k in "lr"]
    peak = max(after, key=lambda x: sum(x[1]))
    settled = next(t for i, (t, _, _) in enumerate(after) if all(p == final for _, p, _ in after[i:]))
    first_zero = next(p for p in points if p["tel_ms"] >= 0)
    # This particular archive has identical counts at coinciding USB and TEL ticks.
    for (t1, a, _), (t2, b, _) in zip(observations, observations[1:]):
        if t1 == t2:
            assert a == b
    metrics = dict(
        folder=folder, direction_sign=sign, on_ms=on, off_ms=off,
        late_mean_cps=speed, late_excess_pct=[round((v-500)/5, 2) for v in speed],
        late_min_cps=[min(axis) for axis in zip(*late)],
        ideal_mm=mm([ideal]*2), ideal_crossing_samples_ms=around_ideal,
        last_active_enc_ms=active[-1]["enc_ms"],
        last_active_mm=mm(active[-1]["pos"]), final_counts=final, final_mm=mm(final),
        first_pwm_zero_tel_ms=first_zero["tel_ms"], paired_enc_ms=first_zero["enc_ms"],
        last_monitor_counts=reference, monitor_to_final=diff(final, reference),
        monitor_to_final_mm=mm(diff(final, reference)),
        first_after_ms=after[0][0], first_after_source=after[0][2],
        first_after_to_final=diff(final, after[0][1]), first_after_to_final_mm=mm(diff(final, after[0][1])),
        sampled_peak_ms=peak[0], sampled_peak_counts=peak[1], sampled_peak_mm=mm(peak[1]),
        final_plateau_sample_ms=settled, still_tel_ms=[t-off for t in still],
        stop_distance_mm=None, stop_delay_ms=None)
    return metrics, points, usb


def main(out):
    assert SCALE == Fraction(1687, 19500)
    out.mkdir(parents=True, exist_ok=True)
    runs = [analyze("ros2_forward_14", 1), analyze("ros2_reverse_15", -1)]
    summary = [m for m, _, _ in runs]
    (out / "summary.json").write_text(json.dumps(summary, indent=2)+"\n")
    with (out / "samples.csv").open("w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow("run,source,enc_rel_ms,tel_rel_ms,left_counts,right_counts,left_cps,right_cps,left_pm,right_pm".split(","))
        for m, points, usb in runs:
            rows = [["TEL", p["enc_ms"], p["tel_ms"], *p["pos"], *p["cps"], *p["pwm"]] for p in points]
            rows.extend(["USB", t, "", *pos, "", "", "", ""] for t, pos in usb)
            for row in sorted(rows, key=lambda row: row[1]):
                writer.writerow([m["folder"], *row])
    template = (HERE / "compare.html.in").read_text()
    (out / "compare.html").write_text(template.replace("@RUNS@", json.dumps(runs, separators=(",", ":"))))
    for m in summary:
        print(m["folder"], m["late_mean_cps"], "CPS", m["final_mm"], "mm", m["monitor_to_final"], "counts")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run without -O to enable evidence checks.")
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    main(cli.parse_args().out)
