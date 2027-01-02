"""Stationary C1 acquisition only. No board commands or control permission."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "encoder_odom"))
from wifi_samples import count, signed_ms


class StillWindow:
    """Require low rails, a single J7 rise and two seconds of fresh, still data."""

    def __init__(self):
        self.last_ns = self.rise_ns = self.since = None
        self.pos = self.boot = None
        self.high = self.ready = self.failed = False
        self.transition = self.transition_ns = None
        self.steps = (0, 0)

    def feed(self, row):
        if self.failed:
            raise ValueError("measurement already stopped")
        # A rejected sample must not be followed by a new attempt in this session.
        self.failed = True
        result = self._observe(row)
        self.failed = False
        return result

    def _observe(self, row):
        s, now = row["status"], row["monotonic_ns"]
        k, pair = s["k1"], s["pair41"]
        stamp = (s["boot_id"], pair["stm"], s["err"])
        if self.last_ns is None:
            if k["state"] != "BOTH_LOW":
                raise ValueError("initial voltage")
            self.boot = stamp
        elif self.boot != stamp or not 0 < now - self.last_ns < 250_000_000:
            raise ValueError("status continuity")
        self.last_ns = now
        if not (s["encoder_valid"] and s["reason"] == "ESTOP_ACTIVE" and s["state"] == "FAULT"
                and pair["state"] == "MATCH" and pair["mode"] == "TRK183" and s["stm_connected"]
                and not s["stm_stale"] and k["valid"] and 0 <= k["age_ms"] < 300
                and 0 <= k["j8_uv"] <= 60_000 and 0 <= k["j7_uv"] <= 12_800_000
                and not any(s[n] for n in ("left_pwm", "right_pwm", "vx_mmps", "w_mradps", "drop"))):
            raise ValueError("stationary interlock")

        low = k["state"] == "BOTH_LOW" and k["j7_uv"] <= 60_000
        high = k["j7_uv"] >= 10_800_000
        stable = k["state"] == "J7_ONLY" and high
        if not low and self.rise_ns is None:
            self.rise_ns = now
        if (self.high and not high) or (self.rise_ns is not None and low):
            raise ValueError("J7 fell during start")
        self.high |= high
        if not low and not stable:
            if (self.since is not None or k["state"] not in ("UNRESOLVED", "PENDING")
                    or now - self.rise_ns >= 1_000_000_000):
                raise ValueError("unstable voltage")

        pos = count(s["left_count"]), count(s["right_count"])
        speed = abs(s["left_cps"]) + abs(s["right_cps"])
        if self.pos is None:
            self.pos = pos
        if self.transition is not None:
            # A newer encoder packet may have arrived with the previous K1 observation.
            waiting = signed_ms(k["ms"], self.transition) < 0
            if now - self.transition_ns >= 250_000_000 or (low and not waiting):
                raise ValueError("motion without voltage transition")
            if not low:
                self.transition = None

        if pos != self.pos or speed:
            if low and self.transition is None:
                lead = signed_ms(s["encoder_t_ms"], k["ms"])
                if not 0 < lead <= 100:
                    raise ValueError("motion without voltage transition")
                self.transition = s["encoder_t_ms"]
                self.transition_ns = now
            # Only the switch transition can contain a brief impulse. It contributes
            # no time to the stationary window. Never re-arm after the first still sample.
            self.steps = tuple(n + abs(a - b) for n, a, b in zip(self.steps, pos, self.pos))
            if (self.since is not None or (not low and now - self.rise_ns >= 300_000_000)
                    or max(abs(s["left_cps"]), abs(s["right_cps"])) > 20 or max(self.steps) > 2):
                raise ValueError("unexpected encoder activity")
            self.pos = pos
            return False
        if stable and self.since is None:
            self.since = now
            self.first_enc, self.first_k1 = s["encoder_t_ms"], k["ms"]
        self.ready = (self.since is not None and now - self.since >= 2_000_000_000
                      and signed_ms(s["encoder_t_ms"], self.first_enc) >= 2_000
                      and signed_ms(k["ms"], self.first_k1) >= 2_000)
        return self.ready
