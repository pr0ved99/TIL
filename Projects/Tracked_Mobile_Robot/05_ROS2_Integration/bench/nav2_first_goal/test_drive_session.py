"""Exercise the common target semantics, with no ROS graph or hardware."""
import json
import unittest

from drive_session import Session, SpeedInput
from forward_pair import scale_targets
from pair_pi import ZERO, integer_goals
from replay_forward import INPUT_EXPIRY_MS, LOG, MM_PER_COUNT, ROUTES, SOURCE, read, track_targets


def receiver():
    # Reuse the ROOM-02 comparison envelope only for this offline replay.
    return SpeedInput(expiry_ms=INPUT_EXPIRY_MS, max_cps=500)


class DriveSessionTests(unittest.TestCase):
    def test_room02_both_sources(self):
        expected = read(LOG / "2026-12-18_sensor_link_103/targets.csv")
        for case, count in zip(ROUTES, (172, 84, 81), strict=True):
            with self.subTest(case=case):
                recorded = read(SOURCE / case / "targets.csv")
                self.assertEqual(len(recorded), count)
                reference = [r for r in expected if r["case"] == case]
                a, b = receiver(), receiver()
                ros, manual = a.grant(0, "ros"), b.grant(0, "manual")
                for row, ref in zip(recorded, reference, strict=True):
                    now, seq = int(row["ms"]), int(row["sample"])
                    stamp = now - int(row["age_ms"])
                    self.assertEqual((now, seq), (int(ref["ms"]), int(ref["sample"])))
                    speeds = track_targets(int(row["vx_mmps"]), int(row["w_mradps"]))
                    goals = integer_goals(scale_targets(*(x / MM_PER_COUNT for x in speeds)))
                    direct = int(ref["goal_L"]), int(ref["goal_R"])
                    self.assertTrue(a.set_cps(now, ros, seq, stamp, *goals))
                    self.assertTrue(b.set_cps(now, manual, seq, stamp, *direct))
                    self.assertEqual(a.target, b.target)
                end = json.loads((SOURCE / case / "receiver.json").read_text())
                for drive, session in ((a, ros), (b, manual)):
                    at = end["stop_ms"]
                    self.assertNotEqual(drive.poll(at), ZERO)
                    if case == "arrive":
                        self.assertEqual(end["reason"], "zero")
                        self.assertTrue(drive.set_cps(at, session, seq+1, at, 0, 0))
                        self.assertEqual(drive.poll(at), ZERO)
                        self.assertEqual(drive.active, session)
                        drive.stop("goal_finished")  # Separate synthetic lifecycle event.
                    else:
                        self.assertEqual(end["reason"], "cancel")
                        drive.stop("cancel")
                    self.assertFalse(drive.set_cps(at+1, session, seq+2, at+1, *direct))
                    self.assertEqual(drive.poll(at+1), ZERO)

    def test_cancel100_delay_at_previous_target_deadline(self):
        # Replay sample 113, then delay sample 115 without changing its source time.
        rows = read(LOG / "2026-12-18_sensor_link_103/targets.csv")
        first, following = [r for r in rows if r["case"] == "cancel100"
                            and r["sample"] in ("113", "115")]

        def target(row):
            return tuple(int(row[key]) for key in ("sample", "stamp", "goal_L", "goal_R"))

        for delay, accepted in ((0, True), (17, True), (18, False)):
            with self.subTest(delay_ms=delay):
                drive = receiver()
                session = drive.grant(int(first["stamp"]), "ros")
                self.assertTrue(drive.set_cps(int(first["ms"]), session, *target(first)))
                self.assertEqual(drive.deadline, 5750)
                received = int(following["ms"]) + delay
                self.assertEqual(drive.set_cps(received, session, *target(following)), accepted)
                if accepted:
                    self.assertEqual(drive.target, (500, 495))
                    self.assertEqual(drive.deadline, 5850)
                else:
                    self.assertEqual((drive.target, drive.closed), (ZERO, "expired"))
                    self.assertFalse(drive.set_cps(5751, session, 116, 5751, 500, 495))

    def test_zero_is_resumable_and_cancel_is_terminal(self):
        drive = receiver()
        session = drive.grant(0, "ros")
        for i, pair in enumerate(((391, 418), (492, 500), ZERO, (320, 300)), 1):
            self.assertTrue(drive.set_cps(i, session, i, i, *pair))
            self.assertEqual(drive.poll(i), pair)
        drive.stop("cancel")
        self.assertEqual(drive.target, ZERO)
        self.assertFalse(drive.set_cps(5, session, 5, 5, 320, 300))
        fresh = drive.grant(6, "ros")
        self.assertNotEqual(session, fresh)
        self.assertFalse(drive.set_cps(7, session, 6, 7, 320, 300))
        self.assertEqual(drive.target, ZERO)
        self.assertTrue(drive.set_cps(8, fresh, 1, 8, 300, 300))

    def test_no_takeover_or_renewal_from_replayed_input(self):
        drive = receiver()
        manual = drive.grant(0, "manual")
        self.assertTrue(drive.set_cps(30, manual, 2, 10, 350, -350))
        self.assertIsNone(drive.grant(40, "ros"))
        rival = Session("ros", manual.generation)
        for token, seq, stamp in ((rival, 3, 100), (manual, 2, 100), (manual, 3, 9),
                                  (manual, 3, 101)):
            self.assertFalse(drive.set_cps(100, token, seq, stamp, 300, 300))
        end = 10 + INPUT_EXPIRY_MS
        self.assertEqual(drive.poll(end-1), (350, -350))
        self.assertFalse(drive.set_cps(end, manual, 4, end, 300, 300))
        self.assertEqual((drive.target, drive.closed), (ZERO, "expired"))

    def test_silence_and_local_stop(self):
        for reason in ("expired", "link_lost", "stop"):
            drive = receiver()
            session = drive.grant(0, "ros")
            self.assertTrue(drive.set_cps(1, session, 1, 1, -300, -300))
            if reason != "expired":
                drive.stop(reason)
                self.assertEqual(drive.target, ZERO)
            self.assertEqual(drive.poll(1 + INPUT_EXPIRY_MS), ZERO)
            self.assertEqual(drive.closed, reason)
            self.assertIsNone(drive.active)

    def test_clock_regression_clears_target(self):
        drive = receiver()
        session = drive.grant(10, "manual")
        self.assertTrue(drive.set_cps(11, session, 1, 11, 300, 300))
        with self.assertRaises(ValueError):
            drive.poll(10)
        self.assertEqual((drive.target, drive.closed), (ZERO, "clock"))

    def test_bad_pair_stops_both(self):
        for bad in (501, -501, True, 0.5):
            drive = receiver()
            session = drive.grant(0, "manual")
            self.assertTrue(drive.set_cps(1, session, 1, 1, 0, -300))
            self.assertFalse(drive.set_cps(2, session, 2, 2, 300, bad))
            self.assertEqual((drive.target, drive.closed), (ZERO, "invalid_target"))
