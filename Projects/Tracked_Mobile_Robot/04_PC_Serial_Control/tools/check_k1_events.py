"""Compare STM32 K1_STATE changes against mixed ADC bench output, one boot at a time.

Consumes saved bytes only. The voltage conversion assumes RevA.3 with U2 conducting.
A match checks the stream, not relay contacts or permission to drive.
"""
import argparse
import csv
from decimal import Decimal
from pathlib import Path
import sys

from export_adc_blocks import K1_COLUMNS_BY_PIN, add_pin_voltages, parse_frame
from k1_voltage import PERIOD_MS, UINT32_MAX, VoltageMonitor


FIELDS = ("seq", "ms", "state", "reason", "j7_uv", "j8_uv")


def expected_event(adc, observation):
    def uv(pin):
        value = adc.get(K1_COLUMNS_BY_PIN[pin])
        if value is None or observation.reason == "reference_range":
            return UINT32_MAX
        return int(Decimal(value) * 1_000_000)

    return (int(adc["seq"]), int(adc["board_ms"]), observation.state,
            observation.reason or "-", uv("pa4"), uv("pb0"))


def check_capture(source, calibration):
    """Return checked changes only after the complete capture has been verified."""
    if not 1 <= calibration <= 4095:
        raise ValueError("VREFINT calibration must be in 1..4095")
    events = []
    run = 0
    previous = pending = None
    last_seq = last_ms = None
    for number, raw in enumerate(source, 1):
        if not raw.startswith((b"ADC_BLOCK", b"K1_STATE")):
            continue  # ENC, TEMP_AVG and IMU diagnostics share the VCP.
        if not raw.endswith(b"\n"):
            raise ValueError(f"line {number} truncated")
        line = raw.rstrip(b"\r\n").decode("ascii")
        if line.startswith("K1_STATE"):
            if pending is None:
                raise ValueError(f"line {number} unexpected K1_STATE")
            expected = "K1_STATE," + ",".join(f"{k}={v}" for k, v in zip(FIELDS, pending))
            if line != expected:
                raise ValueError(f"line {number} mismatch, expected {expected}, got {line}")
            events.append((run, number, *pending))
            pending = None
            continue

        try:
            row = parse_frame(line)
        except ValueError as exc:
            raise ValueError(f"line {number} {exc}") from exc
        if row["valid"] != "1":
            raise ValueError(f"line {number} ADC fault {row['reason']}")
        if pending is not None:
            raise ValueError(f"line {number} missing K1_STATE for seq={pending[0]}")
        seq, ms = int(row["seq"]), int(row["board_ms"])
        if seq > UINT32_MAX or ms > UINT32_MAX:
            raise ValueError(f"line {number} counter outside uint32")
        if seq == 1 and (last_seq is None or (last_seq > 1 and ms < last_ms)):
            run += 1
            monitor = VoltageMonitor()
            previous = None
        elif last_seq is None or seq != ((last_seq + 1) & UINT32_MAX):
            raise ValueError(f"line {number} expected a complete run from seq=1, got seq={seq}")
        elif ((ms - last_ms) & UINT32_MAX) != PERIOD_MS:
            raise ValueError(f"line {number} inconsistent board time at seq={seq}")
        last_seq, last_ms = seq, ms
        add_pin_voltages([row], calibration, k1_u2_on=True)
        current = monitor.accept(row)
        if current != previous:
            pending = expected_event(row, current)
        previous = current

    if pending is not None:
        raise ValueError(f"end of capture missing K1_STATE for seq={pending[0]}")
    if not events:
        raise ValueError("no ADC blocks and K1 events found")
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path, help="full mixed USB file, including ADC_BLOCK and K1_STATE")
    parser.add_argument("--vrefint-cal", required=True, type=int, help="board VREFINT_CAL count")
    args = parser.parse_args()
    try:
        with args.capture.open("rb") as stream:
            events = check_capture(stream, args.vrefint_cal)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("run", "source_line", *FIELDS))
    writer.writerows(events)


if __name__ == "__main__":
    main()
