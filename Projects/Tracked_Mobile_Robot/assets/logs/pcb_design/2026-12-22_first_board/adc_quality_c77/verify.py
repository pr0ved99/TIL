"""C-77. Offline replay of stationary ADC measurements. Uses only the standard library."""
import argparse
import csv
from hashlib import sha256
from io import StringIO
from itertools import pairwise
import json
from math import sqrt
from pathlib import Path
from statistics import correlation, mean, median, stdev
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
from adc_diag_c76.verify import window
from sensor_quality_c74.verify import CAPTURES, checked, inferred_counts
from compare_common_voltage import CAL, TRIALS, compare
from export_adc_blocks import K1_SOURCE_GAIN, add_pin_voltages, read_capture
from export_current_adc import read_current
from export_sensor_link import measurements
from export_temperature_adc import read_temperature
from monitor_c46 import TABLE, ntc_temperature

RANK = ("J7", "VREFINT", "J8", "J3", "J4", "J5", "J6")
THERMAL = ("J5", "J6")
CALIBRATION = json.loads(CAL.read_text())["vrefint_cal_counts"]
BENCH = CAL.parent.parent / "2026-11-26_e07_m01_adc7_dma"


def blocks(folder, first, count):
    """Include complete temperature groups only. Keep original arrival order."""
    raw, _ = checked(folder)
    # The six historical low-voltage windows all belong to the first boot.
    starts = [i for i,s in enumerate(raw) if s.startswith(b"ENC_SELF_TEST,")]
    if len(starts) > 1:
        raw = raw[:starts[1]]
    assert first % 10 == 1 and count % 10 == 0

    def boundary(n):
        mark = f"CURRENT_ADC,seq={n},".encode()
        index, = (i for i, s in enumerate(raw) if s.startswith(mark))
        return index

    span = raw[boundary(first):boundary(first + count)]
    rows = measurements(span)
    assert [r["seq"] for r in rows] == list(range(first, first + count))
    assert [r["seq"] for r in rows if r["observed_blocks"] == 10] == list(range(first+9, first+count, 10))
    return rows, read_current(span)


def moments(values, hz):
    center = mean(values)
    return dict(n=len(values), mean=center, sd=stdev(values), minimum=min(values), maximum=max(values),
                pp=max(values)-min(values), max_abs=max(abs(v-center) for v in values),
                within_1s_sd=sqrt(mean(stdev(values[i:i+hz])**2 for i in range(0, len(values), hz))) if hz > 1 else "",
                last5_minus_first5=mean(values[-5*hz:])-mean(values[:5*hz]))


def channels(mode):
    on = mode == "ON"
    folder = BASE / "adc_diag_c76" / ("sensor_on" if on else "sensor_off")
    events = window(folder, enabled=on)
    first = 121 if on else 341
    rows, current = blocks(folder, first, 300)
    codes = mean_codes(rows, current)
    if on:
        assert len(events) == len(rows)
        assert all((e["seq"], e["ms"]) == (r["seq"], r["board_ms"]) for e,r in zip(events,rows))
    return codes, outputs(rows, codes), events, first


def mean_codes(rows, current):
    assert all(c["vrefint_cal_counts"] == CALIBRATION for c in current)
    assert all(r["state"] == "BOTH_LOW" for r in rows)
    codes = {p: [] for p in RANK}
    for row, c in zip(rows, current, strict=True):
        assert (row["seq"],row["board_ms"]) == (c["seq"],c["board_ms"])
        for p, key in (("J7","j7_uv"), ("J8","j8_uv")):
            codes[p].append(inferred_counts(row[key], c))
        for p, key in (("J3","pc0"), ("J4","pc1"), ("VREFINT","vrefint")):
            codes[p].append(float(c[key+"_counts"]))
        if row["observed_blocks"]:
            for p, key in zip(THERMAL, ("pc2", "pc3")):
                codes[p].append(float(row[key+"_counts"]))
    return codes


