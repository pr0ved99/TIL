"""C-85. Replay powered idle, forward and idle again from the same STM32 boot."""
from collections import Counter
import csv
from itertools import pairwise
import json
from pathlib import Path
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
from sensor_quality_c74 import verify as history
from current_c71.verify import TRIALS, S
from monitor_c46 import AIR48, replay

PHASES = ("before", "drive", "after")
PINS = ("J3", "J4", "J5", "J6", "J7", "J8", "VDDA")
# All times below are relative to PWM start, not PC or ESP boot time.
LEFT, RIGHT = -5500, 11500


def load(trial, folder, side, reason):
    usb = BASE / folder / "usb"
    lines, rx = history.checked(usb)
    boundary = max(i for i, line in enumerate(lines) if line.startswith(b"ENC_SELF_TEST,"))
    raw = lines[boundary:]
    assert not any(line.startswith((b"ADCR1,", b"ADCQ1,", b"ADCF1,")) for line in raw)
    event, = (m for line in raw if (m := AIR48.fullmatch(line)))
    assert event[2] == (b"MXULF090050143" if side == "L" else b"MXURF090050167")
    assert event[7].decode() == reason and int(event[3]) == (7 if reason == "done" else 6)
    on, off, end = map(int, event.group(4, 5, 6))
    assert off - on == 5000 and end > off
    rows, _ = replay(usb)
    blocks = {r["seq"]: r for r in rows if r["boot"] == 2}
    assert sum(r["boot"] == 2 for r in rows) == len(blocks)
    # Re-parse the wire values and calibration, and check known broken lines outside our span.
    history.audit_boot(trial, 2, raw, rx[boundary:], boundary, blocks,
                       {pin: [] for pin in history.PINS})
    span = [r for r in blocks.values() if LEFT < r["ms"] - on <= RIGHT]
    assert len(span) == 170 and len({r["issues"] for r in span}) == 1
    assert all(b["seq"] == a["seq"]+1 and b["ms"] == a["ms"]+100 for a, b in pairwise(span))
    assert all(r["k1"] == "BOTH_HIGH" and r["imu"] == "OK" and
               r["lost"] == r["usb_err"] == 0 for r in span)
    assert len({(r["err"], r["irq"]) for r in span}) == 1
    status = [json.loads(s) for s in (usb / "status.jsonl").read_text().splitlines()]
    return blocks, span, status, int(event[1]), on, off, end


def windows(blocks, on, off):
    # Align all sets to complete TEMP_AVG windows. Discard windows straddling an edge.
    before = history.quiet_window(blocks, "BOTH_HIGH", 4, on)

    def whole(start, stop):
        ends = [s for s, r in blocks.items() if "temp_ms" in r and start+1000 <= r["ms"] <= stop]
        assert len(ends) == 4 and ends == list(range(ends[0], ends[0]+40, 10))
        return [blocks[s] for s in range(ends[0]-9, ends[-1]+1)]

    phases = [before, whole(on, off), whole(off+1000, off+6000)]
    for group in phases:
        assert len(group) == 40 and group[-1]["ms"] - group[0]["ms"] == 3900
        assert [i for i, r in enumerate(group) if "temp_ms" in r] == [9, 19, 29, 39]
        assert on+LEFT <= group[0]["ms"]-100 and group[-1]["ms"] <= on+RIGHT
    return phases


def link(blocks, status, base, side, on, off, phases):
    # A PC monitor row can repeat a TEL report. Count actual HTTP observations instead.
    powered = [s for s in status if s.get("left_pwm") or s.get("right_pwm")]
    assert powered, "no observed PWM"
    esp = powered[0]["boot_id"]
    assert all(s["boot_id"] == esp for s in powered), "multiple ESP boots during output"
    reports = [s for s in status if s["boot_id"] == esp and LEFT < s["stm_t_ms"]-on <= RIGHT]
    drive = [s for s in reports if on <= s["stm_t_ms"] < off]
    assert powered == drive and len(drive) >= 2
    stm = drive[0]["pair41"]["stm"]
    assert all(s["pair41"]["stm"] == stm for s in reports), "STM identity changed"
    assert stm and esp and all(s["encoder_arm_seq"] == base+1 for s in drive)
    assert len({s["err"] for s in reports}) == 1
    for s in reports:
        assert s["source"] == "STM_UART" and s["stm_connected"] and not s["stm_stale"]
        assert s["startup_state"] == "READY" and s["drop"] == 0 and s["encoder_valid"]
        assert s["pair41"]["mode"] == "AIR048" and s["pair41"]["drive"]
        k = s["k1"]
        r = blocks[k["seq"]]
        assert k["valid"] and k["ms"] == r["ms"] and k["state"] == r["k1"] == "BOTH_HIGH"
        assert all(k[p+"_uv"] == round(r[p+"_v"]*1e6) for p in ("j7", "j8"))
    moving, idle = ("left", "right") if side == "L" else ("right", "left")
    assert all(s[idle+"_pwm"] == s[idle+"_cps"] == 0 for s in reports)
    assert all(s["state"] == "ARMED" and s[moving+"_pwm"] == 90 for s in drive)
    counts = []
    for phase, group in zip(PHASES, phases, strict=True):
        observations = [s for s in reports if group[0]["ms"]-100 < s["stm_t_ms"] <= group[-1]["ms"]]
        assert observations
        counts.append(len(observations))
        if phase == "drive":
            assert all(s[moving+"_pwm"] == 90 and s[moving+"_cps"] > 0 for s in observations)
        else:
            assert all(s[moving+"_pwm"] == s[moving+"_cps"] == 0 for s in observations)
    gaps = [b["stm_t_ms"]-a["stm_t_ms"] for a, b in pairwise(drive)]
    assert all(0 < gap <= 200 for gap in gaps), "unexpected HTTP sample spacing"
    pair = Counter(s["pair41"]["state"] for s in drive)
    assert pair.keys() <= {"STALE", "CANCEL"}
    return dict(esp_boot=esp, stm_id=stm, http_17s=len(reports),
                **{p+"_http_4s": n for p, n in zip(PHASES, counts, strict=True)},
                pwm_http=len(drive), pair_stale=pair["STALE"], pair_cancel=pair["CANCEL"],
                stm_stale=sum(s["stm_stale"] for s in drive), max_tel_gap_ms=max(gaps),
                max_tel_age_ms=max(s["stm_age_ms"] for s in drive),
                max_k1_age_ms=max(s["k1"]["age_ms"] for s in drive),
                esp_err=drive[0]["err"], esp_drop=drive[0]["drop"])


