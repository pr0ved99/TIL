"""Reject altered evidence without a ROS graph or physical transport."""
from copy import deepcopy
import json
import unittest

from verify_approach import audit, read, static_cells


class EvidenceTest(unittest.TestCase):
    def test_invalid_arrival(self):
        name = "pursuit45-p10_2"
        data = json.loads(read(name))
        grid = static_cells()
        self.assertTrue(audit(name, data, grid)["within"])
        for path, value in [
            (("ws", 2, 2), 7),
            (("uart", 2, 1), data["uart"][2][1]+"0"),
            (("events", 2, 0), data["events"][2][0]+201_000_000),
            (("events", 2, 2, "scan"), 0),
            (("origin", "x"), 0),
            (("pwm", 1, 1), 181),
            (("pwm", -1, 1), 1),
            (("views", -1, 1, "rc"), 1),
            (("feedback", -1, 1), data["feedback"][-2][1]),
            (("after_close", 1, "owner"), 2),
            (("result", 0), 5),
            (("model", -1, 3), 1.1),
        ]:
            with self.subTest(path=path):
                altered = deepcopy(data)
                x = altered
                for key in path[:-1]:
                    x = x[key]
                x[path[-1]] = value
                with self.assertRaises(ValueError):
                    audit(name, altered, grid)


if __name__ == "__main__":
    unittest.main()