def outputs(rows, codes):
    units = {}
    vdda = [3300 * CALIBRATION / x for x in codes["VREFINT"]]
    for p, key in (("J7","j7_uv"), ("J8","j8_uv"), ("J3","pc0_pin_v"), ("J4","pc1_pin_v")):
        units[p] = [r[key]/1000 if key.endswith("_uv") else float(r[key])*1000 for r in rows]
    for p, key in zip(THERMAL, ("pc2_bench_c", "pc3_bench_c")):
        units[p] = [float(r[key]) for r in rows if r["observed_blocks"]]
    units["VREFINT"] = vdda  # Estimate of VDDA, not the bandgap voltage.
    return units


def report(mode, codes, units, events, first):
    data, sensitivity, traces = [], [], {}
    rail = mean(units["VREFINT"])
    for p in RANK:
        hz = 1 if p in THERMAL else 10
        values = units[p]
        assert len(values) == len(codes[p]) == hz * 30
        unit = "degC" if p in THERMAL else "mV"
        info = dict(mode=mode, channel=p, unit=unit, hz=hz, first_seq=first+10//hz-1,
                    last_seq=first+299, **moments(values,hz))
        info.update(code_mean=mean(codes[p]), code_sd=stdev(codes[p]),
                    code_min=min(codes[p]), code_max=max(codes[p]))
        info.update(raw_min="", raw_max="", raw_pp_median_100ms="", low="", high="")
        if events:
            a, b = [e[p.lower()+"_min"] for e in events], [e[p.lower()+"_max"] for e in events]
            width = 10//hz
            for i, x in enumerate(codes[p]):
                # A 1 s NTC mean spans ten DMA halves, not just the last half.
                assert mean(a[i*width:(i+1)*width]) <= x <= mean(b[i*width:(i+1)*width])
            info.update(raw_min=min(a), raw_max=max(b), raw_pp_median_100ms=median(y-x for x,y in zip(a,b)),
                        low=sum(e[p.lower()+"_low"] for e in events), high=sum(e[p.lower()+"_high"] for e in events))
        data.append(info)
        series = dict(values=values, codes=codes[p])
        if p in ("J7","J8","J3","J4"):
            gain = float(K1_SOURCE_GAIN) if p in ("J7","J8") else 1.0
            # No intermediate rounding. Isolate the reference term at the same observed codes.
            observed = [x*v*gain/4095 for x,v in zip(codes[p],units["VREFINT"])]
            assert max(abs(x-y) for x,y in zip(observed, values)) < 0.000501
            fixed = [x*rail*gain/4095 for x in codes[p]]
            change = [x-y for x,y in zip(observed, fixed)]
            series["fixed"] = fixed
            sensitivity.append(dict(mode=mode,channel=p,held_vdda_mv=rail,
                                    sd_scaled_mv=stdev(observed),sd_held_mv=stdev(fixed),
                                    delta_sd_mv=stdev(change),max_abs_delta_mv=max(map(abs,change)),
                                    delta_pp_mv=max(change)-min(change)))
        traces[p] = {k:[round(x,8) for x in v] for k,v in series.items()}
    return data, sensitivity, traces


def adjacent(mode, codes):
    """Descriptive, unscaled mean codes. The wrap is not a one-block delay."""
    for a, b in zip(RANK, RANK[1:]+RANK[:1]):
        n = min(len(codes[a]), len(codes[b]))
        def match(xs):
            width = len(xs)//n
            return [mean(xs[j:j+width]) for j in range(0, len(xs), width)]
        x, y = match(codes[a]), match(codes[b])
        assert len(x) == len(y) == n
        dx, dy = ([v-u for u,v in pairwise(s)] for s in (x,y))
        yield dict(mode=mode,previous=a,following=b,window_ms=30000//n,n=n,
                   r_mean=correlation(x,y),n_diff=n-1,r_first_diff=correlation(dx,dy))


