"""Geometry, frame identity and end-to-end checks on the recorded arrival."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

import compare_route as route


class RouteTests(unittest.TestCase):
    def test_segment_projection(self):
        path = np.array([[1., 2.], [1., 2.], [3., 2.]])
        pts = np.array([[2., 1.], [4., 2.], [0., 1.], [1., 2.]])
        dist, foot = route.project(pts, path)
        np.testing.assert_allclose(dist, [1., 1., np.sqrt(2), 0.])
        np.testing.assert_allclose(foot, [[2, 2], [3, 2], [1, 2], [1, 2]])

    def test_does_not_bridge_corners(self):
        path = np.array([[0., 0.], [0., 1.], [1., 1.]])
        d, _ = route.project(np.array([[.5, .5]]*131), path)
        np.testing.assert_allclose(d, [.5]*131)

    def test_arc_interpolation_and_wrap(self):
        path = np.array([[0, 0, 179], [.02, 0, -179], [.02, .005, -179]], dtype=float)
        path[:, 2] = np.deg2rad(path[:, 2])
        s, pts = route.stations(path)
        np.testing.assert_allclose(s, [0, .01, .02, .025])
        np.testing.assert_allclose(pts[1], [.01, 0, np.pi])
        np.testing.assert_allclose(pts[-1, :2], path[-1, :2])
        self.assertAlmostEqual(route.angle_deg(pts[0, 2], pts[-1, 2]), 2)

    def test_turn_in_place_is_not_an_arc(self):
        with self.assertRaises(ValueError):
            route.stations(np.array([[0., 0., 0.], [0., 0., .5], [1., 0., 0.]]))

    def test_nearest_direction_matched_separately(self):
        obs = np.array([[0., 0., np.pi, 19, 20, 9, 10], [.1, 0., .1, 25, 27, 8, 10]])
        r = route.lookup(np.zeros(3), obs)
        self.assertEqual(r["any"]["case"], 19)
        self.assertEqual(r["aligned"]["case"], 25)
        self.assertTrue(r["aligned"]["near"])
        self.assertIsNone(route.lookup(np.zeros(3), obs[:1])["aligned"])

    def test_do_not_round_into_range(self):
        obs = np.array([[.1000001, 0., 0., 19, 20, 9, 10]])
        self.assertFalse(route.lookup(np.zeros(3), obs)["aligned"]["near"])

    def test_spans_do_not_fill_gaps(self):
        np.testing.assert_array_equal(route.spans([True, True, False, True]), [[0, 1], [3, 3]])
        self.assertEqual(route.spans([False]).shape, (0, 2))

    def test_maps_are_not_interchangeable(self):
        run = route.read(route.SOURCE/"ros/run.json")
        room = route.Room()
        route.verify_map(room, run)
        with self.assertRaises(ValueError):
            route.verify_map(room, dict(run, map_sha256=room.digest))
        with self.assertRaises(ValueError):
            route.verify_map(route.Room(raw=True), run)

    def test_archive(self):
        s, view = route.analyze()
        self.assertEqual(s["sim"]["world_rows"], 1547)
        self.assertEqual(s["sim"]["plans"], 14)
        self.assertAlmostEqual(s["sim"]["length_m"], .912183)
        self.assertEqual(s["sim"]["sim_gap_cm"], 10.466)
        self.assertEqual(s["worst19"]["nearest_scan"], 1236)
        self.assertAlmostEqual(s["worst19"]["distance_m"], 1.917534)
        self.assertAlmostEqual(s["worst19"]["plan_min_m"], 1.892395)
        self.assertEqual(s["coverage"]["aligned"]["spans_cm"], [[0, 64]])
        self.assertEqual(s["coverage"]["any"]["count"], 90)
        self.assertEqual(s["goal"]["any"]["scan"], 1752)
        self.assertEqual(s["goal"]["aligned"]["scan"], 801)
        self.assertNotEqual(s["stop"]["aligned"]["scan"], s["goal"]["aligned"]["scan"])
        self.assertEqual([c["count"] for c in s["near_scans"]], [223, 0, 479])
        self.assertIsNone(s["near_scans"][1]["pct"])
        self.assertEqual([c["beyond"] for c in s["near_scans"]], [141, 0, 0])
        self.assertEqual(s["near_scans"][0]["beyond_misses"], 141)
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            route.export(out, s, view)
            self.assertEqual(route.read(out/"summary.json"), s)
            with (out/"stations.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), 94)
            self.assertEqual(rows[-1]["location"], "goal")
            self.assertEqual(rows[-2]["location"], "world")
            html = (out/"compare.html").read_text()
            embedded = json.loads(html.split("const data=", 1)[1].split(";\n", 1)[0])
            self.assertEqual(embedded["summary"], s)
            self.assertEqual(len(embedded["records"]), s["sim"]["stations"])
