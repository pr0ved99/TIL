"""Regression inputs for the receive-only wireless bench. No hardware required."""
from collections import Counter
import csv
import gzip
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from live_odom import GYRO
from wheel_odom import PROJECT
from wifi_replay import select
from wifi_samples import Receiver, Stream, Sample, U32

SOURCE = PROJECT / "assets/logs/sensor_design/2026-12-13_sensor_link_03"


def status(ms, seq, count=0, up=None, boot=1):
    return dict(boot_id=boot, uptime_ms=ms if up is None else up, source="STM_UART",
                mode="STA", startup_state="READY", stm_connected=True, stm_stale=False,
                stm_t_ms=ms, encoder_valid=True, encoder_t_ms=ms, tel_count=seq,
                left_count=str(count), right_count=str(count), stm_age_ms=0,
                gyro=dict(rx_ms=ms, seq=seq % 256, age_ms=0, x_mrad_s=0,
                          y_mrad_s=0, z_mrad_s=-2))


def reasons(decisions):
    return tuple(x.reason for x in decisions)


class Simulated(unittest.TestCase):
    def setUp(self):
        self.r = Receiver()

    def test_wrap(self):
        self.r.feed(0, status(U32 - 40, U32 - 1, -1, up=0))
        w, g = self.r.feed(100, status(60, 0, 2, up=100))
        self.assertEqual(self.r.epoch, 1)
        self.assertEqual(w.increment, (3, 3, .1))
        self.assertEqual((g.reason, g.sample.ms), ("publish", U32 + 60))

    def test_each_controller_can_restart(self):
        self.r.feed(0, status(2000, 220, 200))
        for pc, row in [(100, status(100, 1, up=2100)), (200, status(200, 2, up=50, boot=2))]:
            self.assertEqual(reasons(self.r.feed(pc, row)), ("baseline",) * 2)
        self.assertEqual(self.r.epoch, 3)
        self.assertEqual(self.r.feed(300, status(300, 3, 2, up=150, boot=2))[0].increment,
                         (2, 2, .1))

    def test_mixed_reboot_refuses_one_timeline(self):
        with TemporaryDirectory() as folder:
            source = Path(folder) / "two.gz"
            with gzip.open(source, "wt") as out:
                for i in range(3):
                    row = status(i * 100, i, boot=1 if i < 2 else 2)
                    print(json.dumps(dict(elapsed_ms=i * 100, status=row)), file=out)
            with self.assertRaisesRegex(ValueError, "Split capture"):
                select(source, csv.writer(io.StringIO()))

    def test_orphan_gyro_after_stm_reset(self):
        self.r.feed(0, status(2000, 220))
        reset = status(100, 1, up=2100)
        reset["gyro"] = status(2000, 220)["gyro"]
        self.assertEqual(reasons(self.r.feed(100, reset)), ("baseline", "clock_mismatch"))
        self.assertEqual(reasons(self.r.feed(200, status(200, 2, up=2200))),
                         ("publish", "baseline"))

    def test_no_cross_gap_motion(self):
        self.r.feed(0, status(0, 0))
        self.assertEqual(reasons(self.r.feed(405, status(100, 1, 200))), ("late",) * 2)
        self.assertEqual(reasons(self.r.feed(406, status(200, 2, 300))), ("draining",) * 2)
        self.assertEqual(reasons(self.r.feed(407, status(300, 3, 400))), ("draining",) * 2)
        self.assertEqual(reasons(self.r.feed(500, status(400, 4, 500))), ("baseline",) * 2)
        self.assertEqual(self.r.feed(600, status(500, 5, 503))[0].increment, (3, 3, .1))

    def test_silence_link_and_null(self):
        self.r.feed(0, status(0, 0))
        self.r.silence()
        self.assertEqual(reasons(self.r.feed(100, status(100, 1))), ("baseline",) * 2)
        row = status(200, 2)
        row["gyro"] = None
        self.assertEqual(reasons(self.r.feed(200, row)), ("publish", "missing"))
        self.assertEqual(reasons(self.r.feed(300, status(300, 3))), ("publish", "baseline"))
        self.assertEqual(reasons(self.r.feed(400, dict(status(400, 4), stm_stale=True))),
                         ("link_down",) * 2)
        self.assertEqual(reasons(self.r.feed(500, status(500, 5))), ("baseline",) * 2)

    def test_independent_age_and_duplicate(self):
        self.r.feed(0, status(0, 0))
        row = status(100, 1)
        row["gyro"]["age_ms"] = 251
        self.assertEqual(reasons(self.r.feed(100, row)), ("publish", "late"))
        self.assertEqual(reasons(self.r.feed(101, row)), ("repeat",) * 2)
        self.assertEqual(reasons(self.r.feed(200, status(200, 2))), ("publish", "baseline"))

    def test_reordering_jump_and_conflict(self):
        self.r.feed(0, status(0, 0))
        self.assertEqual(reasons(self.r.feed(100, status(100, 2))), ("discontinuity",) * 2)
        self.assertEqual(reasons(self.r.feed(101, status(100, 2, 17))), ("conflict", "repeat"))
        old = status(200, 3)
        old["gyro"]["rx_ms"] = 50
        self.assertEqual(reasons(self.r.feed(200, old)), ("baseline", "out_of_order"))

    def test_reject_malformed_then_rebase(self):
        self.r.feed(0, status(0, 0))
        for change in ({"left_count": 0}, {"right_count": str(2**63)}, {"tel_count": True},
                       {"gyro": {"rx_ms": 100}}, {"encoder_t_ms": 101}):
            with self.assertRaises(ValueError):
                self.r.feed(100, dict(status(100, 1), **change))
        self.assertEqual(reasons(self.r.feed(200, status(200, 2))), ("baseline",) * 2)


