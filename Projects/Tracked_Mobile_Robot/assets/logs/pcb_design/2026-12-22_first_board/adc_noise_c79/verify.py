"""Replay stationary outputs. No hardware or per-channel noise pass/fail threshold."""
from collections import Counter
import csv
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
from adc_quality_c77 import verify as quality
from sensor_quality_c74 import verify as history
from adc_quality import Reader
from compare_common_voltage import UP, DOWN, TRIALS, compare
from export_current_adc import read_current
from export_sensor_link import measurements
from monitor_c46 import replay

# (total error target, planned upper bound on reference error), in mV or degC.
# Design 26, 22 and 23 apply to three different input substitution tests.
DESIGN = {
    "J7": (100, 25), "J8": (100, 25),
    "J3": (4.4, 1.1), "J4": (4.4, 1.1),
    "J5": (1.0, 0.25), "J6": (1.0, 0.25),
}


def c78():
    folder = BASE / "adc_raw_c78/sensor"
    lines, _ = history.checked(folder)
    adc = Reader()
    joined, _ = replay(folder, adc=adc)
    reports = [r for r in joined if r["boot"] == 2 and 11 <= r["seq"] <= 310]
    events = [e for e in adc.events if e["boot"] == 2 and 11 <= e["seq"] <= 310]
    assert [e["seq"] for e in events] == list(range(11, 311))
    assert all(e["ms"] == events[0]["ms"] + i * 100 for i, e in enumerate(events))
    assert all(e["kind"] == "summary" and e["paired"] and e["scans"] == 200
               and e["timing"] == "ok" and not any(e[k] for k in ("missing", "skipped", "unknown", "dropped"))
               for e in events)
    # Skip the pre-download boot. Keep temperature groups wholly within the window.
    start = max(i for i, line in enumerate(lines) if line.startswith(b"ENC_SELF_TEST,"))

    def boundary(seq):
        prefix = f"CURRENT_ADC,seq={seq},".encode()
        index, = (i for i in range(start, len(lines)) if lines[i].startswith(prefix))
        return index

    span = lines[boundary(11):boundary(311)]
    rows = measurements(span)
    assert [(r["seq"], r["board_ms"]) for r in rows] == [(e["seq"], e["ms"]) for e in events]
    assert [r["seq"] for r in rows if r["observed_blocks"] == 10] == list(range(20, 311, 10))
    codes = quality.mean_codes(rows, read_current(span))
    outputs = quality.outputs(rows, codes)
    # Check the direct USB export against the PC monitor at its display precision.
    assert [(r["seq"], r["ms"]) for r in reports] == [(e["seq"], e["ms"]) for e in events]
    for pin in DESIGN:
        thermal = pin in quality.THERMAL
        key = pin.lower() + ("_c" if thermal else "_v")
        sample = [r for r in reports if key in r]
        if thermal:
            assert all(r["temp_ms"] == r["ms"] and r["seq"] % 10 == 0 for r in sample)
        for r, x in zip(sample, outputs[pin], strict=True):
            assert abs(r[key] * (1 if thermal else 1000) - x) <= (0.000051 if thermal else 1e-8)
    return outputs, events


def stationary():
    # Recalculate historical windows before using them. The two shorter C-51
    # windows are reserved for rail transitions and excluded from both groups.
    results, _ = history.analyze()
    previous = results["stationary"]
    assert history.render(previous) == (history.HERE / "stationary.csv").read_text()
    for row in previous:
        if row["last_seq"] - row["first_seq"] + 1 in (100, 300):
            yield row

    previous = []
    for mode in ("OFF", "ON"):
        codes, units, events, first = quality.channels(mode)
        data, _, _ = quality.report(mode, codes, units, events, first)
        previous.extend(data)
        for r in data:
            hits = sum(e[r["channel"].lower()+"_low"] > 0 for e in events) if events else ""
            yield dict(r, trial="C-76-" + mode, state="BOTH_LOW", blocks_at_zero=hits,
                       first_seq=first, last_seq=first + 299)
    assert quality.table(previous) == (quality.HERE / "stationary.csv").read_text()

    outputs, events = c78()
    for pin, values in outputs.items():
        thermal = pin in quality.THERMAL
        counts = [e[pin.lower()+"_low"] for e in events]
        yield dict(trial="C-78", state="BOTH_LOW", first_seq=11, last_seq=310,
                   channel=pin, unit="degC" if thermal else "mV",
                   low=sum(counts), blocks_at_zero=sum(x > 0 for x in counts),
                   high=sum(e[pin.lower()+"_high"] for e in events),
                   **quality.moments(values, 1 if thermal else 10))


