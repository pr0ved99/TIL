"""Read-only TRK183 Wi-Fi history. No command, serial-port or motor interface."""
import binascii
from collections import deque
import json
import math
import re
from statistics import mean

import monitor_c46 as mon
from monitor_c46 import elapsed, require, UINT32_MAX

COLUMNS = mon.COLUMNS + (
    "source stream_id esp_rx_ms stm_boot startup command_age_ms encoder_valid encoder_ms "
    "tel_count adc_ms adc_lag_ms channels_ok diag_skipped wifi_missing proof_stage "
    "esp_phase esp_reason trial_base k1_reason k1_age_ms adc_age_ms "
    "wifi_before_start wifi_gap diag_increase"
).split()
U64 = (1 << 64) - 1
INVALID_K1 = re.compile(
    r"K1,seq=(\d+),ms=(\d+),valid=0,j7_uv=4294967295,j8_uv=4294967295,"
    r"state=(INVALID|STALE|OUT_OF_RANGE),reason=([a-z_0-9]+)")


def number(field, high=UINT32_MAX, low=0):
    require(re.fullmatch(r"-?[0-9]{1,20}", field), "integer")
    n = int(field)
    require(low <= n <= high, "range")
    return n


def crc(text):
    return f"{binascii.crc_hqx(text.encode('ascii'), 65535):04X}"


def decode_page(body):
    """Validate the entire envelope before advancing the cursor."""
    require(0 < len(body) < 3072 and body.endswith("\n") and
            re.fullmatch(r"[ -~\n]+", body), "page")
    header, *lines = body[:-1].split("\n")
    tag, version, boot, now, first, last = header.split(",")
    require((tag, version) == ("W183", "1"), "version")
    boot = number(boot)
    now, first, last = (number(f, U64) for f in (now, first, last))
    require(first and first <= last+1, "bounds")
    events = []
    for line in lines:
        idx, rx, text = line.split(",", 2)
        idx, rx = number(idx, last, first), number(rx, now)
        require(not events or (events[-1][0]+1 == idx and events[-1][1] <= rx), "event order")
        events.append((idx, rx, text))
    return boot, now, last, events


def telemetry(fields):
    (stm, startup, pair, ms, state, why, seq, age, lp, rp, valid, enc, lc, rc,
     left, right, err, drop, count) = fields
    require(all(re.fullmatch("[A-Z][A-Z_0-9]{0,47}", v) for v in
                (startup, pair, state, why)), "TEL labels")
    row = dict(ms=number(ms), tel_ms=number(ms), tel_age_ms=0, mode="TRK183",
               startup=startup, pair=pair, state=state, reason=why, last_seq=number(seq),
               command_age_ms=number(age), encoder_valid=number(valid, 1), encoder_ms=number(enc),
               left_pwm_permille=number(lp, 900, -900), right_pwm_permille=number(rp, 900, -900),
               err=number(err), drop=number(drop), tel_count=number(count))
    if row["encoder_valid"] and elapsed(row["ms"], row["encoder_ms"]) < 300:
        row.update(left_cps=number(lc, 2**31-1, -2**31), right_cps=number(rc, 2**31-1, -2**31),
                   left_count=str(number(left, 2**63-1, -2**63)),
                   right_count=str(number(right, 2**63-1, -2**63)))
    # RESTART retains the old pairing tag on ESP32 until a fresh handshake.
    return (0 if pair == "RESTART" else number(stm)), row


def adc(fields):
    stm, seq, ms, l, r, ref, cal, x, y, lag, ok, irq, waits, skipped = map(number, fields)
    require(stm and ok <= 1, "ADC flags")
    raw = (f"CURRENT_ADC,seq={seq},ms={ms},pc0_x100={l},pc1_x100={r},"
           f"vrefint_x100={ref},cal={cal},valid=1\r\n").encode()
    pins, = mon.read_current([raw])
    values = dict(adc_ms=ms, j3_v=float(pins["pc0_pin_v"]), j4_v=float(pins["pc1_pin_v"]),
                  adc_lag_ms=lag, channels_ok=ok, irq=irq, waits=waits, diag_skipped=skipped)
    if (x, y) != (UINT32_MAX, UINT32_MAX):
        require(max(x, y) <= 409500, "temperature")
        temp = {"ms": ms}
        mon.add_temperatures(temp, [x, y])
        del temp["ms"]
        values.update(temp)
    return stm, (seq, ms), values