class Recorded(unittest.TestCase):
    def test_usb_startup_and_wireless_time(self):
        with gzip.open(SOURCE / "usb.log.gz", "rb") as f:
            raw = f.read().splitlines()
        start = max(i for i, line in enumerate(raw) if line.startswith(b"ENC_SELF_TEST,"))
        usb = [tuple(map(int, m.groups())) for line in raw[start+1:]
               if (m := GYRO.fullmatch(line + b"\n"))]
        self.assertEqual([v[:2] for v in usb[:18]], [(55, i) for i in range(110, 128)])
        stream = Stream(256)
        self.assertEqual([stream.observe(Sample(ms, seq, tuple(v))).reason
                          for ms, seq, *v in usb[:19]], ["baseline"] + ["same_time"]*17 + ["baseline"])

        receiver = Receiver()
        wifi = []
        with gzip.open(SOURCE / "status.ndjson.gz", "rt") as f:
            for line in f:
                row = json.loads(line)
                _, g = receiver.feed(row["elapsed_ms"], row["status"])
                if g.reason != "repeat":
                    wifi.append((g.sample.ms, g.sample.seq, *g.sample.values))
        self.assertEqual(len(wifi), 352)
        self.assertEqual(wifi, [r for r in usb if wifi[0][0] <= r[0] <= wifi[-1][0]])

    def test_actual_burst(self):
        audit = io.StringIO()
        stats, selected = select(SOURCE / "status.ndjson.gz", csv.writer(audit))
        for c in stats.values():
            self.assertEqual(c, Counter(publish=346, repeat=233, late=2, draining=2, baseline=2))
        rows = list(csv.DictReader(io.StringIO(audit.getvalue())))
        burst = [r for r in rows[364:375] if r["gyro"] != "repeat"]
        self.assertEqual([int(r["gyro_ms"]) for r in burst], list(range(177730, 178331, 100)))
        self.assertEqual([r["gyro"] for r in burst],
                         ["publish", "late", "late", "draining", "draining", "baseline", "publish"])
        for name in stats:
            times = [ms for ms, key, _ in selected if key == name]
            self.assertEqual(len(set(times)), 346)
            self.assertTrue(all(a < b for a, b in zip(times, times[1:])))


if __name__ == "__main__":
    unittest.main()
