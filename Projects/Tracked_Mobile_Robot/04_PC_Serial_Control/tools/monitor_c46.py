"""Read-only C-46 monitor. Join USB on STM32 timestamps, keep ESP status separately dated."""
import argparse
from collections import deque
import csv
from datetime import datetime
import json
import math
from pathlib import Path
import re
from statistics import mean

from adc_quality import Reader
from export_adc_blocks import CURRENT_SENSITIVITY_V_PER_A, load_ntc_table, ntc_temperature
from export_current_adc import read_current
from export_sensor_link import ALLOWED, K1, SENSOR, diagnostics
from export_temperature_adc import FRAME as TEMP
from k1_voltage import INPUT_MAX, LOW_EXIT, PERIOD_MS, UINT32_MAX

GYRO = re.compile(rb"IMU_GYRO,rx_ms=(\d{1,10}),seq=(\d{1,3}),x_mrad_s=(-?\d{1,6}),"
                  rb"y_mrad_s=(-?\d{1,6}),z_mrad_s=(-?\d{1,6})\r\n")
AIR48 = re.compile(rb"AIR48,base=(\d{1,10}),tag=(MXULF090050143|MXURF090050167),phase=([1-7]),"
                   rb"on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),reason=([a-z_]{1,24})"
                   rb"(?:,pub=(\d{1,10}),dma=(\d{1,10}),ndtr=(\d{1,10}),sync=(\d{1,10})"
                   rb"(?:,valid=([01]),sample=(\d{1,10}),prev=(-?\d{1,20}),count=(-?\d{1,20}),"
                   rb"cps=(-?\d{1,10}),back=(\d{1,3}),bprev=(-?\d{1,20}),bcps=(-?\d{1,10}))?)?\r\n")
GROUND179 = re.compile(
    rb"GND179,base=(\d{1,10}),phase=([1-7]),on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),"
    rb"reason=([a-z_]{1,24}),updates=(\d{1,2}),first=(\d{1,3}),l=(\d{1,3}),r=(\d{1,3}),"
    rb"dl=(\d{1,4}),dr=(\d{1,4})\r\n")
GROUND180 = re.compile(
    rb"GND180,base=(\d{1,10}),phase=([1-7]),on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),"
    rb"reason=([a-z_]{1,24}),(?:step_ms=50,(?:cut=1,(?:m50=1,wait=(\d{1,3}),)?)?)?"
    rb"steps=([0-9]),l=([0-9]),r=([0-9]),dl=(-?\d{1,4}),dr=(-?\d{1,4}),"
    rb"windows=((?:\d{2}:-?\d{1,2}:-?\d{1,2}(?:/\d{2}:-?\d{1,2}:-?\d{1,2}){0,17})?)\r\n")
GROUND_FIELDS = ("base phase on off end reason updates first_ms first_l_pm first_r_pm "
                 "last_l_count last_r_count").split()
TABLE = load_ntc_table()
TEMPLATE = Path(__file__).with_name("monitor_c46.html")
BASELINE_BLOCKS = 100  # C-31 uses a 10-second no-current interval per channel and boot.
COLUMNS = ("pc_time boot seq ms k1 j7_v j8_v j3_v j4_v zero3_v zero4_v j3_delta_a j4_delta_a "
           "temp_ms j5_c j6_c imu gyro_ms gyro_seq gyro_age_ms x_dps y_dps z_dps "
           "esp_boot pair mode drive state reason tel_ms tel_age_ms left_pwm_permille right_pwm_permille "
           "left_cps right_cps left_count right_count last_seq drop err irq waits lost usb_err issues "
           "air_base air_tag air_phase air_on air_off air_end air_reason air_pub air_dma air_ndtr air_sync "
           "air_valid air_sample air_prev air_count air_cps air_back air_bprev air_bcps air_delta "
           "j5_status j6_status j5_counts j6_counts").split() + ["gd_" + field for field in GROUND_FIELDS] + [
    "gd_step_ms", "gd_steps", "gd_hit_l_pm", "gd_hit_r_pm", "gd_windows", "gd_outcome",
    "gd_cut_on_hit", "gd_max_wait_ms", "gd_last_pm", "gd_last_l_pm", "gd_last_r_pm"]


