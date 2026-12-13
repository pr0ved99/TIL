"""Mapping input and grid persistence checks with no hardware and no ROS graph."""
import math
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from nav_msgs.msg import OccupancyGrid
from PIL import Image
import yaml

from room_mapper import mask_chassis, save_grid
from replay_esp_frame import make_scan


class RoomTests(unittest.TestCase):
    def test_physical_mount_asymmetry(self):
        scan = make_scan([4000]*720, "c1_live_laser")
        scan.ranges[0] = scan.ranges[360] = .12
        self.assertEqual(mask_chassis(scan,.081378,0,0),1)
        self.assertTrue(math.isnan(scan.ranges[0]))
        self.assertAlmostEqual(scan.ranges[360],.12)

    def test_wrong_frame_rejected(self):
        with self.assertRaises(ValueError):
            mask_chassis(make_scan([4000]*720),.081378,0,0)

    def test_commit_revision_and_y_orientation(self):
        msg = OccupancyGrid()
        msg.header.frame_id = "map"
        msg.info.width = msg.info.height = 2
        msg.info.resolution = .05
        msg.info.origin.orientation.w = 1.
        msg.data = [100,0,0,-1]
        with TemporaryDirectory() as d:
            out = Path(d)
            a = save_grid(out,msg)
            with Image.open(out/a["image"]) as im:
                self.assertEqual(list(im.getdata()),[254,205,0,254])
            msg.data[0] = 0
            b = save_grid(out,msg)
            self.assertNotEqual(a["image"],b["image"])
            msg.data[0] = 32
            with self.assertRaises(ValueError):
                save_grid(out,msg)
            self.assertEqual(yaml.safe_load((out/"room.yaml").read_text())["image"],b["image"])
