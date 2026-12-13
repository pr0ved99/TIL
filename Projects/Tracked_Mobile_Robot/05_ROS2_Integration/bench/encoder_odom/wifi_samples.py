"""Receive-only STM_UART status decoding. No socket, serial or command output."""
from dataclasses import dataclass
import math
import re

U32 = 1 << 32
# Experiment policy for these 10 Hz inputs, not a measured end-to-end deadline.
HOLD_MS = 250


def signed_ms(current, old):
    """Signed separation for adjacent observations less than 2**31 ms apart."""
    return (current - old + U32 // 2) % U32 - U32 // 2


def uint(obj, field, bits=32):
    v = obj[field]
    if type(v) is not int or not 0 <= v < (1 << bits):
        raise ValueError(field)
    return v


def count(s):
    if not isinstance(s, str) or not re.fullmatch(r'-?[0-9]{1,19}', s):
        raise ValueError('encoder count')
    v = int(s)
    if not -(1 << 63) <= v < (1 << 63):
        raise ValueError('encoder width')
    return v


@dataclass(frozen=True)
class Sample:
    ms: int                 # unwrapped STM32 time, shared by both streams
    seq: int
    values: tuple


@dataclass(frozen=True)
class Decision:
    reason: str
    sample: Sample | None = None
    # Only a published result can contain a count increment.
    increment: tuple | None = None


class Stream:
    def __init__(self, modulus):
        self.modulus = modulus
        self.last = None
        self.baseline = None

    def hold(self, reason):
        self.baseline = None
        return Decision(reason)

    def observe(self, sample, blocked=None):
        old = self.last
        if blocked:
            self.baseline = None
        if old is not None:
            if old == sample:
                return Decision('repeat', sample)
            if sample.ms < old.ms:
                return self.hold('out_of_order')
            if sample.ms == old.ms:
                # A group of reports can share the same packet time at startup.
                self.last = sample
                self.baseline = None
                return Decision('conflict' if old.seq == sample.seq else 'same_time', sample)
        self.last = sample
        if blocked:
            return Decision(blocked, sample)

        before, self.baseline = self.baseline, sample
        if before is None:
            return Decision('baseline', sample)
        dt = sample.ms - before.ms
        if (sample.seq - before.seq) % self.modulus != 1 or not 0 < dt <= HOLD_MS:
            return Decision('discontinuity', sample)
        if self.modulus == U32:
            # TEL counts already use forward-positive signs on both tracks.
            left, right = (x - y for x, y in zip(sample.values, before.values))
            return Decision('publish', sample, (left, right, dt / 1000))
        return Decision('publish', sample)


class Receiver:
    """One ordered WebSocket stream. Give each reconnect a fresh receiver."""
    def __init__(self):
        self.boot = None
        self.pc = self.up = self.stm = None
        self.epoch = 0
        self.floor = None
        self._new_epoch()

    def _new_epoch(self):
        self.epoch += 1
        self.stm = None
        self.wheel, self.gyro = Stream(U32), Stream(256)
        self.recovering = False

    def silence(self):
        """Call on a transport timeout, even if no more messages arrive."""
        self.recovering = True
        self.wheel.hold('silence')
        self.gyro.hold('silence')

    def feed(self, pc_ms, s):
        try:
            return self._read(pc_ms, s)
        except (KeyError, ValueError, TypeError, OverflowError) as exc:
            self.silence()
            raise ValueError(f'Invalid Wi-Fi status: {exc}') from exc

    def _read(self, pc_ms, s):
        if type(pc_ms) not in (int, float) or not math.isfinite(pc_ms) or pc_ms < 0:
            raise ValueError('PC clock')
        if self.pc is not None and pc_ms < self.pc:
            raise ValueError('PC clock rollback')
        boot, up = uint(s, 'boot_id'), uint(s, 'uptime_ms', 64)
        if self.boot != boot:
            if self.boot is not None:
                self._new_epoch()
            self.boot, self.floor, self.up = boot, pc_ms - up, None
        elif up < self.up:
            raise ValueError('ESP uptime rollback without boot change')

        # Remove the unknown PC/ESP clock origin. Only *excess* delay is visible.
        self.floor = min(self.floor, pc_ms - up)
        self.lag = pc_ms - up - self.floor
        gap = pc_ms - self.pc if self.pc is not None else 0
        esp_step = up - self.up if self.up is not None else 0
        self.pc, self.up = pc_ms, up
        if (s['source'] != 'STM_UART' or s['mode'] != 'STA' or
                s['startup_state'] != 'READY' or s['stm_connected'] is not True or
                s['stm_stale'] is not False):
            self.silence()
            return Decision('link_down'), Decision('link_down')

        tick = uint(s, 'stm_t_ms')
        if self.stm is not None and signed_ms(tick, self.stm) < 0:
            # The STM can restart while ESP uptime and boot_id keep advancing.
            self._new_epoch()
        self.stm = tick if self.stm is None else self.stm + signed_ms(tick, self.stm)

        if gap > HOLD_MS or self.lag > HOLD_MS:
            self.silence()
        elif self.recovering and 0 < esp_step <= HOLD_MS and gap >= esp_step / 2:
            # A rapid catch-up burst must drain before acquiring a new baseline.
            self.recovering = False
        def block(age):
            if age + self.lag > HOLD_MS:
                return 'late'
            if self.recovering:
                return 'draining'
            return None

        if s['encoder_valid'] is True:
            behind = signed_ms(tick, uint(s, 'encoder_t_ms'))
            if behind < 0:
                raise ValueError('encoder newer than TEL')
            wheel = self.wheel.observe(
                Sample(self.stm - behind, uint(s, 'tel_count'),
                       (count(s['left_count']), count(s['right_count']))),
                block(uint(s, 'stm_age_ms', 64) + behind))
        else:
            wheel = self.wheel.hold('invalid')
        g = s['gyro']
        if g is None:
            return wheel, self.gyro.hold('missing')
        axes = tuple(g[axis + '_mrad_s'] for axis in 'xyz')
        if any(type(v) is not int or not -64000 <= v <= 63998 for v in axes):
            raise ValueError('gyro range')
        offset = signed_ms(uint(g, 'rx_ms'), tick)
        age = uint(g, 'age_ms', 64)
        # Discard a leftover pre-reset snapshot or a mismatched clock domain.
        if abs(offset) > HOLD_MS:
            return wheel, self.gyro.hold('clock_mismatch')
        gyro = self.gyro.observe(Sample(self.stm + offset, uint(g, 'seq', 8), axes),
                                 block(age))
        return wheel, gyro
