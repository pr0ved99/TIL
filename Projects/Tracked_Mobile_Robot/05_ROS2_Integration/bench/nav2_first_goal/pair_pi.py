"""PC calculation for two already rolling tracks. No start logic or device I/O."""
from math import floor, isfinite

# Signed goals in CPS. Interpolate between the three speed_controller.c anchors.
BASE = {1: (66323, 68349, 70376), -1: (68228, 70531, 72833)}
MIN_CPS, MAX_CPS = 280, 320
CAP_PM = 100
SCALE = 1_000_000  # integral units per one permille
ZERO = (0, 0)


def sign(value):
    return (value > 0) - (value < 0)


def limit_pair(left, right):
    """Scale both by one factor. Preserve zero, sign and ratio before rounding."""
    if not all(isfinite(x) for x in (left, right)):
        raise ValueError("nonfinite target")
    factor = MAX_CPS / max(MAX_CPS, abs(left), abs(right))
    return left * factor, right * factor


def supported(pair):
    # Check BEFORE rounding. A small nonzero command cannot silently become rest.
    return all(x == 0 or MIN_CPS <= abs(x) <= MAX_CPS + 1e-9 for x in pair)


def integer_goals(pair):
    return tuple(sign(x) * floor(abs(x) + 0.5) for x in pair)


def base_milli(goal):
    a, b, c = BASE[sign(goal)]
    offset = abs(goal) - MIN_CPS
    if offset > 20:
        a, b, offset = b, c, offset - 20
    return a + ((b - a) * offset + 10) // 20


class PairPI:
    """One host trial. Trial (bridge.py) owns identity, cadence and command validation."""

    # Keep the original 280..320 profile for the archived replay. A different
    # profile can reuse the same command, encoder, stop and integration logic.
    accepts = staticmethod(supported)
    bias = staticmethod(base_milli)

    def __init__(self, mode="PI", expiry_ms=150):
        if mode not in ("OFF", "P", "PI"):
            raise ValueError(mode)
        self.mode = mode
        self.expiry_ms = expiry_ms
        self.now = -1
        self.stamp = self.sample = None
        self.goals = self.pm = self.integral = ZERO
        self.closed = None

    def stop(self, reason):
        if self.closed is None:
            self.closed = reason
        self.goals = self.pm = self.integral = ZERO
        return self.pm

    def poll(self, now):
        if self.closed is not None:
            return False
        if type(now) is not int or now < 0 or now < self.now:
            self.stop("clock")
        elif self.stamp is not None and now - self.stamp >= self.expiry_ms:
            self.stop("expired")
        elif self.sample is not None and now - self.sample > 120:
            self.stop("feedback_gap")
        self.now = now
        return self.closed is None

    def receive(self, now, stamp, pair):
        """Offer one fresh, scaled pair. Changing goals never advances the PI clock."""
        if not self.poll(now):
            return
        if type(stamp) is not int or stamp < 0 or not 0 <= now - stamp < self.expiry_ms or (self.stamp is not None and stamp < self.stamp):
            self.stop("stamp")
            return
        if len(pair) != 2 or not self.accepts(pair):
            self.stop("outside_band")
            return
        goals = integer_goals(pair)
        if goals == ZERO:
            self.stop("zero")
            return
        if pair[0] != pair[1] and goals[0] == goals[1]:
            self.stop("turn_resolution")
            return
        if self.stamp is not None:
            for old, new in zip(self.goals, goals):
                if new and sign(old) != sign(new):
                    self.stop("restart_required")
                    return
        self.goals, self.stamp = goals, stamp
        # A zero on one side takes effect at once, even between feedback windows.
        self.pm = tuple(p if g else 0 for p, g in zip(self.pm, goals))
        self.integral = tuple(i if g else 0 for i, g in zip(self.integral, goals))

    def update(self, now, measured, *, valid=True):
        """One joint encoder window ending now. Both outputs commit or neither does."""
        if not self.poll(now):
            return ZERO
        if self.stamp is None:
            return self.stop("no_command")
        dt = 100 if self.sample is None else now - self.sample
        if not valid or not 100 <= dt <= 120 or len(measured) != 2:
            return self.stop("sample")
        pm, accum = [0, 0], [0, 0]
        for i, (goal, speed) in enumerate(zip(self.goals, measured)):
            if type(speed) is not int or not -(2**31) <= speed < 2**31:
                return self.stop("sample")
            if goal == 0:
                if speed:
                    return self.stop("idle_moving")
                continue
            if not speed:
                return self.stop("lost_motion")
            if sign(speed) != sign(goal):
                return self.stop("direction")
            error = abs(goal) - abs(speed)
            kp = 0 if self.mode == "OFF" else 100
            p = (self.bias(goal) + kp * error) * 1000
            if p < SCALE // 2:
                return self.stop("nonpositive")
            if self.mode == "PI":
                old = self.integral[i]
                candidate = max(-10*SCALE, min(10*SCALE, old + 200 * error * dt))
                # Hold the integrator only if the error pushes further into a limit.
                outward = ((error > 0 and p + candidate >= CAP_PM * SCALE) or
                           (error < 0 and p + candidate < SCALE // 2))
                accum[i] = old if outward else candidate
            value = p + accum[i]
            if value < SCALE // 2:
                return self.stop("nonpositive")
            pm[i] = sign(goal) * min(CAP_PM, (value + SCALE // 2) // SCALE)
        self.pm, self.integral = tuple(pm), tuple(accum)
        self.sample = now
        return self.pm
