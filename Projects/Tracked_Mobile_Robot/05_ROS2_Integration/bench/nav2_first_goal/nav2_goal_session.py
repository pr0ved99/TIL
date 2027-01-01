"""One accepted navigation goal owns one DV1 session. No device or ROS I/O."""
from math import isfinite

from ros2_drive import Drive

ZERO = (0.,) * 6


class GoalSession:
    """Called by a single executor with one clock and one ordered transport."""

    def __init__(self, plan):
        self.drive = Drive(plan)
        self.goal = self.cause = self.pending = None
        self.returned = False
        self.abort_reason = None
        self.release_q = None

    def start(self, goal, view, now_ns):
        """Call once, after action acceptance. Never use a queued Twist to open."""
        if self.goal is not None or not goal or self.cause is not None:
            raise RuntimeError("not a new accepted goal")
        frame = self.drive.update(view, (now_ns, ZERO), now_ns)
        if not frame or not frame.startswith("BV,DV1_RUN,"):
            raise RuntimeError("start permission unavailable")
        self.goal = goal
        return frame

    def offer(self, goal, stamp_ns, values):
        """Keep only the latest sample for this goal. Zero can be followed by motion."""
        if self.goal is None or goal != self.goal or self.cause is not None:
            return False
        if (type(stamp_ns) is not int or len(values) != 6
                or not all(type(x) in (int, float) and isfinite(x) for x in values)
                or any(values[1:5]) or abs(values[0]) > .10 or abs(values[5]) > .39):
            raise ValueError("invalid goal velocity")
        if stamp_ns <= self.drive.last_stamp or (self.pending and stamp_ns < self.pending[0]):
            return False
        self.pending = (stamp_ns, tuple(values))
        return True

    def stop(self, goal, cause):
        """Latch before RELEASE, including cancellation before the action RPC."""
        if self.goal is None or goal != self.goal or self.cause is not None:
            return None
        if not cause:
            raise ValueError("missing stop cause")
        self.cause, self.pending = cause, None
        frame = self.drive.release()
        if frame:
            self.release_q = self.drive.q
        return frame

    def receive(self, view, now_ns):
        """Feed both ACKs and snapshots. Only a verified terminal view proves return."""
        if self.goal is None or self.drive.finished:
            return None
        try:
            frame = self.drive.update(view, self.pending, now_ns)
        except RuntimeError:
            # Drive only sets finished on an identified and validated stop.
            if not self.drive.finished or view.get("phase") != "LINK_ABORTED":
                raise
            frame = None
        if frame or self.drive.closing or self.drive.finished:
            self.pending = None
        if frame and frame.startswith("BV,RELEASE,"):
            self.cause = "invalid_or_expired_target"
            self.release_q = self.drive.q
        elif frame and (self.cause is not None or not frame.startswith("BV,DV1_SET,")):
            raise RuntimeError("unexpected command")
        if self.drive.closing or self.drive.finished:
            self.cause = self.cause or "controller_stop"
        if self.drive.finished:
            if view.get("phase") == "LINK_ABORTED":
                self.abort_reason = view["reason"]
                return None
            if (self.drive.last_ack != self.release_q
                    or view.get("reason") != "RELEASE" or view.get("phase") != "LINK_OK"):
                raise RuntimeError("unexpected session termination")
            self.returned = True
        return frame