def value(r, pin):
    if pin in ("J5", "J6"):
        return r[pin.lower()+"_c"] if "temp_ms" in r else None
    return round(1000*r[pin.lower()+"_v"], 6)


def analyze():
    with (BASE / "current_c71/comparison.csv").open() as f:
        previous = {(r["trial"], r["channel"]): r for r in csv.DictReader(f)}
    details, results, charts = [], [], []
    for trial, folder, side, reason in TRIALS:
        blocks, span, status, base, on, off, end = load(trial, folder, side, reason)
        phases = windows(blocks, on, off)
        info = dict(trial=trial, side=side, stop=reason, stop_dt_ms=end-off, boot=2,
                    on_ms=on, off_ms=off, base=base, **link(blocks, status, base, side, on, off, phases))
        # Validate the old comparison independently, then compare with our aligned 4 s estimates.
        full = [r for r in span if on+100 <= r["ms"] <= off]
        middle = [r for r in full if on+1100 <= r["ms"] <= off-1000]
        assert len(full) == 49 and len(middle) == 29
        bands = [(w[0]["ms"]-100-on, w[-1]["ms"]-on) for w in phases]
        signals = {}
        for pin in PINS:
            series = [value(r, pin) for r in span]
            unit = "degC" if pin in ("J5", "J6") else "mV"
            stats = []
            for label, group, (start, finish) in zip(PHASES, phases, bands, strict=True):
                values = [x for r in group if (x := value(r, pin)) is not None]
                assert len(values) == (4 if unit == "degC" else 40)
                center = mean(values)
                row = dict(trial=trial, side=side, phase=label, first_seq=group[0]["seq"],
                           last_seq=group[-1]["seq"], start_ms=start, end_ms=finish, pin=pin,
                           unit=unit, n=len(values), mean=center, sd=stdev(values),
                           low=min(values), high=max(values), peak_to_peak=max(values)-min(values),
                           max_abs=max(abs(x-center) for x in values))
                details.append(row)
                stats.append(row)
            before, during, after = stats
            change = during["mean"]-before["mean"]
            info[pin+"_delta_"+unit] = change
            info[pin+"_after_"+unit] = after["mean"]-before["mean"]
            if pin in ("J3", "J4"):
                old = previous[trial, pin]
                assert int(old["run_seq"]) == full[0]["seq"] and old["stop_reason"] == reason
                ref = mean(value(blocks[i], pin) for i in range(int(old["pre_seq"]), int(old["pre_seq"])+20))
                original = (mean(value(r, pin) for r in full)-ref)/S
                assert abs(original-float(old["delta_mA"])) < .000051
                info[pin+"_delta_mA"] = change/S
                info[pin+"_c71_mA"] = original
                info[pin+"_center_mA"] = (mean(value(r, pin) for r in middle)-before["mean"])/S
                info[pin+"_sd_ratio"] = during["sd"]/before["sd"]
                info[pin+"_center_sd_ratio"] = stdev(value(r, pin) for r in middle)/before["sd"]
            signals[pin] = {"series": series, "avg": [r["mean"] for r in stats],
                            "sd": [r["sd"] for r in stats]}
        results.append(info)
        charts.append(dict(trial=trial, side=side, stop=reason, stopDt=end-off, bands=bands,
                           t=[r["ms"]-on for r in span], signals=signals, reports=info["pwm_http"],
                           sensitivity=S, first=span[0]["seq"]))
    assert [r["trial"] for r in results] == ["C-60", "C-61", "C-63", "C-68"]
    assert len(details) == 84 and sum(r["pwm_http"] for r in results) == 134
    return details, results, charts


def main():
    if not __debug__ or sys.argv[1:] not in ([], ["--write"]):
        sys.exit("usage: python3 -B verify.py [--write]")
    details, results, charts = analyze()
    template = (HERE / "template.html").read_text()
    assert template.count("/*DATA*/[]") == 1
    html = template.replace("/*DATA*/[]", json.dumps(charts, separators=(",", ":"), allow_nan=False))
    for name, content in (("windows.csv", history.render(details)),
                          ("comparison.csv", history.render(results)), ("review.html", html)):
        path = HERE / name
        if "--write" in sys.argv:
            path.write_text(content)
        assert path.read_text() == content, name
    print(f"C-85 verified: {len(results)} runs, {len(details)} window statistics, "
          f"{sum(r['pwm_http'] for r in results)} PWM reports")


if __name__ == "__main__":
    main()
