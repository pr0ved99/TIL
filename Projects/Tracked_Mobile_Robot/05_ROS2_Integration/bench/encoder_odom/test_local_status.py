from datetime import datetime, timezone, timedelta
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

from local_status import latest


class TestLocalStatus(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name)/"ui.jsonl"
        self.sample = dict(
            pc_time=datetime.now(timezone.utc).isoformat(), monotonic_ns=time.monotonic_ns(),
            status=dict(boot_id=9, source="STM_UART", startup_state="READY", stm_connected=True,
                        stm_stale=False, stm_age_ms=60, stm_age_limit_ms=500, state="ARMED",
                        reason="NONE", left_pwm=0, right_pwm=0, left_cps=0, right_cps=0,
                        vx_mmps=0, w_mradps=0, err=0, drop=0),
        )

    def write(self, extra=""):
        self.file.write_text((json.dumps(self.sample)+"\n")*60 + extra)

    def test_armed_zero_does_not_imply_disarmed(self):
        self.write()
        with patch("socket.socket", side_effect=AssertionError):
            self.assertEqual(latest(self.file, 9)["state"], "ARMED")

    def test_closed_and_partial_do_not_reuse_old_row(self):
        for extra in ['{"closed":true}\n', '{"sta', '{}\n']:
            self.write(extra)
            with self.assertRaises((KeyError, ValueError)):
                latest(self.file)

    def test_boot_and_telemetry(self):
        self.write()
        with self.assertRaises(ValueError):
            latest(self.file, 10)
        self.sample["status"]["stm_age_ms"] = 500
        self.write()
        with self.assertRaises(ValueError):
            latest(self.file)

    def test_both_pc_times_must_be_fresh(self):
        self.sample["pc_time"] = (datetime.now(timezone.utc)-timedelta(days=1)).isoformat()
        self.write()
        with self.assertRaises(ValueError):
            latest(self.file)
        self.sample["pc_time"] = datetime.now(timezone.utc).isoformat()
        self.sample["monotonic_ns"] -= 1_000_000_000
        self.write()
        with self.assertRaises(ValueError):
            latest(self.file)