def prior_correlations():
    """Use every C-74 30 s low-voltage window, regardless of correlation."""
    old = list(csv.DictReader((BASE / "sensor_quality_c74/stationary.csv").open()))
    trials = [r for r in old if r["channel"] == "J3" and r["state"] == "BOTH_LOW"]
    assert len(trials) == 6
    for r in trials:
        trial = r["trial"]
        assert r["boot"] == "1" and r["n"] == "300"
        rows, current = blocks(BASE / CAPTURES[trial], int(r["first_seq"]), 300)
        assert all(row["state"] == "BOTH_LOW" for row in rows)
        codes = mean_codes(rows, current)
        for pin, readings in outputs(rows, codes).items():
            key = "VDDA" if pin == "VREFINT" else pin
            prior, = [q for q in old if q["channel"] == key and q["trial"] == trial and q["state"] == "BOTH_LOW"]
            # Reproduce C-74's display precision before verifying its stationary windows.
            if pin == "VREFINT":
                readings = [1000*float(c["vdda_v"]) for c in current]
            if pin in THERMAL:
                readings = [round(ntc_temperature(v, 10000, TABLE), 4) for v in codes[pin]]
            assert abs(stdev(readings)-float(prior["sd"])) <= 0.00000051, (trial,pin)
            assert abs(mean(readings)-float(prior["mean"])) <= 0.00000051, (trial,pin)
        yield from adjacent(trial, codes)


def perturbations():
    """Observed means, no assumed crosstalk threshold. Each row describes one window."""
    def result(trial, setup, source, rows, a, b, x, y, units, control="", z=None):
        assert len(rows) == len(x) == len(y)
        return dict(trial=trial, setup=setup, source=source, first_seq=rows[0]["seq"],
                    last_seq=rows[-1]["seq"], n=len(rows), previous=a, following=b,
                    unit=units, previous_mean=mean(x), following_mean=mean(y),
                    following_sd=stdev(y), other=control, other_mean=mean(z) if z else "")

    # 2026-11-27 bench. PC3 divider held while PC2 changed.
    for name, digest in [
        ("pc2_step_state_a_seq453_482.log", "225ea222f40f1e8654f8860948067253b79b9abeda92a7276209a3de4acf0f5f"),
        ("pc2_step_state_b_seq111_140.log", "773eb72dbe257ac30fdc1051dc56d26ff2f1d4f82ce2fc28245d1dc5eb806472"),
    ]:
        path = BENCH / name
        assert sha256(path.read_bytes()).hexdigest() == digest
        rows = read_capture(path)
        assert len(rows) == 30 and all(r["valid"] == "1" and r["message"] == "ADC_BLOCK" for r in rows)
        assert all(int(b["seq"]) - int(a["seq"]) == 1 and int(b["board_ms"]) - int(a["board_ms"]) == 100
                   for a,b in pairwise(rows))
        add_pin_voltages(rows, CALIBRATION)
        yield result("Nov27", "GND" if "state_a" in name else "divider", name, rows, "PC2", "PC3",
                     *[[1000*float(r[p+"_pin_v"]) for r in rows] for p in ("pc2", "pc3")], "mV")

    # RevA.3, C-33. Separate J5 -> open J6 from J6 -> open J5 (non-adjacent).
    folder = BASE / "temperature_c33"
    hashes = {s.split()[1]:s.split()[0] for s in (folder/"SHA256SUMS").read_text().splitlines()}
    for filename in ["runs.csv", *(r["run"]+"/raw.bin" for r in csv.DictReader((folder/"runs.csv").open()))]:
        assert sha256((folder/filename).read_bytes()).hexdigest() == hashes[filename]
    for record in csv.DictReader((folder/"runs.csv").open()):
        name, pin = record["run"], record["connector"]
        path = folder/name/"raw.bin"
        raw = (line+b"\n" for line in path.read_bytes().split(b"\n")[:-1])
        rows = read_temperature(raw)[2:12]
        assert [r["seq"] for r in rows] == list(range(30,121,10))
        assert all(r["observed_blocks"] == 10 for r in rows)
        a,b = THERMAL if pin == "J5" else THERMAL[::-1]
        cols = {p:[float(r[k+"_counts"]) for r in rows] for p,k in zip(THERMAL,("pc2","pc3"))}
        assert min(cols[b]) > 4090 and max(cols[a]) < 2100
        yield result("C-33", record["ohm"]+"ohm", name, rows, a,b,cols[a],cols[b],"count")

    # C-4..7. Use archived plateau selection and low windows on each side.
    for trial, stem, display, threshold in TRIALS:
        chosen = compare(trial, stem, display, threshold, CALIBRATION)
        rows = read_capture(BASE / (stem+".log"))
        i, j = int(chosen["first_seq"])-1, int(chosen["last_seq"])
        for stage, section in (("pre", rows[i-70:i-20]), ("on", rows[i:j]), ("end", rows[-50:])):
            if stage != "on":
                assert len(section) == 50 and all(float(r[p+"_counts"]) < 10 for r in section for p in ("pa4","pb0"))
            yield result(trial, stage, stem, section, "J7","VREFINT",
                         [float(r["pa4_counts"]) for r in section],
                         [float(r["vrefint_counts"]) for r in section], "count", "J8",
                         [float(r["pb0_counts"]) for r in section])

    # C-51 had no drive command. The supply state and J8 changed together.
    for state, first, length in (("J7_ONLY",1661,80), ("BOTH_HIGH",1751,40)):
        rows, _ = blocks(BASE / CAPTURES["C-51"], first, length)
        assert all(row["state"] == state for row in rows)
        yield result("C-51", state, CAPTURES["C-51"], rows, "J8","J3",
                     [r["j8_uv"]/1000 for r in rows], [float(r["pc0_pin_v"])*1000 for r in rows],
                     "mV", "J4", [float(r["pc1_pin_v"])*1000 for r in rows])


