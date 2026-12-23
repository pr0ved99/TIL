"""C-40 design oracle. No port, GPIO, actuator or production firmware dependency."""
from dataclasses import dataclass

MASK = 0xffffffff
OFF = (0, 0)
REV = "AS1"


def elapsed(now, then):
    return (now - then) & MASK


def vector(side):
    """C-38 host fixture only. No board profile has been selected."""
    spec = f"MXU{side}F0900501"
    return spec + f"{sum(i * ord(c) for i, c in enumerate(spec, 1)) % 97:02}"


FIXTURES = {vector("L"): (90, 0), vector("R"): (0, 90)}


@dataclass(frozen=True)
class Ticket:
    esp_boot: int
    stm_boot: int
    owner: int
    trial: int
    tag: str


@dataclass(frozen=True)
class Frame:
    ticket: Ticket
    op: str
    seq: int


@dataclass(frozen=True)
class Block:
    seq: int
    ms: int
    state: str
    valid: bool

    def fault(self, now, previous):
        if not self.valid or self.state != "BOTH_HIGH":
            return "k1"
        if elapsed(now, self.ms) >= 300:
            return "adc_age"
        # Seeing the same published block on multiple polls is normal.
        if previous is not None and self != previous:
            if elapsed(self.seq, previous.seq) != 1 or elapsed(self.ms, previous.ms) != 100:
                return "adc_gap"


@dataclass(frozen=True)
class View:
    # Independent input evidence. Ages are measured by each receiver's own clock.
    echo: Ticket
    block: Block
    # A combined view assumes an ESP veto reached STM. Lost DISARM is tested by lease expiry.
    esp_mode: str = "SENSOR"
    stm_mode: str = "SENSOR"
    startup: str = "WAIT_LINK"
    air_confirmed: bool = False
    key: bool = False
    owner_age: int = 0
    tel_age: int = 0
    k1_age: int = 0
    k1_skew: int = 0
    esp_high: bool = False
    queue_age: int = 0
    ack_age: int = 0
    estop: bool = True
    disarmed: bool = True
    still: bool = False
    applied: tuple = OFF
    guard_fault: str = ""       # Existing permission, ARM, encoder and output checks
    comm_fault: bool = False    # TX fault, RX desync or new error/drop
    dma_stopped: bool = False
    pending_dma: bool = False   # Published report no longer covers the last completion
    sensor_fault: bool = False  # Invalid, missing or incomplete required acquisition
    usb_lost: bool = False      # Actual drop, not a temporarily occupied TX slot

    def esp_veto(self, ticket):
        if self.esp_mode != REV or self.stm_mode != REV or self.echo != ticket:
            return "agreement"
        if self.startup != "READY" or not self.air_confirmed or not self.key:
            return "operator"
        if not (0 <= self.owner_age < 200 and 0 <= self.tel_age < 250
                and 0 <= self.queue_age < 50 and 0 <= self.ack_age < 150):
            return "link_age"
        if not self.esp_high or not 0 <= self.k1_age < 300 or abs(self.k1_skew) >= 300:
            return "esp_k1"