def _pi_settings(plan):
    """Decode fixed-width W/V3 PI settings. Gains are in 0.001 permille units."""
    require(re.fullmatch(r"W[AG]I[XFR]{2}[A-Za-z0-9_-]{23}[0-9]{6}[A-F0-9]{4}", plan)
            and crc(plan[:34]) == plan[34:], "PI plan")
    alphabet = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz-_"

    def group(start, size):
        result = 0
        for ch in plan[start:start+size]:
            result = result * 64 + alphabet.index(ch)
        return result

    minus, plus, timer = group(21, 2), group(23, 2), group(25, 3)
    ms, seconds = divmod(timer, 64)
    auto = minus == plus == 1023
    require((auto or max(minus, plus) <= 900) and 100 <= ms <= 500
            and seconds <= 60 and plan[3:5] != "XX", "PI limits")
    out = dict(surface=plan[1], mode="I", directions=plan[3:5], boost_ms=ms,
               seconds=seconds, wire=plan, targets=[], launch_pm=[], cap_pm=[],
               ff_pm=[], axis_kp=[], axis_ki=[],
               i_bounds_pm=None if auto else [-minus, plus])
    for i, d in enumerate(plan[3:5]):
        drive = group(5+8*i, 5)
        gains = group(10+8*i, 3)
        launch, rest = divmod(drive, 1024*1024)
        cap, ff = divmod(rest, 1024)
        kp, ki = divmod(gains, 512)
        goal = int(plan[28+3*i:31+3*i]) * 10
        if d == "X":
            require(not (drive or gains or goal), "PI disabled axis")
        else:
            require(1 <= launch <= 900 and 1 <= cap <= 900 and
                    (ff == 1023 or ff <= cap) and kp <= 300 and ki <= 500
                    and 100 <= goal <= 8000, "PI axis")
        out["targets"].append(goal)
        out["launch_pm"].append(launch)
        out["cap_pm"].append(cap)
        out["ff_pm"].append(None if ff == 1023 or d == "X" else ff)
        out["axis_kp"].append(kp)
        out["axis_ki"].append(ki)
    return out


def settings(plan):
    if plan.startswith("W"):
        return _pi_settings(plan)
    require(re.fullmatch(r"(?:T[AG][UPI]|V[AG][PI])[XFR]{2}[0-9]{29}[A-F0-9]{4}", plan)
            and crc(plan[:34]) == plan[34:], "plan")
    targets = [int(plan[28:31]), int(plan[31:34])]
    if plan[0] == "V":
        require(plan[3:5] != "XX" and all(
            (v == 0 if d == "X" else 10 <= v <= 800)
            for d, v in zip(plan[3:5], targets)), "speed targets")
        targets = [v * 10 for v in targets]
    return dict(surface=plan[1], mode=plan[2], directions=plan[3:5],
                launch_pm=[int(plan[5:8]), int(plan[8:11])], boost_ms=int(plan[11:14]),
                cap_pm=[int(plan[14:17]), int(plan[17:20])], kp=int(plan[20:23]),
                ki=int(plan[23:26]), seconds=int(plan[26:28]),
                targets=targets, wire=plan)


def proof(fields):
    stm, base, phase, stage, stop, ack, first, second, plan, reason = fields
    require(reason == "-" or re.fullmatch(r"[A-Za-z][A-Za-z_0-9]{0,47}", reason), "reason")
    if number(stage) == 3:
        require(number(phase) == 11 and number(stop) > 0 and
                elapsed(number(first), number(ack)) < 1000 and
                elapsed(number(second), number(first)) == 100, "stop evidence")
    return number(stm, UINT32_MAX, 1), number(base, UINT32_MAX, 1), dict(
        esp_phase=number(phase, 12), proof_stage=number(stage, 3), esp_reason=reason,
        stop_seq=number(stop), ack_ms=number(ack), first_ms=number(first),
        second_ms=number(second), requested=settings(plan))