def table(rows):
    data = StringIO()
    writer = csv.DictWriter(data, fieldnames=rows[0],lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: f"{x:.8f}" if isinstance(x,float) else x for k,x in row.items()})
    return data.getvalue()


def analyze():
    stats, reference, links, traces = [], [], [], {}
    for mode in ("OFF","ON"):
        codes, units, events, first = channels(mode)
        data, sensitivity, lines = report(mode, codes, units, events, first)
        stats.extend(data)
        reference.extend(sensitivity)
        links.extend(adjacent(mode, codes))
        traces[mode] = dict(first=first, series=lines)
    links.extend(prior_correlations())
    tests = list(perturbations())
    assert (len(stats),len(reference),len(links),len(tests)) == (14,8,56,22)
    return stats, reference, links, tests, traces


def main():
    if not __debug__:
        raise SystemExit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="regenerate only C-77 reports")
    write = parser.parse_args().write
    stats, reference, links, tests, traces = analyze()
    # Keep the HTML and CSV at the same precision across Python versions.
    def rounded(rows):
        return [{k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()} for row in rows]

    payload = dict(stats=rounded(stats), links=rounded(links), traces=traces)
    html = (HERE/"template.html").read_text().replace("__RESULTS__",json.dumps(payload,allow_nan=False,separators=(",",":")))
    outputs = {"stationary.csv":table(stats), "reference.csv":table(reference),
               "neighbors.csv":table(links), "changes.csv":table(tests), "review.html":html}
    for name, content in outputs.items():
        file = HERE/name
        if write:
            file.write_bytes(content.encode())
        assert file.read_bytes() == content.encode(), name
    print("C-77 OK: 14 channel summaries, 8 reference checks, 56 neighbor pairs, 22 comparison windows")


if __name__ == "__main__":
    main()
