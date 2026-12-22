"""C-16 offline replay for RevA.3 board 1. Print contiguous state runs as CSV."""
import csv
import json
import sys
from itertools import groupby

from compare_common_voltage import CAL, DOWN, HERE, UP
from export_adc_blocks import add_pin_voltages, read_capture
from k1_voltage import VoltageMonitor


CAPTURES = {
    "C-10": "adc_k1_off_075320.log",
    "C-11": "adc_k1_open_080021.log",
    "C-12": "adc_k1_contact_081559.log",
    "C-14": "adc_k1_fused_off_112443.log",
    "C-15": "adc_k1_fused_113322.log",
}


def replay(path):
    rows = read_capture(path)
    cal = json.loads(CAL.read_text(encoding="utf-8"))["vrefint_cal_counts"]
    add_pin_voltages(rows, cal, k1_u2_on=True)
    monitor = VoltageMonitor()
    for row in rows:
        if row["message"] == "ADC_BLOCK":
            yield monitor.accept(row), row


def runs():
    for trial, name in CAPTURES.items():
        for obs, items in groupby(replay(HERE / name), key=lambda item: item[0]):
            rows = [row for _, row in items]
            first, last = rows[0], rows[-1]
            yield (trial, name, first.get("seq"), last.get("seq"), len(rows),
                   first.get("board_ms"), last.get("board_ms"), obs.state, obs.reason,
                   first.get(UP), first.get(DOWN), last.get(UP), last.get(DOWN))


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("trial", "source", "first_seq", "last_seq", "blocks",
                     "first_ms", "last_ms", "state", "reason", "first_j7_v",
                     "first_j8_v", "last_j7_v", "last_j8_v"))
    writer.writerows(runs())