def drive_event(fields, boot):
    """Read mirrored DV1 requests and matched feedback. Keep missing history visible."""
    base, kind, version, source, esp, stm, control, tx, *payload, check = fields
    require(check == crc(",".join(fields[1:-1])), "DV1 CRC")
    require(version == "DV1" and source in ("B", "R"), "DV1 source")

    def word(v):
        require(re.fullmatch("[0-9A-F]{8}", v), "DV1 word")
        return int(v, 16)

    base = number(base, UINT32_MAX-4095, 1)
    esp, stm, control, tx = map(word, (esp, stm, control, tx))
    require(esp == boot and stm and control and base <= tx < base+4095, "DV1 identity")
    r = dict(dv1=kind, owner="browser" if source == "B" else "ros2", control=control,
             tx=tx, wire=",".join(fields[1:]))
    if kind == "BEGIN":
        require(tx == base and len(payload) == 17 and payload[1] in ("G","A") and
                payload[2] == "I", "DV1 BEGIN")
        r.update(surface=payload[1], offer=word(payload[0]))
    elif kind == "SET":
        seq, remaining, left, right, ref, hold = payload
        require(all(re.fullmatch(r"[+-][0-9]{4}", x) and x != "-0000"
                    for x in (left,right)), "DV1 CPS")
        r.update(target_seq=word(seq), remaining_ms=number(remaining,200,1),
                 targets=[number(v[1:],8000)*(-1 if v[0]=="-" else 1) for v in (left,right)],
                 ack=word(ref), hold_ms=number(hold,199))
    elif kind == "END":
        reason, = payload
        require(reason in ("RELEASE","SOURCE_LOST","CANCEL","COMPLETE"), "DV1 END")
        r.update(requested_end=reason)
    elif kind == "FEEDBACK":
        mode, request_crc, reply, accepted, applied, state, reason = payload
        require(mode in ("A","E") and re.fullmatch("[0-9A-F]{4}",request_crc) and
                word(applied) <= word(accepted) and
                state in ("NONE","ACCEPTED","APPLIED","OUTPUT_OFF","STOPPED") and
                reason in ("NONE","RELEASE","SOURCE_LOST","CANCEL","COMPLETE","TIME_LIMIT",
                           "TARGET_EXPIRED","UART_TIMEOUT","ESTOP","FAULT"), "DV1 feedback")
        r.update(kind=mode, reply_seq=word(reply), accepted_seq=word(accepted),
                 applied_seq=word(applied), state=state, end_reason=reason)
    else:
        raise ValueError("DV1 type")
    return stm, base, r


def ws_set_event(fields, recorded_ms):
    """ESP32 WebSocket observation only. Admission does not prove UART delivery."""
    stm, base, source, control, session, q, received, target, result = fields
    require(source in ("B", "R") and result in (
        "accepted", "format", "sequence", "session", "age_field", "owner",
        "source_timeout", "inputs", "ticket", "range", "direction"), "WSSET result")
    received = number(received, recorded_ms)
    q, target = number(q), number(target)
    require((q == 0) == (result == "format") and
            (target > 0) == (result == "accepted"), "WSSET sequence")
    return number(stm, UINT32_MAX, 1), number(base, UINT32_MAX-4095, 1), dict(
        dv1="WS_SET", owner="browser" if source == "B" else "ros2",
        control=number(control, UINT32_MAX, 1), ws_session=number(session, UINT32_MAX, 1),
        q=q, ws_rx_ms=received, decision_ms=recorded_ms-received,
        target_seq=target, decision=result)