class Trial:
    """Single-use state machine. The caller is responsible for a fresh boot pair and owner."""
    def __init__(self, ticket, last_trial):
        self.ticket = ticket
        self.last_trial = last_trial
        self.phase = "IDLE"
        self.output = OFF
        self.seq = self.base = 0
        self.last_block = self.last_poll = self.renewed = None
        self.first_fault = self.on = self.off = None
        self.quiet = self.echoed = False
        self.kept = False

    def abort(self, now, reason):
        if self.output != OFF:
            self.off = now
        self.output = OFF
        self.first_fault = (self.phase, now, reason)
        self.phase = "ABORT"
        return OFF

    def veto(self, now, view):
        if view.estop:
            return "estop"
        if view.guard_fault:
            return view.guard_fault
        if view.applied != self.output:
            return "output"
        if view.comm_fault or view.usb_lost:
            return "transport"
        if view.dma_stopped or view.pending_dma or view.sensor_fault:
            return "capture"
        why = view.block.fault(now, self.last_block) or view.esp_veto(self.ticket)
        if why:
            return why
        if self.last_poll is not None and elapsed(now, self.last_poll) > 20:
            return "poll"
        if self.renewed is not None and elapsed(now, self.renewed) >= 300:
            return "lease"
        if view.disarmed != (self.phase in ("IDLE", "SELECTED")):
            return "arm_state"
        if self.phase not in ("RUN", "STOP") and not view.still:
            return "moving"

    def cycle(self, now, view, frame=None, *, after_write=None):
        """One controller poll. after_write supplies independently observed post-write state."""
        if self.phase in ("ABORT", "DONE"):
            return OFF
        if frame and frame.op == "DISARM":
            return self.abort(now, "disarm")
        if self.phase == "IDLE":
            if frame is None or frame.op == "PING":
                return OFF
            t = self.ticket
            if (t.tag not in FIXTURES or not 0 <= self.last_trial < t.trial <= MASK
                    or any(not 0 < v <= MASK for v in (t.esp_boot, t.stm_boot, t.owner))):
                return self.abort(now, "scope")
        # Timers expire before an arriving frame gets any chance to refresh them.
        why = self.veto(now, view)
        if why:
            return self.abort(now, why)
        self.last_block, self.last_poll = view.block, now
        if frame and frame.op != "PING":
            if self.phase == "IDLE":
                self.base = frame.seq
            if (frame.ticket != self.ticket or not self.seq < frame.seq <= MASK
                    or not 0 < self.base <= MASK - 4095 or frame.seq >= self.base + 4095
                    or (self.seq and frame.seq != self.seq + 1)):
                return self.abort(now, "replay")
            transition = {"IDLE": ("SELECT", "SELECTED"), "SELECTED": ("ARM", "ARMED"),
                          "ARMED": ("ZERO", "ZEROED"), "ZEROED": ("START", "REST")}
            if self.phase in transition and frame.op == transition[self.phase][0]:
                self.phase = transition[self.phase][1]
                if self.phase == "REST":
                    self.since = now
            elif self.phase in ("REST", "RUN", "STOP") and frame.op == "KEEP":
                self.kept = True
            elif (self.phase == "STOP" and self.quiet and not self.echoed
                  and frame.op == "QUIET_ACK" and elapsed(now, self.since) < 400):
                self.echoed = True
                self.seq = frame.seq
                return self._stop(now, view)
            else:
                return self.abort(now, "command")
            self.seq, self.renewed = frame.seq, now

        if self.phase == "REST" and elapsed(now, self.since) >= 400:
            if not self.kept or elapsed(now, self.renewed) >= 220:
                return self.abort(now, "first_keep")
            self.phase, self.on = "RUN", now
            self.output = FIXTURES[self.ticket.tag]
            if after_write is None:
                return self.abort(now, "no_readback")
            read_ms, readback = after_write
            why = self.veto(read_ms, readback)
            if why or readback.block != view.block:
                return self.abort(read_ms, why or "adc_race")
            self.last_poll = read_ms
        elif self.phase == "RUN" and elapsed(now, self.on) >= 5000:
            self.output = OFF
            self.phase, self.off, self.since = "STOP", now, now
        elif self.phase == "STOP":
            return self._stop(now, view)
        return self.output

    def _stop(self, now, view):
        if not view.still:
            if self.quiet:
                return self.abort(now, "moved_after_quiet")
            self.since = now
        if elapsed(self.since, self.off) >= 1600:
            return self.abort(now, "coast")
        quiet_ms = elapsed(now, self.since)
        if quiet_ms >= 400:
            if not self.echoed:
                return self.abort(now, "unconfirmed")
            self.phase = "DONE"
        elif quiet_ms >= 200:
            self.quiet = True
        return OFF


def full_window(start, stop, end, width):
    """Only complete ADC windows on the unambiguous part of the STM32 clock."""
    if start is None or stop is None:
        return False
    return 0 < width <= elapsed(end, start) <= elapsed(stop, start) < (1 << 31)
