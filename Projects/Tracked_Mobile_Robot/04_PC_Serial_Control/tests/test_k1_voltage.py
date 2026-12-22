"""Offline C-16 checks. No serial devices or clocks are opened."""
import csv
from decimal import Decimal
from pathlib import Path
import subprocess
import sys

import pytest

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "assets/logs/pcb_design/2026-12-22_first_board"
sys.path.insert(0, str(DATA))
sys.path.insert(0, str(ROOT / "04_PC_Serial_Control/tools"))

from export_adc_blocks import add_pin_voltages, parse_frame
from k1_voltage import Observation, VoltageMonitor
from replay_k1_states import CAPTURES, DOWN, UP, replay


def confirmed(up=12_600_000, down=10_000):
    monitor = VoltageMonitor()
    assert monitor.update(1, 100, up, down).state == "PENDING"
    monitor.update(2, 200, up, down)
    return monitor


def test_entry_and_hysteresis_are_per_state():
    monitor = confirmed(50_000, 50_000)
    assert monitor.update(3, 300, 60_000, 60_000).state == "BOTH_LOW"
    assert monitor.update(4, 400, 60_001, 50_000).state == "UNRESOLVED"
    assert monitor.update(5, 500, 55_000, 55_000).state == "UNRESOLVED"
    for up, down in [(12_000_000, 55_000), (55_000, 12_000_000)]:
        assert confirmed(0, 0).update(3, 300, up, down).state == "UNRESOLVED"
    monitor = confirmed(10_000_000, 50_000)
    assert monitor.update(3, 300, 10_000_000, 60_000).state == "J7_ONLY"
    assert monitor.update(4, 400, 9_999_999, 10_000).state == "UNRESOLVED"


def test_disagreement_and_step_withdraw_previous_result():
    monitor = confirmed(15_900_000, 16_000_000)
    assert monitor.result.state == "BOTH_HIGH"
    assert monitor.update(3, 300, 15_899_999, 16_000_000) == Observation("REVIEW", "pair_gap")
    assert monitor.update(4, 400, 0, 12_000_000) == Observation("REVIEW", "j8_only")
    assert monitor.update(5, 500, 12_600_000, 0).state == "PENDING"
    assert monitor.update(6, 600, 12_500_000, 0).state == "J7_ONLY"
    assert monitor.update(7, 700, 12_399_999, 0) == Observation("PENDING", "voltage_step")
    assert monitor.update(8, 800, 12_399_999, 0).state == "J7_ONLY"


@pytest.mark.parametrize("seq,ms,up,down,state", [
    (2, 300, 0, 0, "INVALID"), (4, 300, 0, 0, "INVALID"),
    (1, 100, 0, 0, "INVALID"), (3, 301, 0, 0, "INVALID"),
    (3, 500, 0, 0, "STALE"), (3, 300, 0, 16_000_001, "OUT_OF_RANGE"),
    (3, 300, -1, 0, "OUT_OF_RANGE"),
])
def test_bad_block_does_not_count_towards_recovery(seq, ms, up, down, state):
    monitor = confirmed()
    assert monitor.update(seq, ms, up, down).state == state
    assert monitor.update(seq + 1, ms + 100, 0, 0).state == "PENDING"
    assert monitor.update(seq + 2, ms + 200, 0, 0).state == "BOTH_LOW"


def test_timeout_with_no_frames_and_unsigned_wrap():
    monitor = VoltageMonitor(start_ms=500)
    assert monitor.poll(799).state == "PENDING"
    assert monitor.poll(800).state == "STALE"
    assert monitor.update(2**32 - 1, 2**32 - 60, 0, 0).state == "PENDING"
    assert monitor.update(0, 40, 0, 0).state == "BOTH_LOW"
    assert monitor.poll(339).state == "BOTH_LOW"
    assert monitor.poll(340).state == "STALE"
    assert monitor.update(3, 341, 0, 0).state == "PENDING"


