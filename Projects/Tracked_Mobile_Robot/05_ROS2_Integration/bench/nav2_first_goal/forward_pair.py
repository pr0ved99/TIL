"""Offline forward-only candidate. No serial, GPIO or ROS connections."""
from math import isfinite

from pair_pi import PairPI

# Existing forward base_milli values plus the prospective 230 CPS point
# from the #66 base fit, inside its 60..79 permille measurement interval.
ANCHORS = ((230, 61257), (280, 66323), (300, 68349), (320, 70376), (500, 90000))


def scale_targets(left, right):
    """Preserve the requested ratio. Never increase the slower side alone."""
    if not all(isfinite(v) and v >= 0 for v in (left, right)):
        raise ValueError("only finite forward targets supported")
    peak = max(left, right)
    if peak <= 500:
        return left, right
    return tuple((v / peak) * 500 for v in (left, right))


class ForwardPI(PairPI):
    """Integer goals 230..500. The first half-bin begins at 229.5 CPS."""
    def __init__(self, expiry_ms=150):
        super().__init__("PI", expiry_ms)

    @staticmethod
    def accepts(pair):
        return all(x == 0 or 229.5 <= x <= 500 for x in pair)

    @staticmethod
    def bias(goal):
        for (lo, a), (hi, b) in zip(ANCHORS, ANCHORS[1:]):
            if lo <= goal <= hi:
                return a + ((b-a)*(goal-lo) + (hi-lo)//2)//(hi-lo)
        raise ValueError(goal)
