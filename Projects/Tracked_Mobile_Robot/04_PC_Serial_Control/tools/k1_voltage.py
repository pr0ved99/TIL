"""C-16: observations from RevA.3 ADC blocks. No relay or drive commands.

Inputs are the nominal source voltages from export_adc_blocks.add_pin_voltages
with U2 conducting. Thresholds are candidates for unloaded recordings only.
"""
from dataclasses import dataclass
from decimal import Decimal

# Integer microvolts preserve the six decimal places in the PC export.
LOW_ENTER = 50_000
LOW_EXIT = 60_000
HIGH_ENTER = 10_000_000
INPUT_MAX = 16_000_000
MAX_PAIR_GAP = 100_000
MAX_STEP = 100_000
PERIOD_MS = 100
TIMEOUT_MS = 300
UINT32_MAX = 0xFFFFFFFF


@dataclass(frozen=True)
class Observation:
    state: str
    reason: str = ""


def _candidate(up, down, last_state):
    # Only retain an existing observation in the hysteresis band. A different
    # observation must meet its own entry conditions on both blocks.
    both_low = LOW_EXIT if last_state == "BOTH_LOW" else LOW_ENTER
    down_low = LOW_EXIT if last_state == "J7_ONLY" else LOW_ENTER
    if max(up, down) <= both_low:
        return Observation("BOTH_LOW")
    if up >= HIGH_ENTER and down <= down_low:
        return Observation("J7_ONLY")
    if up <= LOW_ENTER and down >= HIGH_ENTER:
        return Observation("REVIEW", "j8_only")
    if min(up, down) >= HIGH_ENTER:
        if abs(up - down) > MAX_PAIR_GAP:
            return Observation("REVIEW", "pair_gap")
        return Observation("BOTH_HIGH")
    return Observation("UNRESOLVED", "intermediate")


class VoltageMonitor:
    """One instance per recording. Do not reuse an old state during a transition."""

    def __init__(self, start_ms=None):
        # A capture can begin mid-run. Only a known start time permits a
        # timeout before the first block.
        self.last_seq = None
        self.last_ms = start_ms
        self.previous = None
        self.result = Observation("PENDING", "no_block")

    def _reset(self, state, reason):
        self.previous = None
        self.result = Observation(state, reason)
        return self.result

    def _interrupt(self, reason):
        self.last_seq = self.last_ms = None
        return self._reset("STALE" if reason == "block_timeout" else "INVALID", reason)

    def poll(self, now_ms):
        """Use the board clock. A file ending by itself is not a timeout."""
        if self.last_ms is not None and ((now_ms - self.last_ms) & UINT32_MAX) >= TIMEOUT_MS:
            return self._interrupt("block_timeout")
        return self.result

    def update(self, seq, ms, up, down):
        """Accept one valid block. A discontinuity discards even the current vote."""
        if not (0 <= seq <= UINT32_MAX and 0 <= ms <= UINT32_MAX):
            return self._interrupt("counter_range")
        last_seq, last_ms = self.last_seq, self.last_ms
        self.last_seq, self.last_ms = seq, ms
        if last_ms is not None:
            delta = (ms - last_ms) & UINT32_MAX
            if delta >= 2**31:
                return self._reset("INVALID", "discontinuity")
            if delta >= TIMEOUT_MS:
                return self._reset("STALE", "block_timeout")
            if last_seq is not None:
                expected = (last_seq + 1) & UINT32_MAX
                if seq != expected or delta != PERIOD_MS:
                    return self._reset("INVALID", "discontinuity")
        if min(up, down) < 0 or max(up, down) > INPUT_MAX:
            return self._reset("OUT_OF_RANGE", "input_range")

        current = _candidate(up, down, self.result.state)
        if current.state in ("REVIEW", "UNRESOLVED"):
            return self._reset(current.state, current.reason)
        old = self.previous
        self.previous = (current.state, up, down)
        if old is None or old[0] != current.state:
            self.result = Observation("PENDING", current.state)
        elif max(abs(up - old[1]), abs(down - old[2])) > MAX_STEP:
            self.result = Observation("PENDING", "voltage_step")
        else:
            self.result = current
        return self.result

    def accept(self, row):
        """Consume one converted ADC_BLOCK. Never turn a missing voltage into zero."""
        if row["message"] != "ADC_BLOCK":
            raise ValueError("expected ADC_BLOCK")
        if row["valid"] != "1" or row["voltage_status"] != "ok":
            return self._interrupt(row.get("reason") or row.get("voltage_status") or "invalid_block")
        # Limit the replay to the measured 3.3 V board configuration.
        if not Decimal("3.20") <= Decimal(row["vdda_v"]) <= Decimal("3.40"):
            return self._interrupt("reference_range")
        return self.update(int(row["seq"]), int(row["board_ms"]),
                           int(Decimal(row["k1_upstream_nominal_v"]) * 1_000_000),
                           int(Decimal(row["k1_downstream_nominal_v"]) * 1_000_000))
