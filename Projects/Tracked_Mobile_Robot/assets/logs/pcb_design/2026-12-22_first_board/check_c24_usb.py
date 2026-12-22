"""Recheck the C-24 USB records only. K1 readings are debugger variables."""
from collections import Counter
from pathlib import Path
import re

capture = Path(__file__).with_name("adc_k1_link_210735.bin")
data = capture.read_bytes()
frames = data.split(b"\r\n")
assert frames.pop() == b"", "truncated capture"
times = capture.with_suffix(".time").read_text().splitlines()
assert times[0].startswith("opened ") and times[-1].startswith("closed ")
assert [int(row.split()[1]) for row in times[1:-1]] == list(range(1, len(frames) + 1))
marker = b"ENC_SELF_TEST,wrap=PASS,millirpm=PASS"
assert frames.count(marker) == 1
start = frames.index(marker)
assert b"reset_tx_fail" in frames[start - 1]  # boot message joins the old partial line
print("First C-24 self-test at line", start + 1)
records = frames[start + 1:]
assert len(records) == 2 * 979
assert int(times[-1].split()[-1]) == len(records) // 2

timestamps, encoders, links = [], set(), []
for seq, (enc, link) in enumerate(zip(records[::2], records[1::2], strict=True), 1):
    e = re.fullmatch(rb"ENC,seq=(\d+),t_ms=(\d+),tim3=(\d+),tim5=(\d+)", enc)
    s = re.fullmatch(rb"SENSOR_LINK,poll_max_ms=(\d+),enc_max_ms=(\d+),gyro_n=(\d+),imu=([^,]+),usb_err=(\d+)", link)
    assert e and s and int(e[1]) == seq, seq
    timestamps.append(int(e[2]))
    encoders.add((int(e[3]), int(e[4])))
    links.append((int(s[1]), int(s[2]), int(s[3]), s[4].decode(), int(s[5])))
assert (timestamps[0], timestamps[-1]) == (607, 98407)
gaps = Counter(b - a for a, b in zip(timestamps, timestamps[1:]))
poll, count, gyro, imu, errors = zip(*links)
print("Paired records", len(links), "board ms", timestamps[0], timestamps[-1], "gaps", gaps)
print("TIM3/TIM5", encoders, "max poll/enc ms", max(poll), max(count), "USB errors", max(errors))
print("Gyro reports", max(gyro), "IMU", Counter(imu))
assert gaps == {100: len(links) - 1}
assert encoders == {(32768, 2147483648)}
assert max(poll) <= 20 and max(count) <= 20 and max(errors) == 0
assert set(imu) == {"reset_tx_fail"} and max(gyro) == 0  # observed limitation of this capture
