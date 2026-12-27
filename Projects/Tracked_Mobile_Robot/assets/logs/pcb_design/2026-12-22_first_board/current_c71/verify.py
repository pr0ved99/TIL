"""Compare archived J3/J4 windows without opening a serial port or querying a board."""
import csv
from hashlib import sha256
from io import BytesIO, StringIO
from itertools import groupby
from pathlib import Path
from statistics import mean, stdev
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE.parents[4] / "04_PC_Serial_Control/tools"))
from export_adc_blocks import CURRENT_SENSITIVITY_V_PER_A as S
from export_current_adc import read_current
from monitor_c46 import replay

TRIALS = [
    ("C-60", "air_after_c60", "L", "done"),
    ("C-61", "air_right_c61", "R", "reverse"),
    ("C-63", "air_right_c63", "R", "reverse"),
    ("C-68", "air_right_c68", "R", "done"),
]
CHANNELS = ("J3", "J4")


def checked(name):
    directory = ROOT / name
    for line in (directory / "SHA256SUMS").read_text().splitlines():
        digest, path = line.split()
        assert sha256((directory / path).read_bytes()).hexdigest() == digest, path
    return directory


def samples(folder):
    raw = (folder / "raw.bin").read_bytes()
    if folder.name == "current_c30":
        assert sha256(raw).hexdigest() == "51ac5e0bd896a7b357c99193f05eea407402a4bcd4a42e83768f5b222e7c2983"
    return read_current(BytesIO(raw[:raw.rindex(b"\n") + 1]))


def volts(blocks, key, first, count=100):
    window = [float(r[key]) for r in blocks if first <= r["seq"] < first + count]
    assert len(window) == count
    return mean(window)


def references():
    bare = samples(ROOT / "current_c30")
    installed = samples(checked("sensors_c36"))
    assert len(installed) == 622
    supply, _ = replay(checked("motor_supply_c51") / "usb")
    low, high, after = [list(g) for k, g in groupby(supply, lambda r: r["k1"])
                        if k in ("BOTH_LOW", "BOTH_HIGH")]
    assert (len(low), len(high), len(after)) == (1643, 53, 809)
    assert all(r[k] == 0 for r in high for k in ("left_pwm_permille", "right_pwm_permille"))
    dc = checked("current_c31")
    forward, reverse = samples(dc / "run02"), samples(dc / "run01")
    for i, channel in enumerate(CHANNELS):
        pin, field = f"pc{i}_pin_v", channel.lower() + "_v"
        usb = volts(installed, pin, 1, 622)
        before, powered = (mean(r[field] for r in g) for g in (low, high))
        expected = [(1.6565002, 1.6576215, 1.6577546, 1.6560410),
                    (1.6585208, 1.6571341, 1.6571676, 1.6550660)]
        recorded = (volts(bare, pin, 51), usb, before, powered)
        assert all(abs(v - original) < 0.000000051 for v, original in zip(recorded, expected[i]))
        print(f"{channel} C-30 / C-36 / C-51 low / high (V): "
              f"{volts(bare, pin, 51):.7f} {usb:.7f} {before:.7f} {powered:.7f} "
              f"shift {(powered-before)*1000/S:+.2f} mA")
        for data, zero, load, clamp, original in (
            (forward, 116, 1331, 0.808, (0.80348, 0.80621)),
            (reverse, 5226, 5520, 0.820, (-0.83074, -0.82174)),
        ):
            delta = (volts(data, pin, load) - volts(data, pin, zero)) / S
            assert round(delta, 5) == original[i]
            print(f"  C-31 {delta:+.5f} A, |estimate| - clamp = {(abs(delta)-clamp)*1000:+.2f} mA")
        yield usb


def windows(folder, side, reason):
    usb = checked(folder) / "usb"
    line, = (s for s in (usb / "raw.bin").read_bytes().splitlines() if s.startswith(b"AIR48,"))
    log = dict(p.split("=") for p in line.decode().split(",")[1:])
    assert log["tag"].startswith("MXU" + side + "F090") and log["reason"] == reason
    on, off = int(log["on"]), int(log["off"])
    assert off - on == 5000
    rows, _ = replay(usb)
    span = [r for r in rows if r["boot"] == 2 and on-2200 < r["ms"] <= off+3000]
    assert len(span) == 102 and len({r["issues"] for r in span}) == 1
    assert all(r["k1"] == "BOTH_HIGH" and r["usb_err"] == 0 for r in span)
    assert all(b["ms"] - a["ms"] == 100 and b["seq"] == a["seq"] + 1
               for a, b in zip(span, span[1:]))
    # Preserve the original report's pre-PWM window. Also slide it by one block.
    early = [r for r in span if r["ms"] <= on - 200]
    late = [r for r in span if on-2100 <= r["ms"] < on-100]
    run = [r for r in span if on+100 <= r["ms"] <= off]
    rest = [r for r in span if off+1000 < r["ms"]]
    assert list(map(len, (early, late, run, rest))) == [20, 20, 49, 20]
    assert all(r[k] == 0 for r in early + late + rest
               for k in ("left_pwm_permille", "right_pwm_permille", "left_cps", "right_cps"))
    return (late if folder == "air_right_c68" else early), run, rest, early, late


def comparison():
    refs = list(references())
    for trial, folder, side, reason in TRIALS:
        pre, run, post, early, late = windows(folder, side, reason)
        for channel, usb in zip(CHANNELS, refs):
            key = channel.lower() + "_v"
            v0, v1, v2, va, vb = (mean(r[key] for r in window)
                                  for window in (pre, run, post, early, late))
            yield dict(trial=trial, side=side, stop_reason=reason, channel=channel,
                       pre_seq=pre[0]["seq"], run_seq=run[0]["seq"], post_seq=post[0]["seq"],
                       pre_mV=v0*1000, run_mV=v1*1000, post_mV=v2*1000,
                       pre_sd_mV=stdev(r[key] for r in pre)*1000,
                       delta_mA=(v1-v0)*1000/S, post_minus_pre_mA=(v2-v0)*1000/S,
                       shift_100ms_mA=abs(va-vb)*1000/S,
                       using_C36_mA=(v1-usb)*1000/S, using_nominal_mA=(v1-1.65)*1000/S)


def render(rows):
    stream = StringIO()
    writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: f"{v:.4f}" if isinstance(v, float) else v for k, v in row.items()})
    return stream.getvalue()


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    if sys.argv[1:] not in ([], ["--write"]):
        sys.exit("usage: python3 -B verify.py [--write]")
    table = render(list(comparison()))
    path = HERE / "comparison.csv"
    if "--write" in sys.argv:
        path.write_text(table)
    assert table == path.read_text(), "comparison.csv differs from original USB records"
    print(table, end="")
