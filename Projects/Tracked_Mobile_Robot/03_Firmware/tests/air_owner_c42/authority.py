"""C-42 PC proposal. No I/O. Binds the C-40 ticket up to the ARM handoff only."""
from dataclasses import dataclass
import re

from air_policy import FIXTURES, MASK, REV, Frame, Ticket, elapsed

SPAN = 4096
# Synthetic STM invitation. Its lifetime is a host design parameter, not a board setting.
OFFER_MS = 300


def positive(value):
    return type(value) is int and 0 < value <= MASK


@dataclass(frozen=True)
class Pair:
    esp: int
    stm: int
    mode: str
    ready: bool
    matched: bool
    age_ms: int
    tel_ms: int

    @classmethod
    def from_status(cls, row):
        peer = row.get("pair41") or {}
        return cls(row.get("boot_id"), peer.get("stm"), peer.get("mode"),
                   row.get("startup_state") == "READY",
                   peer.get("state") == "MATCH" and row.get("stm_connected") is True
                   and row.get("stm_stale") is False,
                   peer.get("age_ms"), row.get("stm_age_ms"))

    def current(self, boots):
        return (self.mode == REV and self.ready is True and self.matched is True
                and positive(self.esp) and positive(self.stm) and (self.esp, self.stm) == boots
                and type(self.age_ms) is int and 0 <= self.age_ms < 300
                and type(self.tel_ms) is int and 0 <= self.tel_ms < 250)


@dataclass(frozen=True)
class Owner:
    """Snapshot of the accepted selection. HOLD increments request, not selection."""
    session: int
    selection: int
    tag: str
    refreshed: int
    live: bool
    key: bool
    air: bool

    def current(self, now):
        return (positive(self.session) and positive(self.selection) and self.live is True
                and self.key is True and self.air is True and type(self.refreshed) is int
                and 0 <= self.refreshed <= now < self.refreshed + 200)


@dataclass(frozen=True)
class Binding:
    ticket: Ticket
    offer: int

    def encode(self, kind):
        t = self.ticket
        return (f"{kind},{REV},{t.esp_boot:08X},{t.stm_boot:08X},{t.owner:08X},"
                f"{t.trial:08X},{self.offer:08X},{t.tag}").encode("ascii")


# Bytes after line framing. Accept one canonical form only, even on echo.
MESSAGE = re.compile(rb"(SEL|ECHO),AS1," + rb"([0-9A-F]{8})," * 5 + rb"([A-Z0-9]{14})")


def decode(line, kind, allowed):
    if type(line) is not bytes:
        return None
    match = MESSAGE.fullmatch(line)
    if not match or match[1] != kind.encode("ascii"):
        return None
    esp, stm, owner, base, offer = (int(v, 16) for v in match.groups()[1:6])
    tag = match[7].decode("ascii")
    if (not all((esp, stm, owner, base, offer)) or base + SPAN - 1 > MASK
            or tag not in FIXTURES or tag not in allowed):
        return None
    return Binding(Ticket(esp, stm, owner, base, tag), offer)


class Controller:
    """STM-side invitation and replay checks. Never commands a motor."""
    def __init__(self, boots, allowed=()):
        self.boots = boots
        self.allowed = frozenset(allowed)
        self.round = self.last_seq = self.last_owner = 0
        self.issued = self.selected = self.received = None

    def invite(self, now, pair):
        if self.selected or not pair.current(self.boots) or self.round == MASK:
            self.cancel()
            return None
        self.round += 1
        self.issued = now
        return self.round

    def cancel(self):
        self.issued = self.selected = self.received = None

    def accept(self, now, pair, line):
        # Even a bad/delayed selection consumes the invitation.
        issued = self.issued
        self.cancel()
        b = decode(line, "SEL", self.allowed)
        if (issued is None or elapsed(now, issued) >= OFFER_MS or not b
                or b.offer != self.round or not pair.current(self.boots)):
            return None
        t = b.ticket
        if ((t.esp_boot, t.stm_boot) != self.boots or t.owner <= self.last_owner
                or t.trial <= self.last_seq):
            return None
        self.last_owner = t.owner
        self.last_seq = t.trial + SPAN - 1
        self.selected = b
        self.received = now
        return b.encode("ECHO")

    def take_arm(self, now, pair, frame):
        # Consume once. The C-40 interlocks still apply independently.
        selected, received = self.selected, self.received
        self.cancel()
        if not selected or not pair.current(self.boots) or elapsed(now, received) >= 300:
            return False
        t = selected.ticket
        return frame == Frame(t, "ARM", t.trial + 1)


class Operator:
    """ESP-side sequence reservation, live owner and exact echo. One attempt per session."""
    def __init__(self, boots, next_seq, allowed=()):
        self.boots = boots
        self.allowed = frozenset(allowed)
        self.next_seq = next_seq
        self.last_owner = 0
        self.binding = self.sent = self.selection = None
        self.retired = False
        self.stop_seq = self.previous = None

    def reserve(self, now, queued, pair, owner, offer):
        if self.binding or self.retired:
            self.stop()
            return None
        if (not pair.current(self.boots) or not owner.current(now)
                or owner.session <= self.last_owner or not positive(offer)
                or not 0 <= now - queued < 50 or not positive(self.next_seq)
                or self.next_seq + SPAN - 1 > MASK
                or owner.tag not in FIXTURES or owner.tag not in self.allowed):
            return None
        t = Ticket(*self.boots, owner.session, self.next_seq, owner.tag)
        self.binding = Binding(t, offer)
        self.sent = self.previous = now
        self.selection = owner.selection
        self.last_owner = owner.session
        # Consume the full block before the first transmission, including on a lost echo.
        self.next_seq += SPAN
        return self.binding.encode("SEL")

    def stop(self):
        # A stop never needs the active owner's identifiers or a valid echo.
        if self.binding:
            self.stop_seq = self.binding.ticket.trial + SPAN - 1
        self.retired = True
        self.binding = self.selection = self.sent = None
        return self.stop_seq

    def retire(self, *, stopped, key_up):
        if self.retired and stopped is True and key_up is True:
            self.retired = False
            self.stop_seq = None

    def poll(self, now, pair, owner):
        if not self.binding:
            return False
        t = self.binding.ticket
        if (now < self.previous or not pair.current(self.boots) or not owner.current(now)
                or (owner.session, owner.selection, owner.tag) != (t.owner, self.selection, t.tag)
                or (self.sent is not None and not 0 <= now - self.sent < 150)):
            self.stop()
            return False
        self.previous = now
        return True

    def confirm(self, now, pair, owner, line):
        if (not self.poll(now, pair, owner) or self.sent is None
                or decode(line, "ECHO", self.allowed) != self.binding):
            self.stop()
            return None
        self.sent = None
        t = self.binding.ticket
        return Frame(t, "ARM", t.trial + 1)
