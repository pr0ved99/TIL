"""Estimate S41 age before the first DV1_RUN, using already received status."""

from ros2_local import require


# Mirror bench_web.inc: SEL67_LIMIT (150 - 40) minus one WS_PERIOD_MS.
# This can discard offers. It cannot establish that a ticket is still valid.
OFFER_MAX_AGE_MS = 110 - 50


class StartWindow:
    """One press, one boot pair. All local times here are monotonic seconds."""

    def __init__(self):
        self.offset_ms = None
        self.session = None
        self.ticket = 0
        self.offer = None
        self.origin_ms = None
        self.age_ms = None
        self.skipped = None

    def observe(self, status, received):
        # ESP uptime is sampled before delivery. The largest offset from
        # validated samples is the least delayed estimate seen so far.
        uptime = status.get("uptime_ms")
        require(type(uptime) is int and uptime >= 0, "unknown ESP clock")
        offset = uptime - round(received * 1000)
        if self.offset_ms is None or offset > self.offset_ms:
            self.offset_ms = offset

    def candidate(self, status, view):
        """Bind each WAIT to this socket, even when the ticket is zero."""
        session, ticket = view["session"], view.get("k44", 0)
        require(type(session) is int and session > 0 and self.session in (None, session),
                "start socket changed")
        self.session = session
        require(view.get("dv1") and view.get("fresh") and view.get("drive")
                and not any(view[k] for k in ("left", "right", "lc", "rc")),
                "invalid idle view")
        require(type(ticket) is int and 0 <= ticket <= 0xffffffff, "invalid start ticket")
        if not ticket:
            return False
        require(ticket > self.ticket, "repeated start ticket")
        pair = status["pair41"]
        ms, age = pair.get("ms"), pair.get("age_ms")
        require(type(ms) is int and 0 <= ms <= 0xffffffff and type(age) is int
                and 0 <= age <= status["uptime_ms"], "invalid S41 clock")
        if self.offer is not None:
            require((ms - self.offer) % (1 << 32) < (1 << 31), "S41 reversed")
        self.ticket = ticket
        self.offer = ms
        self.origin_ms = status["uptime_ms"] - age
        return True

    def usable(self, now, note):
        self.age_ms = round(now * 1000) + self.offset_ms - self.origin_ms
        if self.offer != self.skipped and self.age_ms < OFFER_MAX_AGE_MS:
            return True
        self.skipped = self.offer
        note(skipped_k44=self.ticket, s41_ms=self.offer, estimated_age_ms=self.age_ms)
        return False
