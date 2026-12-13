"""Test the lifetimes of the pose reader and recorders without touching hardware."""
import json
import signal
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock, patch

from run_split import stop_pose, supervise


class SessionTests(unittest.TestCase):
    def test_launch_exit_zero_preserves_recorders_to_operator_stop(self):
        # ROS launch may exit with code 0 after the receiver has failed.
        with TemporaryDirectory() as temp:
            folder = Path(temp)
            procs = {k: Mock() for k in ("pose", "bag", "raw", "scan")}
            for name, proc in procs.items():
                proc.poll.return_value = 0 if name == "pose" else None
                proc.returncode = proc.poll.return_value
            times = iter([0, 4, 30, 31])

            def stop(_):
                if procs["raw"].poll.call_count == 3:
                    (folder/"STOP").touch()
            with patch("run_split.time.monotonic", side_effect=times), patch("run_split.time.sleep", side_effect=stop):
                failures = supervise(folder, procs, 180)
            self.assertEqual(failures, json.loads((folder/"failure.json").read_text()))
            self.assertEqual(set(failures), {"pose"})
            for name in ("bag", "raw", "scan"):
                self.assertEqual(procs[name].poll.call_count, 4)
                procs[name].terminate.assert_not_called()

    def test_stop_pose_only_signals_launch_and_waits(self):
        pose = Mock()
        pose.poll.return_value = None
        stop_pose(pose)
        pose.send_signal.assert_called_once_with(signal.SIGINT)
        pose.wait.assert_called_once_with(8)

    def test_stop_pose_after_exit(self):
        pose = Mock()
        pose.poll.return_value = 0
        stop_pose(pose)
        pose.send_signal.assert_not_called()
        pose.wait.assert_not_called()

    def test_deadline_without_any_failure(self):
        with TemporaryDirectory() as temp:
            proc = Mock()
            proc.poll.return_value = None
            self.assertEqual(supervise(Path(temp), {"pose":proc}, 0), {})
            self.assertFalse((Path(temp) / "failure.json").exists())


if __name__ == "__main__":
    unittest.main()