def elapsed(now, old):
    return (now - old) & UINT32_MAX


def track183(raw):
    """Signed final output and net encoder deltas, scoped by the command base."""
    ros_ground = b",src=R," in raw
    # Older terminal records and all bench runs keep their original limits.
    counts = (rb"src=R,dl=(-?\d{1,10}),dr=(-?\d{1,10})\r\n" if ros_ground
              else rb"dl=(-?\d{1,4}),dr=(-?\d{1,4})\r\n")
    m = re.fullmatch(
        rb"TRK183,base=(\d{1,10}),phase=([1-5]),on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),"
        rb"reason=([a-z_]{1,24}),changes=(\d{1,5}),l=(-?\d{1,3}),r=(-?\d{1,3})," + counts, raw)
    require(m, "TRK183 format")
    base, phase, on, off, end, why, changes, lpm, rpm, dl, dr = (
        v.decode() if i == 5 else int(v) for i, v in enumerate(m.groups()))
    require(0 < base <= UINT32_MAX - 4095 and max(on, off, end) <= UINT32_MAX and
            max(abs(lpm), abs(rpm)) <= 900 and max(abs(dl), abs(dr)) < (2**31 if ros_ground else 2100),
            "TRK183 range")
    if phase == 5:
        require(off == end and (lpm or rpm), "TRK183 output")
    else:
        require(not any((changes, lpm, rpm, on, off, dl, dr)), "TRK183 before PWM")
    return dict(gd_base=base, gd_phase=phase, gd_on=on, gd_off=off, gd_end=end,
                gd_reason=why, gd_updates=changes, gd_last_l_pm=lpm, gd_last_r_pm=rpm,
                gd_last_l_count=dl, gd_last_r_count=dr, gd_outcome="track183")


def manual181(raw):
    """USB summary only. A cancel does not prove a physical stop."""
    m = re.fullmatch(
        rb"(?:MAN181|AIR182),base=(\d{1,10}),phase=([1-5]),on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),"
        rb"reason=([a-z_]{1,24}),changes=(\d{1,4}),last_pm=(\d{1,3}),"
        rb"dl=(-?\d{1,4}),dr=(-?\d{1,4})\r\n", raw)
    require(m, "manual format")
    reverse = raw.startswith(b"AIR182,")
    base, phase, on, off, end, why, changes, pm, left, right = m.groups()
    base, phase, on, off, end, changes, pm, left, right = map(
        int, (base, phase, on, off, end, changes, pm, left, right))
    require(0 < base <= UINT32_MAX - 4095 and max(on, off, end) <= UINT32_MAX and
            why != b"done" and changes <= 4090 and max(abs(left), abs(right)) < 2100,
            "manual range")
    if reverse:
        require(left == 0, "AIR182 idle track")
    if phase == 5:
        require(off == end and 120 <= pm <= 200 and pm % 10 == 0 and
                changes >= (pm - 120) // 10 and (changes - pm // 10) % 2 == 0,
                "manual output")
    else:
        require(not any((changes, pm, on, off, left, right)), "manual before PWM")
    return dict(gd_base=base, gd_phase=phase, gd_on=on, gd_off=off, gd_end=end,
                gd_reason=why.decode(), gd_updates=changes, gd_last_pm=pm,
                gd_last_l_count=left, gd_last_r_count=right, gd_outcome="air_reverse" if reverse else "manual")


