"""PC model of the common PI target interface. No device, ROS or PWM calls."""
from dataclasses import dataclass, replace
from math import copysign, isfinite
from decimal import Decimal, ROUND_HALF_UP

from drive_session import SpeedInput
from forward_pair import scale_targets
from pair_pi import ZERO, integer_goals

VALID_MS = 200
UINT32_MAX = (1 << 32) - 1


@dataclass(frozen=True)
class Identity:
    owner: str
    esp_boot: int
    stm_boot: int
    session_id: int

    def __post_init__(self):
        ids = self.esp_boot, self.stm_boot, self.session_id
        if self.owner not in ("browser", "ros2") or not all(
                type(n) is int and 0 < n <= UINT32_MAX for n in ids):
            raise ValueError("invalid owner or session identity")


@dataclass(frozen=True)
class AxisPI:
    launch_pm: int
    cap_pm: int
    kp_milli: int
    ki_milli: int
    ff_auto: bool
    ff_pm: int


@dataclass(frozen=True)
class StartPI:
    """Fixed at BEGIN. Values describe the replay, not an authorization to drive."""
    left: AxisPI
    right: AxisPI
    boost_ms: int
    time_limit_s: int
    auto_i_limits: bool
    i_minus_pm: int
    i_plus_pm: int
    mode = "I"


@dataclass(frozen=True)
class Target:
    session: Identity
    target_seq: int
    left_cps: int
    right_cps: int
    remaining_ms: int


@dataclass(frozen=True)
class Feedback:
    session: Identity
    accepted_seq: int
    applied_seq: int
    state: str
    end_reason: str


def make_set(session, seq, stamp_ms, sent_ms, left_cps, right_cps):
    """Common SET. Only the sender compares its source timestamp and send time."""
    if not isinstance(session, Identity) or type(seq) is not int or not 0 < seq <= UINT32_MAX:
        raise ValueError("invalid SET identity or sequence")
    if any(type(n) is not int or not -32768 <= n <= 32767 for n in (left_cps, right_cps)):
        raise ValueError("expected signed int16 CPS")
    if any(type(t) is not int for t in (stamp_ms, sent_ms)) or not 0 <= stamp_ms <= sent_ms:
        raise ValueError("invalid sender clock")
    left_ms = VALID_MS - (sent_ms - stamp_ms)
    if left_ms <= 0:
        return None
    return Target(session, seq, left_cps, right_cps, left_ms)


def browser_set(session, seq, stamp_ms, sent_ms, left_cps, right_cps):
    if session.owner != "browser":
        raise ValueError("not a browser session")
    return make_set(session, seq, stamp_ms, sent_ms, left_cps, right_cps)


def ros2_set(session, seq, stamp_ms, sent_ms, twist, *, mm_per_count):
    """Six Twist components, ROOM-02 input envelope and 500 CPS replay cap."""
    # Same SI rounding and 233 mm track spacing as the archived ROOM-02
    # converter. Do not load offline plots or mutate import paths while live.
    if session.owner != "ros2" or not isfinite(mm_per_count) or mm_per_count <= 0:
        raise ValueError("invalid ROS 2 source or distance calibration")
    if (not isinstance(twist,(list,tuple)) or len(twist)!=6 or
            not all(type(x) in (int,float) and isfinite(x) for x in twist)):
        raise ValueError("invalid Twist")
    v,vy,vz,wx,wy,w = twist
    if any((vy,vz,wx,wy)) or abs(v)>.10 or abs(w)>.39:
        raise ValueError("outside ROOM-02 envelope")
    v,w = (int((Decimal(str(x))*1000).to_integral_value(rounding=ROUND_HALF_UP))
           for x in (v,w))
    delta = w*233/2000
    speeds = v-delta,v+delta
    scaled = scale_targets(*(abs(v) / mm_per_count for v in speeds))
    goals = integer_goals(tuple(copysign(v, s) for v, s in zip(scaled, speeds)))
    return make_set(session, seq, stamp_ms, sent_ms, *goals)


class Receiver:
    """Consume one owner's targets. A tick models selection at the PI input only."""

    def __init__(self, esp_boot, stm_boot, max_cps):
        self.boots = (esp_boot, stm_boot)
        self.drive = SpeedInput(expiry_ms=VALID_MS, max_cps=max_cps)
        self.session = None
        self.feedback = None
        self.selected = ZERO

    def begin(self, now, owner, config):
        """The caller supplies readiness. A closed session also needs a stop report."""
        self.poll(now)
        if self.session and self.feedback.state != "STOPPED":
            return None
        if not isinstance(config, StartPI) or type(config.time_limit_s) is not int or not (
                0 <= config.time_limit_s <= 65535):
            raise ValueError("invalid replay profile")
        identity = Identity(owner, *self.boots, self.drive.generation + 1)
        if self.drive.grant(now, owner) is None:
            return None
        self.session = identity
        self.config = config
        self.started = now
        self.applied_seq = 0
        self.selected = ZERO
        self._reply("NONE")
        return identity

    def _reply(self, state, reason="NONE"):
        self.feedback = Feedback(self.session, self.drive.seq, self.applied_seq, state, reason)
        return self.feedback

    def _close(self, reason):
        self.drive.stop(reason)
        self.selected = ZERO
        return self._reply("OUTPUT_OFF", reason)

    def poll(self, now):
        """No traffic is required for an active target to expire."""
        if not self.drive.active:
            return self.feedback
        limit_ms = self.config.time_limit_s * 1000
        try:
            self.drive.poll(now)
        except ValueError:
            self._close("FAULT")
            raise
        if limit_ms and self.started + limit_ms <= min(now, self.drive.deadline):
            return self._close("TIME_LIMIT")
        if not self.drive.active:
            return self._close("TARGET_EXPIRED")
        return self.feedback

    def receive(self, now, packet, *, transit_ms):
        self.poll(now)
        if not self.drive.active or not packet or packet.session != self.session:
            return None
        if (type(packet.remaining_ms) is not int or not 0 < packet.remaining_ms <= VALID_MS
                or type(transit_ms) is not int or not 0 <= transit_ms < packet.remaining_ms
                or type(packet.target_seq) is not int or not 0 < packet.target_seq <= UINT32_MAX):
            return None
        # Reconstruct a local time from the remaining lifetime. No remote clock subtraction.
        stamp = now - (VALID_MS - packet.remaining_ms + transit_ms)
        pair = packet.left_cps, packet.right_cps
        if not self.drive.set_cps(now, self.drive.active, packet.target_seq, stamp, *pair):
            return self._close("FAULT") if not self.drive.active else None
        self.selected = tuple(old if goal else 0 for old, goal in zip(self.selected, pair))
        if pair == ZERO:  # Drop any pending move without waiting for a PI tick.
            self.applied_seq = packet.target_seq
            return self._reply("OUTPUT_OFF")
        return self._reply("ACCEPTED")

    def tick(self, now):
        self.poll(now)
        if self.drive.active and self.drive.seq != self.applied_seq:
            self.selected = self.drive.target
            self.applied_seq = self.drive.seq
            self._reply("APPLIED")
        return self.feedback

    def end(self, now, session, reason):
        self.poll(now)
        if not self.drive.active or session != self.session:
            return None
        if reason not in ("RELEASE", "COMPLETE", "CANCEL"):
            raise ValueError("not an external END reason")
        return self._close(reason)

    def stopped(self, report):
        """An independent stop witness is required. Never infer rest from the target."""
        f = self.feedback
        if (not f or f.state != "OUTPUT_OFF" or f.end_reason == "NONE"
                or report != replace(f, state="STOPPED")):
            return False
        self.feedback = report
        return True
