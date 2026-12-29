"""PC reference for signed speed targets. No transport, PWM or motor control.

All timestamps use one local monotonic clock. The caller grants control only
after a separate readiness check. A stopped target is not evidence of rest.
"""
from dataclasses import dataclass

from pair_pi import ZERO


@dataclass(frozen=True)
class Session:
    owner: str
    generation: int


class SpeedInput:
    """One writer, absolute CPS pairs, one generation per grant."""

    def __init__(self, *, expiry_ms, max_cps):
        if any(type(n) is not int or n <= 0 for n in (expiry_ms, max_cps)):
            raise ValueError("positive integer limits required")
        self.expiry_ms = expiry_ms
        self.max_cps = max_cps
        self.active = None
        self.generation = 0
        self.target = ZERO
        self.closed = None
        self.clock = 0

    def poll(self, now):
        if type(now) is not int or now < self.clock:
            self.stop("clock")
            raise ValueError("invalid monotonic clock")
        self.clock = now
        if self.active and now >= self.deadline:
            self.stop("expired")
        return self.target

    def grant(self, now, owner):
        self.poll(now)
        if self.active or not isinstance(owner, str) or not owner:
            return None
        self.generation += 1
        self.active = Session(owner, self.generation)
        self.closed = None
        self.seq = 0
        self.stamp = now
        self.deadline = now + self.expiry_ms
        return self.active

    def set_cps(self, now, session, seq, stamp, left, right):
        self.poll(now)
        if not self.active or session != self.active:
            return False
        if type(seq) is not int or seq <= self.seq:
            return False
        if type(stamp) is not int or not self.stamp <= stamp <= now:
            return False
        if now - stamp >= self.expiry_ms:
            return False
        if any(type(n) is not int or abs(n) > self.max_cps for n in (left, right)):
            self.stop("invalid_target")
            return False
        # Replacing both values also discards a pending move on SET(0, 0).
        self.target = (left, right)
        self.seq = seq
        self.stamp = stamp
        self.deadline = stamp + self.expiry_ms
        return True

    def stop(self, reason):
        """Unconditional local stop. Only an explicit new grant can reopen."""
        if self.active:
            self.closed = reason
        self.target = ZERO
        self.active = None
