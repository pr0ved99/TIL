"""One goal, one local simulation. This object is owned by a single executor."""
from math import isfinite

ZERO = (0.,) * 6


class OutputGate:
    """Only the accepted goal can drive. Once stopped, this instance cannot reopen."""

    def __init__(self, send):
        self._send = send
        self.state = "waiting"
        self.reason = None

    def accepted(self):
        if self.state != "waiting":
            raise RuntimeError("A new trial requires a fresh isolated command stream")
        self.state = "active"

    def stop(self, reason):
        # Latch before notifying ROS. A late callback or a failed cancel cannot reopen it.
        if self.state != "closed":
            self.state = "closed"
            self.reason = reason
        self._send(ZERO, reason)

    def receive(self, values):
        if self.state == "waiting":
            return
        if self.state == "closed":
            self._send(ZERO, "blocked")
            return
        if (len(values) != 6 or not all(map(isfinite, values)) or any(values[1:5])
                or abs(values[0]) > .100001 or abs(values[-1]) > .390001):
            self.stop("invalid")
            return
        self._send(tuple(values), "forward")

    def heartbeat(self):
        if self.state == "closed":
            self._send(ZERO, "hold")
