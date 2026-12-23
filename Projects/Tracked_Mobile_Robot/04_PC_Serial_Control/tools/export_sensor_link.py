"""Offline C-39 USB export. Preserve measured channels and their STM32 time axis."""
import argparse
import csv
from pathlib import Path
import re

from export_adc_blocks import add_bench_units
from export_current_adc import read_current
from export_temperature_adc import read_temperature
from k1_voltage import UINT32_MAX, VoltageMonitor

K1 = re.compile(rb"K1,seq=(\d{1,10}),ms=(\d{1,10}),valid=1,j7_uv=(\d{1,8}),"
                rb"j8_uv=(\d{1,8}),state=([A-Z0-9_]+),reason=([A-Za-z0-9_-]+)\r\n")
CAUSES = ("tx", "reject", "ring", "irq", "line", "armerr")
KEYS = ("ms", "err", *CAUSES, "fe", "ne", "ore", "pe", "waits", "q", "lost")
DIAG = re.compile(b"LINK_ERR," + b",".join(k.encode() + rb"=(\d{1,10})" for k in KEYS) + rb"\r\n")
SENSOR = re.compile(rb"SENSOR_LINK,poll_max_ms=\d+,enc_max_ms=\d+,gyro_n=\d+,imu=[^,\r\n]+,usb_err=(\d+)\r\n")
COLUMNS = ("seq", "board_ms", "j7_uv", "j8_uv", "state", "reason",
           "pc0_pin_v", "pc1_pin_v", "pc2_counts", "pc3_counts", "observed_blocks",
           "pc2_ntc_status", "pc3_ntc_status", "pc2_bench_c", "pc3_bench_c")


def diagnostics(lines):
    """Read cause totals independently, including in logs with incomplete sensor frames."""
    rows = []
    for i, raw in enumerate(lines, 1):
        if b"LINK_ERR" not in raw:
            continue
        match = DIAG.fullmatch(raw)
        if not match:
            raise ValueError(f"line {i}: malformed LINK_ERR")
        row = dict(zip(KEYS, map(int, match.groups()), strict=True))
        if (max(row.values()) > UINT32_MAX or row["q"] > 4 or
                sum(row[k] for k in CAUSES) & UINT32_MAX != row["err"]):
            raise ValueError(f"line {i}: inconsistent LINK_ERR")
        if rows:
            delta = (row["ms"] - rows[-1]["ms"]) & UINT32_MAX
            if delta < 1000 or delta >= 2**31:
                raise ValueError(f"line {i}: diagnostics out of order")
        rows.append(row)
    if not rows:
        raise ValueError("no LINK_ERR records")
    return rows


def measurements(lines):
    """Require each CURRENT_ADC / optional TEMP_AVG group to have exactly one matching K1."""
    adc = read_current(lines)
    temp = read_temperature(lines)
    by_key = {(t["seq"], t["board_ms"]): t for t in temp}
    for pin in ("pc2", "pc3"):
        usable = [r for r in temp if r["observed_blocks"] == 10 and r[pin + "_ntc_status"] != "adc_rail"]
        add_bench_units(usable, {}, {pin: 10000})
    if adc[0]["seq"] == 1 and temp[0]["observed_blocks"] != 10:
        raise ValueError("early TEMP_AVG in a capture starting at seq=1")
    voltage = []
    status_count = 0
    for i, raw in enumerate(lines, 1):
        if b"SENSOR_LINK" in raw:
            status = SENSOR.fullmatch(raw)
            if not status or int(status[1]):
                raise ValueError(f"line {i}: USB error or malformed SENSOR_LINK")
            status_count += 1
        if b"K1," in raw:
            match = K1.fullmatch(raw)
            if not match:
                raise ValueError(f"line {i}: malformed or invalid K1")
            voltage.append((i, match))
    if not status_count or len(voltage) != len(adc):
        raise ValueError("missing SENSOR_LINK or unequal K1 and current frame counts")
    if any(d["lost"] for d in diagnostics(lines)):
        raise ValueError("USB sensor queue lost blocks")
    monitor = VoltageMonitor()
    rows = []
    for j, (a, (line, m)) in enumerate(zip(adc, voltage, strict=True)):
        seq, ms, up, down = map(int, m.groups()[:4])
        state, reason = m[5].decode(), m[6].decode()
        next_line = adc[j+1]["source_line"] if j+1 < len(adc) else len(lines)+1
        if (seq, ms) != (a["seq"], a["board_ms"]) or not a["source_line"] < line < next_line:
            raise ValueError(f"line {line}: K1 and CURRENT_ADC disagree")
        expected = monitor.update(seq, ms, up, down)
        # The initial votes and low-voltage hysteresis are unknown after late attachment.
        if up > 16000000 or down > 16000000 or (state, reason) not in ALLOWED:
            raise ValueError(f"line {line}: invalid K1 fields")
        if adc[0]["seq"] == 1 and (state, reason) != (expected.state, expected.reason or "-"):
            raise ValueError(f"line {line}: K1 voltage classification mismatch")
        t = by_key.get((seq, ms), {})
        if t.get("observed_blocks", 10) < 10:
            t = {"observed_blocks": t["observed_blocks"]}
        merged = {**a, **t, "j7_uv": up, "j8_uv": down, "state": state, "reason": reason}
        rows.append({key: merged.get(key, "") for key in COLUMNS})
    return rows


ALLOWED = ({(name, "-") for name in ("BOTH_LOW", "J7_ONLY", "BOTH_HIGH")} |
           {("PENDING", name) for name in ("BOTH_LOW", "J7_ONLY", "BOTH_HIGH", "voltage_step")} |
           {("REVIEW", "pair_gap"), ("REVIEW", "j8_only"), ("UNRESOLVED", "intermediate")})


def export(source, destination, *, diag=False):
    lines = source.read_bytes().splitlines(keepends=True)
    rows = diagnostics(lines) if diag else measurements(lines)
    with destination.open("x", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=KEYS if diag else COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--diag", action="store_true", help="Export cumulative UART error causes")
    args = parser.parse_args()
    try:
        print(len(export(args.source, args.destination, diag=args.diag)), "rows")
    except (ValueError, OSError) as error:
        parser.error(str(error))
