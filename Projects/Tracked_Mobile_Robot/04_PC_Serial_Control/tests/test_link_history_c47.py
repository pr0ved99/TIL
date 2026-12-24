"""Cross-check the browser and PC clocks without manufacturing an ACK."""
import json
from pathlib import Path
import subprocess
import sys

import pytest

PC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PC / "tools"))
import link_history_c47 as history


def record():
    return dict(schema=47, end="aborted", phase="LINK_ABORTED", reason="released",
                boot=99, side="L", trigger="button", session=1, echoes=9,
                proof=dict(stage=3, stm=11, stop=4167, ack=50, first=100, second=200))


def report(tick, **changes):
    return dict(dict(source="STM_UART", boot_id=99, last_seq=4167, stm_t_ms=tick,
                     stm_stale=False, encoder_valid=True, state="FAULT", reason="ESTOP_ACTIVE",
                     pair41=dict(stm=11, drive=False), left_pwm=0, right_pwm=0,
                     left_cps=0, right_cps=0), **changes)


@pytest.mark.parametrize("change", [{"last_seq": 4168}, {"boot_id": 102}, {"pair41": {"stm": 22}},
                                   {"stm_stale": True}, {"source": "ESP_ONLY"}, {"stm_t_ms": 101}])
def test_no_nearest_match(change):
    r = history.compare(record(), [report(100, **change), report(200), report(200)])
    assert r["comparison"] == "partial" and r["matched_ticks"] == [200]
    assert history.compare(record(), [report(100, **change)])["comparison"] == "not_seen"


def test_no_upgrade_and_conflict():
    r = record()
    rows = [report(100), report(200), report(200, right_cps=10)]
    a = history.compare(r, rows)
    assert a["comparison"] == "conflict" and a["conflicting_ticks"] == [200]
    assert a["matched_ticks"] == [100]
    assert history.compare(dict(r, end="close"), rows)["comparison"] == "invalid_pair"
    r["proof"].update(stage=2, first=None, second=None)
    assert history.compare(r, rows)["comparison"] == "no_pair"


def test_wrap_and_bad_spacing():
    r = record()
    r["proof"].update(ack=2**32-150, first=2**32-100, second=0)
    statuses = [report(2**32-100), report(0)]
    assert history.compare(r, statuses)["comparison"] == "both_seen"
    r["proof"].update(second=1)
    assert history.compare(r, statuses)["comparison"] == "invalid_pair"


def test_cli(tmp_path):
    path = tmp_path/"TMR_C47_0.json"
    data = tmp_path/"status.jsonl"
    path.write_text(json.dumps([record()]))
    data.write_text("\n".join(json.dumps(report(t)) for t in (100, 100, 200)))
    raw = subprocess.check_output([sys.executable, "-B", history.__file__, path, data])
    result, = json.loads(raw)
    assert result["comparison"] == "both_seen" and result["matched_ticks"] == [100, 200]