class History:
    def __init__(self, folder=None, *, idle_reference=False):
        self.folder = folder
        self.idle_reference = idle_reference
        self.esp = None
        self.before_start = 0
        self.diag_baseline = None
        self.cursor = self.uptime = self.segment = self.missing = self.errors = 0
        self.rows, self.gyros, self.trials = [], [], {}
        self.problem = ""
        self.reset()

    def reset(self):
        self.segment += 1
        self.stm = self.tel = self.trial = None
        self.k1, self.blocks, self.imu = deque(maxlen=5), deque(maxlen=5), deque(maxlen=12)
        self.zero, self.reference = None, []

    @property
    def url(self):
        return f"/api/track183?boot={self.esp or 0}&after={self.cursor}"

    def accept(self, body, stamp):
        boot, now, last, records = decode_page(body)
        new = boot != self.esp
        if not new:
            require(now >= self.uptime and last >= self.cursor, "cursor rollback")
        cursor = 0 if new else self.cursor
        require(last == cursor or (records and records[-1][0] > cursor), "empty backlog")
        if new:
            if self.esp is not None:
                self.reset()
                self.cursor = 0
            elif records:
                # The first response may already be a full ring. Only later
                # discontinuities represent events lost during observation.
                self.before_start = self.cursor = self.missing = records[0][0] - 1
            self.esp = boot
        self.uptime = now
        for idx, rx, text in records:
            if idx <= self.cursor:
                continue
            if idx != self.cursor + 1:
                self.missing += idx - self.cursor - 1
                self.reset()
            self.cursor = idx
            try:
                self.event(text, rx, stamp)
            except ValueError as exc:
                # A damaged record must not conceal subsequent valid records.
                self.errors += 1
                self.problem = f"#{idx} {exc}"
                self.reset()
        return self.cursor < last

    def identity(self, tag):
        if tag:
            if self.stm and self.stm != tag:
                self.reset()
            self.stm = tag

    def event(self, text, rx, stamp):
        kind, *fields = text.split(",")
        if kind in ("D183", "R183"):
            require(fields and fields.pop() == crc(text.rsplit(",", 1)[0]), "CRC")
        if kind == "T":
            stm, row = telemetry(fields)
            if self.tel and self.tel["ms"] == row["ms"] and stm == self.stm:
                raise ValueError("duplicate TEL clock")
            if self.tel and (elapsed(row["ms"], self.tel["ms"]) >= 2**31 or
                             (row["pair"] == "RESTART" and self.tel["pair"] != "RESTART")):
                self.reset()
            self.identity(stm)
            if self.tel and self.idle_reference and not self.zero:
                # Evaluate a completed row once, after any late ADC event.
                self.observe_idle(self.rows[-1])
            self.tel = dict(row, source="WIFI", pc_time=stamp, boot=self.segment,
                            esp_boot=self.esp, stream_id=self.cursor, esp_rx_ms=rx)
            self.rows.append({})
        elif kind == "K1":
            m = mon.K1.fullmatch((text+"\r\n").encode())
            if m:
                seq, ms, up, down = map(int, m.groups()[:4])
                state, why = m[5].decode(), m[6].decode()
                require(max(seq, ms) <= UINT32_MAX and max(up, down) <= 16000000 and
                        (state, why) in mon.ALLOWED, "voltage")
                self.k1.append((rx, seq, ms, dict(k1=state, k1_reason=why,
                                                  j7_v=up/1e6, j8_v=down/1e6)))
            else:
                f = INVALID_K1.fullmatch(text)
                require(f, "K1")
                self.blocks.clear()
                self.k1.clear()
                self.k1.append((rx, number(f[1]), number(f[2]), dict(k1=f[3], k1_reason=f[4])))
        elif kind == "D183":
            stm, key, values = adc(fields)
            self.identity(stm)
            if self.diag_baseline is None or self.diag_baseline[0] != stm:
                self.diag_baseline = (stm, values["diag_skipped"])
            values["diag_increase"] = elapsed(values["diag_skipped"], self.diag_baseline[1])
            self.blocks.append((rx, key, values))
        elif kind == "IMU_GYRO":
            m = mon.GYRO.fullmatch((text+"\r\n").encode())
            require(m and int(m[1]) <= UINT32_MAX and int(m[2]) < 256, "gyro")
            sample = tuple(map(int, m.groups()))
            self.imu.append((rx, sample))
            self.gyros.append((stamp, self.segment, *sample))
        elif kind == "WSSET":
            stm, base, record = ws_set_event(fields, rx)
            self.report(stm, base, rx, stamp, record)
        elif kind == "DV":
            stm, base, record = drive_event(fields, self.esp)
            self.report(stm, base, rx, stamp, record)
        elif kind == "P":
            stm, base, record = proof(fields)
            self.report(stm, base, rx, stamp, record)
        elif kind == "R183":
            require(len(fields) >= 2, "empty result")
            stm = number(fields[0], UINT32_MAX, 1)
            end = mon.track183((",".join(fields[1:])+"\r\n").encode())
            self.report(stm, end["gd_base"], rx, stamp, end)
        else:
            raise ValueError(text if kind == "X" else "record type")
        if self.tel:
            self.join()

    def report(self, stm, base, rx, stamp, record):
        key = f"{self.esp}-{stm}-{base}"
        trial = self.trials.setdefault(key, dict(esp_boot=self.esp, stm_boot=stm,
                                                base=base, events=[]))
        trial["events"].append(dict(stream_id=self.cursor, esp_rx_ms=rx, pc_time=stamp, **record))
        trial["wifi_missing_total"], trial["invalid_total"] = self.missing, self.errors
        trial["wifi_before_start"] = self.before_start
        trial["wifi_gap"] = self.missing - self.before_start
        if "dv1" in record:
            trial["dv1_" + record["dv1"].lower()] = record
        elif "gd_end" in record:
            trial["stm_result"] = record
        else:
            trial["esp_result"] = record
        if self.folder:
            dest = self.folder / f"trial-{key}.json"
            tmp = dest.with_suffix(".tmp")
            tmp.write_text(json.dumps(trial, indent=2, allow_nan=False)+"\n", encoding="utf-8")
            tmp.replace(dest)
        if stm == self.stm:
            self.trial = trial

    def observe_idle(self, row):
        # Opt-in relative measurement. Never infer current from a nominal midpoint.
        if not (self.stm and row["pair"] == "MATCH" and row["reason"] == "ESTOP_ACTIVE"
                and row.get("channels_ok") and row.get("k1") in ("BOTH_LOW", "J7_ONLY")
                and row["j8_v"] <= mon.LOW_EXIT/1e6 and row["adc_age_ms"] < 150
                and all(row.get(k) == 0 for k in ("left_cps", "right_cps", "left_pwm_permille",
                                                   "right_pwm_permille", "drop"))
                and all(1.55 < row[k] < 1.75 for k in ("j3_v", "j4_v"))):
            self.reference.clear()
            return
        if self.reference:
            last = self.reference[-1]
            if row["seq"] == last["seq"]:
                return
            if (elapsed(row["seq"], last["seq"]) != 1 or
                    elapsed(row["adc_ms"], last["adc_ms"]) != 100 or
                    row["diag_skipped"] != last["diag_skipped"]):
                self.reference.clear()
        self.reference.append(row)
        if len(self.reference) == mon.BASELINE_BLOCKS:
            self.zero = tuple(mean(r[k] for r in self.reference) for k in ("j3_v", "j4_v"))
            self.reference.clear()

    def join(self):
        # A low-priority D183 may arrive just after TEL. Replace the latest
        # snapshot without advancing its clock or copying a newer K1 backwards.
        row = dict(self.tel, stm_boot=self.stm, wifi_missing=self.missing, issues=self.errors,
                   wifi_before_start=self.before_start, wifi_gap=self.missing-self.before_start)
        ms, rx = row["ms"], row["esp_rx_ms"]
        for at, seq, tick, volts in reversed(self.k1):
            age = elapsed(ms, tick)
            if abs(at-rx) >= 300 or age >= 300:
                continue
            row.update(volts, seq=seq, k1_age_ms=age)
            for received, key, values in reversed(self.blocks):
                if key == (seq, tick) and abs(received-rx) < 300 and "j7_v" in volts:
                    row.update(values, adc_age_ms=age)
                    if self.zero and values["channels_ok"]:
                        for i, v in enumerate(self.zero, 3):
                            row[f"zero{i}_v"] = v
                            row[f"j{i}_delta_a"] = round((row[f"j{i}_v"]-v) /
                                                       mon.CURRENT_SENSITIVITY_V_PER_A, 6)
                    break
            break
        for at, (tick, seq, x, y, z) in reversed(self.imu):
            age = elapsed(ms, tick)
            if abs(at-rx) < 300 and age < 300:
                row.update(imu="OK", gyro_ms=tick, gyro_seq=seq, gyro_age_ms=age)
                for axis, value in zip("xyz", (x, y, z)):
                    row[axis+"_dps"] = round(math.degrees(value/1000), 5)
                break
        if self.trial:
            row["trial_base"] = self.trial["base"]
            result = self.trial.get("stm_result")
            if result and elapsed(ms, result["gd_end"]) < 2**31:
                row.update(result)
            evidence = self.trial.get("esp_result", {})
            for key in ("proof_stage", "esp_phase", "esp_reason"):
                if key in evidence:
                    row[key] = evidence[key]
        self.rows[-1] = row
