"""Check the two read-only streams in capture.zip. Run with Python 3.12."""
from collections import Counter
from datetime import datetime
import json
from pathlib import Path
import re
from statistics import median
from zipfile import ZipFile
import binascii

with ZipFile(Path(__file__).with_name('capture.zip')) as z:
    replies = [json.loads(l) for l in z.read("wifi/wire.jsonl").splitlines()]
    wired = z.read("usb/raw.bin").split(b"\n")
    end = datetime.fromisoformat(z.read("usb/rx.time").decode().splitlines()[-1].split()[1])
wire = []
for page in replies:
    header, *batch = page["body"].splitlines()
    assert header.startswith("W183,1,322223850,")
    wire.extend(s.split(",", 2) for s in batch)
ids = [int(row[0]) for row in wire]
assert ids == list(range(ids[0], ids[-1]+1))
assert (ids[0], ids[-1]) == (2251, 4089)
print(len(replies), replies[0]["at"], replies[-1]["at"], ids[0], ids[-1])
print("GET RTT ms, median / max", median(r["rtt_ms"] for r in replies), max(r["rtt_ms"] for r in replies))
print("GET after ST-LINK reader closed", sum(datetime.fromisoformat(p["at"]) > end for p in replies))
print("radio events",Counter(s.split(",")[0] for _,_,s in wire))
tel = [row.split(",") for _,_,row in wire if row.startswith("T,")]
volts = [s for _,_,s in wire if s.startswith("K1,")]
assert len(volts) == len(tel) == 460
assert all(",valid=1," in s and ",state=BOTH_LOW," in s for s in volts)
for k in ("j7_uv", "j8_uv"):
    uv = [int(re.search(k + r"=(\d+),", s).group(1)) for s in volts]
    print(k, min(uv), max(uv))
for t in tel:
    assert t[1:4]==['2453256390','READY','MATCH'] and t[5:7]==['FAULT','ESTOP_ACTIVE']
    assert t[9:12]==['0','0','1'] and t[13:19]==['0']*6
assert all(int(b[4])-int(a[4])==100 and int(b[-1])-int(a[-1])==1 for a,b in zip(tel,tel[1:]))
adc = {}
for _,_,s in wire:
    if s.startswith("D183,"):
        data, check = s.rsplit(",",1)
        assert check == f"{binascii.crc_hqx(data.encode(),65535):04X}"
        nums = list(map(int,data.split(',')[1:]))
        assert nums[0]==2453256390 and nums[10:]==[1,0,0,246]
        key = tuple(nums[1:3])
        assert key not in adc
        adc[key] = nums[3:9]
assert len(adc)==len(tel) and list(adc)==[(806+i,int(t[4])) for i,t in enumerate(tel)]
assert wired[0].find(b'CURRENT_ADC,') > 0 and wired[-1].startswith(b'K1,')
lines = [s.rstrip(b'\r').decode("ascii") for s in wired[1:-1]]
for prefix, fields in [('CURRENT_ADC',slice(0,4)),('TEMP_AVG',slice(4,6))]:
    seen = []
    for s in lines:
        if s.startswith(prefix+','):
            seq, ms, *values, valid = [int(k.split('=')[1]) for k in s.split(',')[1:]]
            assert valid == 1 and adc[(seq,ms)][fields] == values
            seen.append(seq)
    assert len(seen) == (260 if prefix == "CURRENT_ADC" else 26)
    print(prefix,len(seen),seen[0],seen[-1])
for prefix in ("K1,", "IMU_GYRO,"):
    seen = [s for s in lines if s.startswith(prefix)]
    radio = [s for _,_,s in wire if s.startswith(prefix)]
    assert len(seen) == 260 and seen == radio[radio.index(seen[0]):][:len(seen)]
    print(prefix,len(seen))
enc = [re.search(r'tim3=(\d+),tim5=(\d+)',s).groups() for s in lines if s.startswith("ENC,")]
assert len(enc) == 260 and len(set(enc)) == 1
print('ENC', len(enc),enc[0])
reports = [s for s in lines if s.startswith('SENSOR_LINK,')]
assert len(reports) == 260 and all(s.endswith("imu=OK,usb_err=0") for s in reports)
print("IMU OK / usb_err=0",len(reports))