def fixed181(raw):
    """Recheck the actual elapsed sample times, including the last short interval."""
    m = re.fullmatch(
        rb"GND181,base=(\d{1,10}),phase=([1-7]),on=(\d{1,10}),off=(\d{1,10}),end=(\d{1,10}),"
        rb"reason=([a-z_]{1,24}),dl=(-?\d{1,4}),dr=(-?\d{1,4}),"
        rb"windows=((?:\d{1,3}:-?\d{1,4}:-?\d{1,4}(?:/\d{1,3}:-?\d{1,4}:-?\d{1,4}){0,4})?)\r\n", raw)
    require(m, "GND181 format")
    base, phase, on, off, end, why, dl, dr, trace = m.groups()
    base, phase, on, off, end, dl, dr = map(int, (base, phase, on, off, end, dl, dr))
    require(base and max(base, on, off, end) <= UINT32_MAX and
            max(abs(dl), abs(dr)) < 2100, "GND181 range")
    rows = [list(map(int, w.split(b":"))) for w in trace.split(b"/") if w]
    total = elapsed(off, on)
    if why == b"done":
        require(phase == 7 and 500 <= total <= 520 and len(rows) == 5 and
                400 <= elapsed(end, off) < 3000 and abs(dl - dr) < 100, "GND181 stop")
    prev = l = r = 0
    for n, (ms, a, b) in enumerate(rows, 1):
        dt = ms - prev
        require(phase >= 5 and 60 <= dt <= 140 and abs(ms - n * 100) <= 20 and
                ms <= total and max(abs(a), abs(b)) < 4200, "GND181 interval")
        l, r, prev = l + a, r + b, ms
        require(max(abs(l), abs(r)) < 2100 and abs(l - r) < 100, "GND181 travel")
        if why == b"done" or n < len(rows):
            require(all(50 * dt <= x * 1000 < 1000 * dt for x in (a, b)), "GND181 speed")
    return dict(gd_base=base, gd_phase=phase, gd_on=on, gd_off=off, gd_end=end,
                gd_reason=why.decode(), gd_last_l_count=dl, gd_last_r_count=dr,
                gd_step_ms=100, gd_steps=len(rows), gd_windows=trace.decode(),
                gd_outcome="sustained" if why == b"done" else "fixed_abort")



def ramp180(raw):
    """Replay both half-windows. A completed stop can also be an exhausted ramp."""
    m = GROUND180.fullmatch(raw)
    require(m, "GND180 format")
    base, phase, on, off, end, why, wait, steps, left, right, dl, dr, trace = m.groups()
    base, phase, on, off, end, steps, left, right, dl, dr = map(
        int, (base, phase, on, off, end, steps, left, right, dl, dr))
    why, trace = why.decode(), trace.decode()
    signed = wait is not None
    if signed:
        wait = int(wait)
        require(wait < 500 and (steps >= 2 or not wait), "M50 update delay")
    else:
        require(b"-" not in raw, "unsigned GND180 counts")
    # The original 15% guide omitted the step length. Never infer it from a hit.
    half, minimum, levels = (25, 5, 9) if b",step_ms=50," in raw else (60, 10, 4)
    cut_on_hit = b",cut=1," in raw
    rows = [tuple(map(int, w.split(":"))) for w in trace.split("/") if w]
    require(0 < base <= UINT32_MAX - 4095 and max(on, off, end) <= UINT32_MAX and
            max(abs(dl), abs(dr)) < 2100 and max(left, right) <= steps <= levels and
            max(0, 2 * (steps - 1)) <= len(rows) <= 2 * steps, "GND180 range")
    for dt, l, r in rows:
        require(half <= dt <= half + 20 and max(abs(l), abs(r)) < dt, "GND180 window")
    outcome = "aborted"
    if why == "done":
        duration = elapsed(off, on)
        require(phase == 7 and steps and len(rows) == 2 * steps and
                sum(row[0] for row in rows) <= duration <= 500 and
                400 <= elapsed(end, off) < 3000 and abs(dl - dr) < 100, "GND180 done")
        hits = [0, 0]
        for step in range(1, steps + 1):
            for i in range(2):
                # Z50 still logs the unpowered side's coast. It cannot
                # earn another hit or be required to maintain motion.
                if cut_on_hit and hits[i]:
                    continue
                moving = all(row[i+1] * half >= minimum * row[0] for row in rows[2*step-2:2*step])
                require(not hits[i] or moving, "GND180 lost motion")
                if moving and not hits[i]:
                    hits[i] = step
            require(not all(hits) or step == steps, "GND180 extra step")
        require(hits == [left, right] and (all(hits) or steps == levels), "GND180 hits")
        if signed:
            # Intervals between steps and travel after PWM zero are not in windows.
            require(sum(row[0] for row in rows) + wait <= duration, "M50 elapsed")
        else:
            require(all(sum(w[i] for w in rows) <= count + 4 for i, count in ((1, dl), (2, dr))),
                    "GND180 counts")
        outcome = "found" if all(hits) else "limit"
    return dict(gd_base=base, gd_phase=phase, gd_on=on, gd_off=off, gd_end=end, gd_reason=why,
                gd_step_ms=2 * half, gd_steps=steps, gd_hit_l_pm=110 + 10 * left if left else 0,
                gd_hit_r_pm=110 + 10 * right if right else 0, gd_last_l_count=dl,
                gd_last_r_count=dr, gd_windows=trace, gd_outcome=outcome, gd_cut_on_hit=cut_on_hit,
                gd_max_wait_ms=wait)


