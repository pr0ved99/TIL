"""Offline unit checks plus replay integrity checks. No ROS node is created."""
import tempfile
from pathlib import Path
from types import SimpleNamespace as NS
import unittest

import numpy as np

import room_data as data
import score_room as score


class RoomTests(unittest.TestCase):
    def test_angle_wrap_and_epoch(self):
        t0 = 1_797_000_000_000_000_000
        poses, gaps = data.interpolate(np.array([t0, t0+100]),
                                       [(0, -2, np.deg2rad(179)), (2, 0, np.deg2rad(-179))],
                                       np.array([t0+50]))
        np.testing.assert_allclose(poses[0], (1., -1., np.pi))
        self.assertEqual(gaps[0], 100)

    def test_bracket_and_gap_rules(self):
        poses = np.zeros((2, 3))
        for x, y in (([1, 2], [3]), ([1, 1], [1]), ([0, 3], [1, 1]), ([0, 100000001], [2])):
            with self.assertRaises(ValueError):
                data.interpolate(np.array(x), poses, np.array(y))

    def test_reject_old_localization(self):
        odom = NS(header=NS(frame_id="odom"), child_frame_id="base_footprint")
        old = NS(header=NS(frame_id="map"), child_frame_id="odom")
        self.assertEqual(data.sensor_only("/tf", NS(transforms=[old, odom])), [odom])
        for topic in ("/tf_static", "/cmd_vel", "/initialpose", "/amcl_pose"):
            with self.assertRaises(ValueError):
                data.sensor_only(topic, NS(transforms=[old]))

    def test_stationary_nav2_bag(self):
        with tempfile.TemporaryDirectory() as folder:
            source = data.LOG/"2026-12-14_sensor_link_24/run01/bag"
            dest = Path(folder)/"isolated"
            times, *_ = data.sensor_bag(source, dest, expected=982, include_odom=True)
            reader = data.rosbag2_py.SequentialReader()
            reader.open(data.rosbag2_py.StorageOptions(uri=str(dest), storage_id="mcap"),
                        data.rosbag2_py.ConverterOptions("", ""))
            self.assertEqual({i.name for i in reader.get_all_topics_and_types()},
                             {"/tf", "/tf_static", "/odom", "/wheel/odom", "/imu/data", "/c1_map/scan"})
            scans = []
            while reader.has_next():
                topic, raw, _ = reader.read_next()
                if topic == "/c1_map/scan":
                    scans.append(data.stamp(data.deserialize_message(raw, data.LaserScan)))
                if topic in ("/tf", "/tf_static"):
                    for tr in data.deserialize_message(raw, data.TFMessage).transforms:
                        self.assertNotIn("map", (tr.header.frame_id, tr.child_frame_id))
            np.testing.assert_array_equal(scans, times[data.SEED:])

    def test_no_current_scan_leak(self):
        poses = np.tile([1., 0, 0], (3, 1))
        transforms = np.array([[3., 4., np.pi/2], [0., 2., 0.], [100., 200., 0.]])
        fixed, prior = score.predictions(poses, np.zeros(3), transforms)
        np.testing.assert_array_equal(fixed, poses)
        np.testing.assert_allclose(prior, [[1, 0, 0], [3, 5, np.pi/2], [1, 2, 0]])

    def test_intersection_direction_and_margin(self):
        ends = np.array([[2., 0], [1.05, 0], [-2., 0], [0., 3], [2., 4], [3., -.5]])
        line = [[1., -1], [1., 1]]
        for m in [line, line[::-1]]:
            np.testing.assert_array_equal(score.beyond(np.zeros(2), ends, m),
                                          [True, False, False, False, False, True])

    def test_grid_and_orientation(self):
        for raw in (True, False):
            room = data.Room(raw=raw)
            self.assertEqual(room.grid.shape, (116, 115))
            y, x = np.argwhere(room.grid == 0)[0]
            wall = room.origin + (np.array([x, y])+.5)*.05
            self.assertAlmostEqual(room.distances(np.array([[0., 0.]]), [*wall, .3])[0], 0)
        self.assertNotEqual(data.Room().digest, data.Room(raw=True).digest)

    def test_future_data_not_in_initialization(self):
        with self.assertRaises(ValueError):
            data.initialize(None, [0]*13, [0]*13)

    def test_weighted_windows(self):
        ds = [np.array([0.]), np.array([.20]*5), np.array([.10]*5)]
        self.assertEqual(score.worst(ds, 2), 0)
        self.assertEqual(score.stats(ds)["pct"], 54.545)

    def test_comparable_window_and_yaw_wrap(self):
        poses = np.tile([0., 0., 0.], (25, 1))
        poses[[1, 9, 11, 23], 2] = -np.pi+.02
        poses[[9, 11], 0] = [.3, .15]
        idx, delta, angle = score.nearest(poses, np.array([0., 0., np.pi-.02]))
        self.assertEqual(idx, 11)
        self.assertAlmostEqual(delta, .15)
        self.assertAlmostEqual(angle, np.rad2deg(.04))
        with self.assertRaises(ValueError):
            score.nearest(poses, np.array([0., 0., np.pi/2]))

    def test_stamp_precision_and_corrupt_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"tf.csv"
            ns = 1797000000000000080
            header = "scan_ns,map_odom_x_m,map_odom_y_m,map_odom_yaw_rad,update\n"
            for t, x, update in ((ns+1, 0, 1), (ns, "nan", 1), (ns, 0, 0)):
                p.write_text(header+f"{t},{x},0,0,{update}\n")
                with self.assertRaises(ValueError):
                    score.load_tf(p, np.array([ns]))


if __name__ == "__main__":
    unittest.main()
