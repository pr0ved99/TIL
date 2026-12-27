"""C-78 independent PC wire example and damaged captures. No serial devices."""
from binascii import crc_hqx
import csv
from pathlib import Path
import struct
import sys

import pytest

PC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PC / "tools"))
import adc_raw as raw
from adc_quality import Reader

ROWS = [(0, 1500, 1, 2048, 2047, 2150 + i % 3, 2160 - i % 2) for i in range(200)]
ROWS[4] = (0, 1500, 1, 0, 2047, 2150, 2160)
ROWS[5] = (0, 1500, 1, 4095, 2047, 2150, 2160)
ROWS[6] = (0, 1500, 1, 2049, 2047, 2150, 2160)


def frame(body):
    return body + b"*%04X\r\n" % crc_hqx(body, 65535)


def replace(line, index, value):
    parts = line.split(b"*")[0].split(b",")
    parts[index] = value
    return frame(b",".join(parts))


def example():
    tag = 2166136261
    for row in ROWS:
        for v in row:
            tag = ((tag ^ v) * 16777619) % 2**32
    sums = "".join(f"{sum(col):05X}" for col in zip(*ROWS))
    limits = ",".join(f"{min(col):03X}{max(col):03X}{col.count(0):02X}{col.count(4095):02X}"
                      for col in zip(*ROWS))
    lines = []
    for i in range(40):
        seq, ms = 201+i, 20458+i*100
        lines.append(f"CURRENT_ADC,seq={seq},ms={ms},pc0_x100=204800,pc1_x100=204700,vrefint_x100=150000,cal=1500,valid=1\r\n".encode())
        lines.append(f"K1,seq={seq},ms={ms},valid=1,j7_uv=0,j8_uv=5860,state=BOTH_LOW,reason=-\r\n".encode())
        n = 1400*(1+i%2)
        lines.append(frame(f"ADCQ1,{seq:08X},{ms:08X},{i%2},C8,{n:03X},{n:03X},00000000,{limits}".encode()))
        words = "".join(f"{v:03X}" for row in ROWS[i*5:i*5+5] for v in row)
        head = f"ADCR1,000000C9,00004FEA,{i:02X},{tag:08X},"
        lines.append(frame((head + words + ("" if i else ","+sums)).encode()))
    return lines


def test_roundtrip(tmp_path):
    lines = example()
    assert len(lines[3]) == 184 and len(lines[7]) == 148
    snap = raw.read(iter([b"ENC_SELF_TEST,init\r\n", *lines, b"unrelated fragment"]))
    assert (snap.seq, snap.ms) == (201, 20458)
    assert list(snap.rows) == ROWS
    assert snap.binary() == b"".join(struct.pack("<7H", *row) for row in ROWS)
    s = list(snap.statistics())
    assert s[3]["avg"] == 2048 and s[3]["max_step"] == 4095 and s[3]["step_at"] == 5
    assert s[1]["step_at"] is None
    out = tmp_path / "ok"
    raw.export(snap, out)
    assert len((out / "scans.le16").read_bytes()) == 2800
    with (out / "scans.csv").open() as f:
        csv_rows = list(csv.reader(f))
    assert len(csv_rows) == 201 and csv_rows[-1][:2] == ["199", "99500"]
    assert all(tuple(map(int, row[2:])) == values for row, values in zip(csv_rows[1:], ROWS))
    assert "저장한 USB 기록" in (out / "review.html").read_text()
    with pytest.raises(FileExistsError):
        raw.export(snap, out)


@pytest.mark.parametrize("kind", [
    "missing_first", "missing_middle", "missing_end", "duplicate", "reordered", "restart",
    "fault", "second_boot", "truncated", "crc", "seq", "ms", "tag", "index", "index_wrap",
    "alphabet", "width", "sums", "corrupt_word", "changed_order", "missing_q", "q_drop",
    "q_range", "q_crc", "current", "voltage", "invalid_ref", "q_ms", "no_current", "no_k1",
    "wrong_tick", "trailing", "bad_header", "extra_totals", "no_raw"])
def test_reject(kind):
    lines = example()
    payload = lines[7].split(b",")[5].split(b"*")[0]
    if kind == "missing_first": del lines[3]
    elif kind == "missing_middle": del lines[7]
    elif kind == "missing_end": lines.pop()
    elif kind == "duplicate": lines.insert(8, lines[7])
    elif kind == "reordered": lines[3], lines[7] = lines[7], lines[3]
    elif kind == "restart": lines.insert(8, b"ENC_SELF_TEST,wrap=PASS\r\n")
    elif kind == "fault": lines.insert(8, b"ADCF1,broken\r\n")
    elif kind == "second_boot": lines *= 2
    elif kind == "truncated": lines[-1] = lines[-1][:-1]
    elif kind == "crc": lines[7] = lines[7].replace(b"FFF", b"FFE", 1)
    elif kind == "seq": lines[7] = replace(lines[7], 1, b"000000CA")
    elif kind == "ms": lines[7] = replace(lines[7], 2, b"00004FEB")
    elif kind == "tag": lines[7] = replace(lines[7], 4, b"00000000")
    elif kind == "index": lines[7] = replace(lines[7], 3, b"02")
    elif kind == "index_wrap": lines[7] = replace(lines[7], 3, b"28")
    elif kind == "alphabet": lines[7] = replace(lines[7], 5, b"x"*105)
    elif kind == "width": lines[7] = replace(lines[7], 5, b"0"*106)
    elif kind == "sums": lines[3] = replace(lines[3], 6, b"0"*35)
    elif kind == "corrupt_word": lines[7] = replace(lines[7], 5, payload.replace(b"FFF", b"FFE", 1))
    elif kind == "changed_order": lines[7] = replace(lines[7], 5, payload[21:42]+payload[:21]+payload[42:])
    elif kind == "missing_q": del lines[2]
    elif kind == "q_drop": lines[6] = replace(lines[6], 7, b"00000001")
    elif kind == "q_range": lines[2] = replace(lines[2], 11, b"8008000000")
    elif kind == "q_crc": lines[2] = lines[2].replace(b"C8,", b"C7,", 1)
    elif kind == "current": lines[0] = lines[0].replace(b"204800", b"204801")
    elif kind == "voltage": lines[1] = lines[1].replace(b"5860", b"5861")
    elif kind == "invalid_ref": lines[0] = lines[0].replace(b"cal=1500", b"cal=0")
    elif kind == "q_ms": lines[6] = replace(lines[6], 2, b"00004FEA")
    elif kind == "no_current": del lines[0]
    elif kind == "no_k1": del lines[1]
    elif kind == "wrong_tick": lines[4] = lines[4].replace(b"20558", b"20559")
    elif kind == "trailing": lines.append(lines[-1])
    elif kind == "bad_header": lines[3] = b"x" + lines[3]
    elif kind == "extra_totals": lines[7] = frame(lines[7].split(b"*")[0]+b","+b"0"*35)
    elif kind == "no_raw": lines = []
    with pytest.raises(ValueError):
        raw.read(lines)


def test_legacy_reader_does_not_treat_hex_as_a_fault():
    sample = example()[7]
    reader = Reader()
    reader.feed("pc", replace(sample, 5, b"ADCF1"+b"0"*100), 1, [])
    assert reader.events == []


def test_cli_no_partial_outputs(tmp_path, monkeypatch):
    log, out = tmp_path / "bad.bin", tmp_path / "reject"
    log.write_bytes(b"".join(example()[:-1]))
    monkeypatch.setattr(sys, "argv", ["adc_raw", str(log), str(out)])
    with pytest.raises(SystemExit, match="1"):
        raw.main()
    assert not out.exists()