@pytest.mark.parametrize("frame,state,reason", [
    ("ADC_BLOCK,valid=0,reason=block_timeout", "STALE", "block_timeout"),
    ("ADC_BLOCK,valid=0,reason=missed_block", "INVALID", "missed_block"),
    ("0", "INVALID", "zero_vrefint"), ("80000", "INVALID", "reference_range"),
])
def test_invalid_converted_frames(frame, state, reason):
    if frame.isdigit():
        frame = (f"ADC_BLOCK,seq=3,ms=300,pa4_x100=0,vrefint_x100={frame},pb0_x100=0,"
                 "pc0_x100=0,pc1_x100=0,pc2_x100=0,pc3_x100=0,valid=1")
    rows = [parse_frame(frame)]
    add_pin_voltages(rows, 1508, k1_u2_on=True)
    monitor = confirmed()
    assert monitor.accept(rows[0]) == Observation(state, reason)
    assert monitor.update(4, 400, 0, 0).state == "PENDING"


@pytest.fixture(scope="module")
def saved():
    return {trial: list(replay(DATA / name)) for trial, name in CAPTURES.items()}


def test_prior_steady_windows_and_c15_transitions(saved):
    expected = {"steady": "J7_ONLY", "j7_high_before": "J7_ONLY",
                "both_high": "BOTH_HIGH", "j7_high_after": "J7_ONLY"}
    count = 0
    for trial in ("C-11", "C-12", "C-15"):
        by_seq = {int(r["seq"]): obs.state for obs, r in saved[trial]}
        with (DATA / CAPTURES[trial]).with_suffix(".csv").open() as source:
            for row in csv.DictReader(source):
                if row["window"] in expected:
                    for seq in range(int(row["first_seq"]), int(row["last_seq"]) + 1):
                        assert by_seq[seq] == expected[row["window"]], (trial, seq)
                        count += 1
    assert count == 1974
    for trial in ("C-10", "C-14"):
        assert all(obs.state == "BOTH_LOW" for obs, _ in saved[trial][1:])
    states = {int(r["seq"]): obs for obs, r in saved["C-15"]}
    for first, target in [(1266, "J7_ONLY"), (1860, "BOTH_HIGH"), (2110, "J7_ONLY")]:
        assert [states[first + i].state for i in range(3)] == ["UNRESOLVED", "PENDING", target]
    assert states[2269] == Observation("PENDING", "voltage_step")
    assert states[2270].state == "UNRESOLVED"
    assert states[3017].state == "BOTH_LOW"


def test_independent_bench_injections():
    expected = {"adc_zero_010032.log": "BOTH_LOW", "adc_j7_12v_023754.log": "J7_ONLY",
                "adc_j8_12v_021348.log": "REVIEW", "adc_common_12v6_035514.log": "BOTH_HIGH"}
    with (DATA / "k1_bench_replay.csv").open() as source:
        windows = list(csv.DictReader(source))
    assert {w["source"] for w in windows} == set(expected)
    for w in windows:
        name = w["source"]
        blocks = {int(r["seq"]): obs for obs, r in replay(DATA / name)}
        for seq in range(int(w["first_seq"]), int(w["last_seq"]) + 1):
            obs = blocks[seq]
            if seq == min(blocks):
                assert obs.state == "PENDING"
            else:
                assert obs.state == expected[name]
                if obs.state == "REVIEW":
                    assert obs.reason == "j8_only"


def rounded_ratio(numerator, denominator):
    # Nearest microvolt, ties to even, as in the existing Decimal exporter.
    q, r = divmod(numerator, denominator)
    return q + int(2 * r > denominator or (2 * r == denominator and q % 2 == 1))


def test_proposed_uint64_conversion_matches_existing_export(saved):
    assert 33 * 4095 * 727208 * 409500 < 2**64
    assert sum(map(len, saved.values())) == 11618
    for blocks in saved.values():
        for _, row in blocks:
            cal = int(row["vrefint_cal_counts"])
            ref = int(Decimal(row["vrefint_counts"]) * 100)
            assert rounded_ratio(330000000 * cal, ref) == Decimal(row["vdda_v"]) * 1_000_000
            for pin, field in [("pa4_counts", UP), ("pb0_counts", DOWN)]:
                counts = int(Decimal(row[pin]) * 100)
                value = rounded_ratio(33 * cal * 727208 * counts, 4095 * ref)
                assert value == Decimal(row[field]) * 1_000_000


def test_replay_csv_is_reproducible():
    actual = subprocess.check_output([sys.executable, "-B", str(DATA / "replay_k1_states.py")])
    assert actual == (DATA / "c16_k1_states.csv").read_bytes()
