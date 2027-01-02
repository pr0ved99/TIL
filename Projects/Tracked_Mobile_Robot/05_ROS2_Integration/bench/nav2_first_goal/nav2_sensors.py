"""Freshness of the four independent inputs to a single Nav2 goal."""
import time

# C1 and EKF use room_mapper intervals. Raw wheel and gyro use wifi_samples.HOLD_MS.
LIMIT_NS = dict(scan=300_000_000, odom=250_000_000, wheel=250_000_000, imu=250_000_000)


class Nav2Sensors:
    """Single executor. Header times and elapsed receipt times have separate clocks."""

    def __init__(self, source=time.time_ns, *, steady=time.monotonic_ns, replay_tick_ns=0):
        self.source, self.steady = source, steady
        self.replay_tick_ns = replay_tick_ns
        self.stamps, self.received = {}, {}
        self.active = False
        self.fault = None
        self.last_source = self.last_steady = 0

    def _check(self, now, tick):
        if self.fault:
            return self.fault
        if (type(now) is not int or now <= 0 or now < self.last_source
                or type(tick) is not int or tick < self.last_steady):
            return "sensor_clock"
        self.last_source, self.last_steady = now, tick
        for key, limit in LIMIT_NS.items():
            if key not in self.stamps:
                return key + "_missing"
            age = now - self.stamps[key]
            if age < -self.replay_tick_ns:
                return key + "_future"
            if age > limit or tick - self.received[key] > limit:
                return key + "_stale"

    def start(self):
        if self.active:
            raise ValueError("sensor history belongs to one goal")
        reason = self._check(self.source(), self.steady())
        if reason:
            raise ValueError(reason)
        self.active = True

    def check(self):
        self.fault = self._check(self.source(), self.steady())
        return self.fault

    def observe(self, key, stamp_ns):
        limit = LIMIT_NS[key]
        now, tick = self.source(), self.steady()
        if self.active:
            # Check the previous sample before replacing it. A late callback
            # between polls must not hide an expired interval.
            self.fault = self._check(now, tick)
            if self.fault:
                return
        if type(stamp_ns) is not int or stamp_ns <= 0 or stamp_ns > now + self.replay_tick_ns:
            if self.active:
                self.fault = key + "_invalid"
            return
        previous = self.stamps.get(key)
        if previous is not None:
            if stamp_ns <= previous:
                return  # Neither repeats nor out-of-order packets renew the receipt time.
            if self.active and stamp_ns - previous > limit:
                self.fault = key + "_gap"
                return
        self.stamps[key], self.received[key] = stamp_ns, tick