def require(ok, name):
    if not ok:
        raise ValueError(name)


def pc_ms(stamp):
    return round(datetime.fromisoformat(stamp).timestamp() * 1000)


def add_temperatures(row, means):
    """Keep both ADC means even when only one (or neither) converts to °C."""
    row["temp_ms"] = row["ms"]
    for channel, raw in zip(("j5", "j6"), means, strict=True):
        counts = raw / 100
        row[channel + "_counts"] = counts
        if raw in (0, 409500):
            row[channel + "_status"] = "adc_rail"
            continue
        celsius = ntc_temperature(counts, 10000, TABLE)
        if celsius is None:
            row[channel + "_status"] = "outside_rt_table"
        else:
            row[channel + "_status"] = "ok"
            row[channel + "_c"] = round(celsius, 4)


class Monitor:
    """One input stream. A malformed group never reuses values from a previous block."""
    def __init__(self, isolated=False, adc=None):
        self.isolated = isolated
        self.adc = adc
        self.boot = 0
        self.gyro_records = []
        self.issues = 0
        self.problem = ""
        self.reset()

    def reset(self):
        self.boot += 1
        self.previous = self.pending = self.temp = self.diag = self.sensor = None
        self.latest_k1 = self.current_age = None
        self.gyros = deque(maxlen=4)
        self.web = self.zero = self.esp_boot = self.air_end = self.ground_end = None
        self.known = deque(maxlen=12)
        self.reference = []
        self.windows = 0
        self.partial = True

    def fail(self, reason):
        self.issues += 1
        self.problem = reason
        self.reference.clear()
        self.zero = None

    def status(self, msg):
        """Accept /api/status only. No estimates from unavailable or stale encoder data."""
        self.web = None
        try:
            if (msg.get("source") != "STM_UART" or msg.get("stm_connected") is not True or
                    msg.get("stm_stale") is not False or msg.get("startup_state") != "READY"):
                return
            k, pair = msg["k1"], msg["pair41"]
            if not k or not pair or k["valid"] is not True or pair["mode"] not in ("SENSOR", "AIR048", "GND179", "GND180", "GND181", "MAN181", "AIR182", "TRK183"):
                return
            if pair["mode"] in ("AIR048", "GND179", "GND180", "GND181", "MAN181", "AIR182", "TRK183") and pair["drive"] is not True:
                return
            nums = ("boot_id", "stm_age_ms", "stm_t_ms", "last_seq", "drop", "left_pwm",
                    "right_pwm", "left_cps", "right_cps", "encoder_t_ms")
            require(all(type(msg[n]) is int for n in nums), "ESP numbers")
            require(all(0 <= msg[n] <= UINT32_MAX for n in nums[:5]) and
                    all(abs(msg[n]) <= 1000 for n in ("left_pwm", "right_pwm")), "ESP range")
            require(type(pair["drive"]) is bool and all(
                re.fullmatch(r"[A-Z0-9_-]{1,32}", v) for v in (msg["state"], msg["reason"], pair["state"])),
                "ESP state")
            key = (k["seq"], k["ms"], k["j7_uv"], k["j8_uv"], k["state"], k["reason"])
            require(all(type(n) is int for n in (*key[:4], k["age_ms"], pair["age_ms"])), "ESP clock")
            if msg["boot_id"] != self.esp_boot:
                self.esp_boot = msg["boot_id"]
                self.zero = None
                self.reference.clear()
            self.web = pc_ms(msg["local_time"]), key, msg
        except (ValueError, TypeError, KeyError, AttributeError, OverflowError):
            self.fail("ESP status")

    def telemetry(self, row):
        if self.web is None:
            return
        received, key, m = self.web
        lag = pc_ms(row["pc_time"]) - received
        age = lag + m["stm_age_ms"]
        # Require the *exact* reported K1 sample on this USB boot, not just a similar voltage.
        if (not 0 <= lag < 500 or age >= 500 or key not in self.known or
                not 0 <= m["k1"]["age_ms"] < 300 or
                min(elapsed(row["ms"], m["stm_t_ms"]), elapsed(m["stm_t_ms"], row["ms"])) >= 500):
            return
        row.update(esp_boot=m["boot_id"], pair=m["pair41"]["state"], mode=m["pair41"]["mode"],
                   drive=m["pair41"]["drive"] if 0 <= m["pair41"]["age_ms"] < 300 else None,
                   state=m["state"], reason=m["reason"], tel_ms=m["stm_t_ms"], tel_age_ms=age,
                   left_pwm_permille=m["left_pwm"], right_pwm_permille=m["right_pwm"],
                   last_seq=m["last_seq"], drop=m["drop"])
        if row["drive"] is None and row["pair"] == "MATCH":
            row["pair"] = "STALE"
        if m.get("encoder_valid") is True and elapsed(m["stm_t_ms"], m["encoder_t_ms"]) < 250:
            for side in ("left", "right"):
                count = m.get(side + "_count")
                if isinstance(count, str) and re.fullmatch(r"-?\d{1,20}", count):
                    row[side + "_count"] = count
                    row[side + "_cps"] = m[side + "_cps"]

    def usb(self, at, raw):
        if self.adc is not None:
            self.adc.feed(at, raw, self.boot, self.known)
        tag = raw.partition(b",")[0]
        try:
            if tag == b"ENC_SELF_TEST":
                if (self.latest_k1 or self.pending or self.sensor or self.gyros or
                        (self.adc and self.adc.events and self.adc.events[-1]["boot"] == self.boot)):
                    self.reset()
            elif self.adc is not None and self.adc.stopped and tag in (b"CURRENT_ADC", b"TEMP_AVG", b"K1"):
                raise ValueError("ADC stopped")
            elif tag == b"TRK183":
                summary = track183(raw)
                prev = self.ground_end
                require(not self.air_end and (not prev or
                        (prev.get("gd_outcome") == "track183" and
                         summary["gd_base"] >= prev["gd_base"] + 4096)), "TRK183 order")
                self.ground_end = summary
            elif tag in (b"MAN181", b"AIR182"):
                require(not self.air_end and not self.ground_end, "manual duplicate")
                self.ground_end = manual181(raw)
            elif tag == b"GND181":
                require(not self.air_end and not self.ground_end, "GND181 duplicate")
                self.ground_end = fixed181(raw)
            elif tag == b"GND180":
                require(not self.air_end and not self.ground_end, "GND180 duplicate")
                self.ground_end = ramp180(raw)
            elif tag == b"GND179":
                m = GROUND179.fullmatch(raw)
                require(m and not self.air_end and not self.ground_end, "GND179 event")
                values = [v.decode() if i == 5 else int(v) for i, v in enumerate(m.groups())]
                base, phase, on, off, end, why, n, first, left, right, dl, dr = values
                require(base and max(base, on, off, end) <= UINT32_MAX and
                        n <= 47 and max(dl, dr) < 2100, "GND179 range")
                require((not n and first == left == right == 0) or
                        (n and phase >= 5 and 300 <= first < 500 and
                         0 < min(left, right) <= max(left, right) <= 100), "GND179 PI")
                if why == "done":
                    require(phase == 7 and n and 5000 <= elapsed(off, on) <= 5020 and
                            400 <= elapsed(end, off) < 3000 and abs(dl - dr) < 100,
                            "GND179 done")
                self.ground_end = dict(zip(("gd_" + k for k in GROUND_FIELDS), values, strict=True))
            elif tag == b"AIR48":
                m = AIR48.fullmatch(raw)
                require(m and not self.air_end and not self.ground_end, "AIR48 event")
                base, phase, on, off, end = (int(m[i]) for i in (1, 3, 4, 5, 6))
                require(base and max(base, on, off, end) <= UINT32_MAX, "AIR48 range")
                event = dict(air_base=base, air_tag=m[2].decode(), air_phase=phase,
                             air_on=on, air_off=off, air_end=end, air_reason=m[7].decode())
                if m[8] is not None:
                    pub, dma, ndtr, sync = map(int, m.groups()[7:11])
                    require(max(pub, dma, ndtr, sync) <= UINT32_MAX, "AIR48 ADC range")
                    event.update(air_pub=pub, air_dma=dma, air_ndtr=ndtr, air_sync=sync)
                if m[12] is not None:
                    valid, ms, prev, count, cps, back, bprev, bcps = map(int, m.groups()[11:])
                    require(ms <= UINT32_MAX and -(1 << 31) <= cps < (1 << 31)
                            and all(-(1 << 63) <= v < (1 << 63) for v in (prev, count, bprev)),
                            "AIR48 encoder range")
                    require((back == bprev == bcps == 0) or
                            (phase >= 6 and 0 < back <= min(100, elapsed(end, off))
                             and bprev > -(1 << 63) and 0 <= bcps < 1000), "AIR48 coast")
                    # Keep full-width counters exact in the JSON consumed by the browser.
                    event.update(air_valid=valid, air_sample=ms, air_prev=str(prev),
                                 air_count=str(count), air_cps=cps, air_back=back,
                                 air_bprev=str(bprev), air_bcps=bcps)
                    if valid:
                        event["air_delta"] = str(count - prev)
                self.air_end = event
            elif tag == b"CURRENT_ADC":
                if self.pending is not None:
                    self.fail("missing K1")
                    self.windows, self.partial = 0, True
                self.pending = read_current([raw])[0]
                self.temp = None
            elif tag == b"TEMP_AVG":
                m = TEMP.fullmatch(raw)
                require(self.pending and m and not self.temp, "TEMP_AVG")
                seq, ms, left, right = map(int, m.groups())
                require((seq, ms) == (self.pending["seq"], self.pending["board_ms"]), "TEMP key")
                require(max(left, right) <= 409500, "TEMP ADC range")
                self.temp = left, right
            elif tag == b"K1":
                return self.block(at, raw)
            elif tag == b"IMU_GYRO" and raw != b"IMU_GYRO,TX_OK\r\n":
                m = GYRO.fullmatch(raw)
                require(m, "gyro frame")
                ms, seq, *axes = map(int, m.groups())
                require(ms <= UINT32_MAX and seq <= 255, "gyro range")
                if self.gyros:
                    last_ms, last_seq, _ = self.gyros[-1]
                    if (seq - last_seq) % 256 != 1 or not 0 < elapsed(ms, last_ms) < 300:
                        self.fail("gyro gap")
                        self.gyros.clear()
                self.gyros.append((ms, seq, axes))
                self.gyro_records.append((at, self.boot, ms, seq, *axes))
            elif tag == b"SENSOR_LINK":
                m = SENSOR.fullmatch(raw)
                require(m, "SENSOR_LINK")
                state = raw.split(b",imu=")[1].split(b",")[0].decode("ascii")
                require(re.fullmatch(r"[A-Za-z0-9_-]+", state), "imu state")
                self.sensor = pc_ms(at), state, int(m[1])
            elif tag == b"LINK_ERR":
                self.diag = diagnostics([raw])[0]
        except ValueError as ex:
            self.fail(str(ex))
            if tag in (b"CURRENT_ADC", b"TEMP_AVG", b"K1"):
                self.pending = self.temp = None
                self.windows, self.partial = 0, True
            elif tag == b"IMU_GYRO":
                self.gyros.clear()
            elif tag == b"SENSOR_LINK":
                self.sensor = None
            elif tag == b"LINK_ERR":
                self.diag = None

    def block(self, at, raw):
        m, a = K1.fullmatch(raw), self.pending
        self.pending = None
        require(m, "K1 frame")
        seq, ms, u, v = map(int, m.groups()[:4])
        state, reason = m[5].decode(), m[6].decode()
        require(max(seq, ms) <= UINT32_MAX and max(u, v) <= INPUT_MAX and
                (state, reason) in ALLOWED, "K1 range")
        require(not a or (seq, ms) == (a["seq"], a["board_ms"]), "K1 key")
        # Even when current is missing, K1 timestamps already seen are not new samples.
        # Only a boot marker resets ordering. A uint32 rollover still advances.
        if self.latest_k1:
            step, delta = (elapsed(seq, self.latest_k1[0]), elapsed(ms, self.latest_k1[1]))
            if not (0 < step < 2**31 and 0 < delta < 2**31):
                self.known.clear()
                raise ValueError("ADC order")
            if self.current_age is not None:
                self.current_age += delta
        self.latest_k1 = seq, ms
        require(a, "missing CURRENT_ADC")
        volts = tuple(float(a[f"pc{p}_pin_v"]) for p in (0, 1))
        require(all(0 < float(a[f"pc{p}_counts"]) < 4095 for p in (0, 1)), "current rail")
        if self.previous:
            old_seq, old_ms, cal = self.previous
            if (elapsed(seq, old_seq) != 1 or elapsed(ms, old_ms) != PERIOD_MS or
                    cal != a["vrefint_cal_counts"]):
                self.fail("ADC continuity")
                self.windows, self.partial = 0, True
                self.known.clear()
        self.previous = seq, ms, a["vrefint_cal_counts"]
        self.current_age = 0
        self.known.append((seq, ms, u, v, state, reason))
        row = dict(pc_time=at, boot=self.boot, seq=seq, ms=ms, k1=state,
                   j7_v=u/1e6, j8_v=v/1e6, j3_v=volts[0], j4_v=volts[1])
        self.windows += 1
        if self.temp:
            if self.windows == 10:
                add_temperatures(row, self.temp)
            elif not self.partial or seq == self.windows:
                self.fail("short temperature window")
            self.partial, self.windows = False, 0
        elif self.windows >= 10:
            self.fail("missing temperature")
            self.partial, self.windows = True, 0
        if self.sensor and 0 <= pc_ms(at) - self.sensor[0] < 300:
            row.update(imu=self.sensor[1], usb_err=self.sensor[2])
        # A newer IMU report can overtake the queued ADC packet on the USB wire.
        # Select the newest already received sample at or before this block, across uint32 wrap.
        if row.get("imu") == "OK":
            for gms, gseq, axes in reversed(self.gyros):
                age = elapsed(ms, gms)
                if age < 300:
                    x, y, z = [round(math.degrees(n / 1000), 5) for n in axes]
                    row.update(gyro_ms=gms, gyro_seq=gseq, gyro_age_ms=age,
                               x_dps=x, y_dps=y, z_dps=z)
                    break
        if self.diag and elapsed(ms, self.diag["ms"]) < 1500:
            row.update({name:self.diag[name] for name in ("err", "irq", "waits", "lost")})
        if self.air_end and elapsed(ms, self.air_end["air_end"]) < 0x80000000:
            row.update(self.air_end)
        if self.ground_end and elapsed(ms, self.ground_end["gd_end"]) < 0x80000000:
            row.update(self.ground_end)
        self.telemetry(row)
        self.current(row, volts)
        row["issues"] = self.issues
        return row

    def current(self, row, volts):
        # Opt-in only for a physically isolated, stationary motor circuit. Never auto-zero under load.
        ok = (self.isolated and row["k1"] == "BOTH_LOW" and
              max(row["j7_v"], row["j8_v"]) <= LOW_EXIT / 1e6 and row.get("drive") is False and
              row.get("pair") == "MATCH" and row.get("reason") == "ESTOP_ACTIVE" and
              all(row.get(k) == 0 for k in ("left_cps", "right_cps", "left_pwm_permille",
                                            "right_pwm_permille", "lost", "usb_err", "drop")) and
              all(1.55 < v < 1.75 for v in volts))
        if not ok:
            self.zero = None
            self.reference.clear()
            return
        if self.zero is None:
            self.reference.append(volts)
            if len(self.reference) < BASELINE_BLOCKS:
                return
            self.zero = tuple(mean(column) for column in zip(*self.reference))
        row.update(zero3_v=self.zero[0], zero4_v=self.zero[1])
        for i, v in enumerate(volts):
            row[f"j{i+3}_delta_a"] = round((v - self.zero[i])/CURRENT_SENSITIVITY_V_PER_A, 6)


