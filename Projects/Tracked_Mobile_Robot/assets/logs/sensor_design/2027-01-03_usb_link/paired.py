"""Compare sensor samples at matching STM32 ticks, offline, before the USB unplug."""
import json
import sys
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[3] / "04_PC_Serial_Control/tools"))
from wifi183 import crc

FIELDS = {
    "K1": "ms seq j7_uv j8_uv state reason valid",
    "IMU_GYRO": "rx_ms seq x_mrad_s y_mrad_s z_mrad_s",
    "CURRENT_ADC": "ms seq pc0_x100 pc1_x100 vrefint_x100 cal valid",
    "TEMP_AVG": "ms seq pc2_x100 pc3_x100 valid",
}


def ingest(samples, line):
    name, *items = line.split(",")
    if name in FIELDS:
        fields = dict(item.split("=", 1) for item in items)
        tick, *keys = FIELDS[name].split()
        samples[name][int(fields[tick])] = tuple(fields[k] for k in keys)


def compare():
    usb = {k: {} for k in FIELDS}
    wifi = {k: {} for k in FIELDS}
    with ZipFile(HERE / "capture.zip") as z:
        raw = z.read("raw.bin")
        pages = z.read("wire.jsonl").splitlines()
    for row in raw.split(b"\n")[1:-1]:
        ingest(usb, row.rstrip(b"\r").decode("ascii"))
    boots = set()
    for page in pages:
        for frame in json.loads(page)["body"].splitlines()[1:]:
            line = frame.split(",", 2)[2]
            if not line.startswith("D183,"):
                ingest(wifi, line)
                continue
            data, checksum = line.rsplit(",", 1)
            if crc(data) != checksum:
                raise ValueError("D183 CRC")
            _, stm, seq, ms, a, b, ref, cal, t1, t2, _, valid, *_ = data.split(",")
            boots.add(stm)
            wifi["CURRENT_ADC"][int(ms)] = (seq, a, b, ref, cal, valid)
            if "4294967295" not in (t1, t2):
                wifi["TEMP_AVG"][int(ms)] = (seq, t1, t2, valid)
    if boots != {"2237618430"}:
        raise ValueError(boots)
    start = 559932
    for name, expected in zip(FIELDS, (600, 599, 600, 60), strict=True):
        a, b = [
            {t: v for t, v in source[name].items() if start <= t < start + 60000}
            for source in (usb, wifi)
        ]
        if len(a) != expected or a != b:
            raise ValueError((name, len(a), len(b)))
        print(name, len(a), "matched")


if __name__ == "__main__":
    compare()
