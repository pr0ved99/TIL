import gzip
from io import BytesIO
import unittest
from paired_status import Pair, Tail


def row(tick, ms, boot=5, val=4):
    return dict(
        status=dict(boot_id=boot, uptime_ms=tick, val=val),
        monotonic_ns=ms * 1_000_000,
        pc_time="original",
    )


class TestPair(unittest.TestCase):
    def setUp(self):
        self.pair = Pair()

    def feed(self, src, tick, ms, now=None, **kw):
        return self.pair.take(src, row(tick, ms, **kw), (now if now is not None else ms) * 1_000_000)

    def test_browser_cannot_start_capture_alone(self):
        self.assertIsNone(self.feed("browser", 1, 0))
        self.assertFalse(self.pair.matched)
        first = self.feed("direct", 1, 5)
        self.assertTrue(self.pair.matched)
        self.assertEqual(first["elapsed_ms"], 0)
        self.assertEqual(first["observed_on"], "direct")

    def test_late_duplicates_do_not_refresh_age(self):
        self.feed("direct", 1, 10)
        self.assertIsNone(self.feed("browser", 1, 11))
        for i in range(2, 9):
            item = self.feed("browser", i, 60 * i)
            self.assertEqual(item["elapsed_ms"], 60 * i - 10)
            self.assertEqual(item["pc_time"], "original")
        for i in range(2, 9):
            self.assertIsNone(self.feed("direct", i, 540 + i))
        self.assertEqual(self.feed("direct", 9, 560)["elapsed_ms"], 550)
        self.assertEqual(self.pair.stats["copies"], 8)

    def test_conflict(self):
        self.feed("direct", 1, 10)
        with self.assertRaisesRegex(ValueError, "Unequal"):
            self.feed("browser", 1, 11, val=7)

    def test_conflict_browser_first(self):
        self.feed("browser", 1, 10)
        with self.assertRaisesRegex(ValueError, "Unequal"):
            self.feed("direct", 1, 11, val=7)

    def test_boot_mismatch_before_pair(self):
        self.feed("browser", 1, 10)
        with self.assertRaisesRegex(ValueError, "boot"):
            self.feed("direct", 2, 11, boot=4)

    def test_restart(self):
        self.feed("direct", 1, 10)
        self.feed("browser", 1, 11)
        with self.assertRaisesRegex(ValueError, "boot"):
            self.feed("direct", 2, 60, boot=6)

    def test_clock_rollback(self):
        self.feed("direct", 1, 10)
        with self.assertRaises(ValueError):
            self.feed("direct", 2, 9)

    def test_reversed_uptime(self):
        self.feed("direct", 5, 10)
        with self.assertRaises(ValueError):
            self.feed("direct", 4, 20)

    def test_stale(self):
        with self.assertRaises(ValueError):
            self.feed("direct", 1, 10, 261)

    def test_future(self):
        with self.assertRaises(ValueError):
            self.feed("direct", 1, 10, 9)

    def test_partial_gzip_line(self):
        inp = BytesIO()
        tail = Tail(inp, True)
        raw = gzip.compress(b'{"sample":100}\n')
        inp.write(raw[:14])
        inp.seek(0)
        self.assertEqual(tail.read(), [])
        inp.write(raw[14:])
        inp.seek(14)
        self.assertEqual(tail.read(), [{"sample": 100}])
        self.assertTrue(tail.inflate.eof)