def replay(folder, isolated=False, adc=None):
    raw = (folder/"raw.bin").read_bytes().split(b"\n")
    times = (folder/"rx.time").read_text().splitlines()
    require(times[0].startswith("opened ") and times[-1].startswith("closed ") and
            len(raw) == len(times)-1, "USB line count")
    events = []
    for i, (line, timing) in enumerate(zip(raw[:-1], times[1:-1], strict=True), 1):
        at, number = timing.split()
        require(int(number) == i, "rx.time index")
        events.append((at, line + b"\n"))
    for line in (folder/"status.jsonl").read_text().splitlines():
        report = json.loads(line)
        events.append((report["local_time"], report))
    monitor = Monitor(isolated, adc)
    rows = []
    for at, item in sorted(events, key=lambda x:pc_ms(x[0])):
        if isinstance(item, dict):
            monitor.status(item)
        else:
            row = monitor.usb(at, item)
            if row:
                rows.append(row)
    if raw[-1] or monitor.pending:
        monitor.fail("trailing partial USB record")
    if raw[-1] and adc is not None:
        adc.feed(times[-1].split()[1], raw[-1], monitor.boot, monitor.known)
    require(rows or (adc is not None and adc.events), "no paired samples")
    return rows, monitor


def page(data=None, adc=None, *, columns=COLUMNS):
    text = json.dumps(data, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    template = TEMPLATE.read_text(encoding="utf-8").replace("/*COLUMNS*/[]", json.dumps(columns))
    events = json.dumps(adc.events if adc else [], separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    return template.replace("/*ADC*/[]", events).replace("/*RECORDS*/null", text)


def save(rows, prefix, gyro_records, adc=None, *, columns=COLUMNS):
    if adc is not None:
        adc.save(prefix)
    if gyro_records:
        with prefix.with_name(prefix.name + "_gyro.csv").open("x", newline="", encoding="utf-8-sig") as out:
            writer = csv.writer(out)
            writer.writerow(("pc_time", "boot", "rx_ms", "seq", "x_mrad_s", "y_mrad_s", "z_mrad_s"))
            writer.writerows(gyro_records)
    with prefix.with_suffix(".csv").open("x", newline="", encoding="utf-8-sig") as out:
        writer = csv.DictWriter(out, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    with prefix.with_suffix(".html").open("x", encoding="utf-8") as out:
        out.write(page(rows, adc, columns=columns))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder", type=Path, help="capture directory with raw.bin, rx.time and status.jsonl")
    p.add_argument("--isolated", action="store_true", help="motor B+ physically isolated for this recording")
    p.add_argument("--live", action="store_true", help="new ST-LINK capture and localhost display")
    p.add_argument("--track183", action="store_true",
                   help="also record TRK183 Wi-Fi history on the same ESP connection as live status")
    p.add_argument("--port", type=int, default=8746)
    args = p.parse_args()
    if args.track183 and not args.live:
        p.error("--track183 requires --live")
    adc = Reader()
    if args.live:
        from monitor_capture import poll_esp, serve
        if args.track183:
            from monitor_wifi183 import poll_track183
        serve(args.folder, args.port, Monitor(args.isolated, adc), page(), save,
              poll=poll_track183 if args.track183 else poll_esp)
    else:
        data, audit = replay(args.folder, args.isolated, adc)
        save(data, args.folder / "monitor", audit.gyro_records, adc)
        print(len(data), "rows,", audit.issues, "issues", audit.problem)
        print(len(adc.events), "ADC diagnostic lines,", sum(e["kind"] != "summary" for e in adc.events),
              "faults or malformed lines")