def common_inputs():
    # The historical DMM display is a point reading, not a synchronized trace.
    for trial, stem, display, threshold in TRIALS:
        ref = compare(trial, stem, display, threshold, quality.CALIBRATION)
        with (BASE / (stem+".csv")).open(newline="") as f:
            span = [r for r in csv.DictReader(f) if r["comparison_window"] == "1"]
        assert len(span) == ref["n"]
        for pin, key in (("J7", UP), ("J8", DOWN)):
            values = [1000 * float(r[key]) for r in span]
            yield dict(trial=trial, state="COMMON", channel=pin, unit="mV",
                       first_seq=int(ref["first_seq"]), last_seq=int(ref["last_seq"]),
                       meter_v=display, meter_spec_mv=ref["meter_spec_mv"],
                       **quality.moments(values, 10))


def comparison(r):
    pin = "VDDA" if r["channel"] == "VREFINT" else r["channel"]
    thermal = pin in quality.THERMAL
    assert r["unit"] == ("degC" if thermal else "mV")
    assert r["last_seq"] - r["first_seq"] + 1 == r["n"] * (10 if thermal else 1)
    assert abs(max(r["maximum"]-r["mean"], r["mean"]-r["minimum"]) - r["max_abs"]) < 1e-8
    result = dict(trial=r["trial"], state=r["state"], channel=pin, unit=r["unit"])
    for key in ("first_seq", "last_seq", "n", "mean", "sd", "minimum", "maximum", "max_abs"):
        result[key] = r[key]
    if pin == "VDDA":
        target = guard = bias = ""
    else:
        target, guard = DESIGN[pin]
        # Conditional sufficient bound only, assuming a fixed reference and
        # exactly this observed spread. Never add spread to individual errors.
        bias = target - guard - r["max_abs"]
    result.update(total_target=target, planned_ref_bound=guard, conditional_abs_bias_bound=bias)
    for key in ("low", "high", "blocks_at_zero", "meter_v", "meter_spec_mv"):
        result[key] = r.get(key, "")
    return result


def main():
    if not __debug__ or sys.argv[1:] not in ([], ["--write"]):
        sys.exit("usage: python3 -B verify.py [--write]")
    rows = [comparison(r) for r in (*stationary(), *common_inputs())]
    assert len({(r["state"], r["trial"], r["channel"]) for r in rows}) == len(rows)
    for state, n in (("BOTH_LOW", 9), ("BOTH_HIGH", 4), ("COMMON", 4)):
        subset = [r for r in rows if r["state"] == state]
        pins = ("J7", "J8") if state == "COMMON" else (*DESIGN, "VDDA")
        assert Counter(r["channel"] for r in subset) == {pin: n for pin in pins}
        for pin in pins:
            peak = max((r for r in subset if r["channel"] == pin), key=lambda r: r["max_abs"])
            print(state, pin, peak["trial"], f'{peak["max_abs"]:.6f}', peak["unit"])
    content = quality.table(rows).encode()
    path = HERE / "comparison.csv"
    if "--write" in sys.argv:
        path.write_bytes(content)
    assert path.read_bytes() == content, path
    print(f"C-79 OK, {len(rows)} rows")


if __name__ == "__main__":
    main()
