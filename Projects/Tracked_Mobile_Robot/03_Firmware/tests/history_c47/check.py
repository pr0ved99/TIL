"""Reconstruct the three ESP32 files from the guide and run only the PC tests."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
BASE = "093b1221"
FILES = {"esp32_wifi_link/main/" + f for f in
         ("ui/link44.inc", "ui/duty_page.inc", "bench/bench_web.inc")}
TESTS = [
    "k1_voltage_c24", "k1_voltage_c25", "current_adc_c29", "temperature_adc_c32",
    "sensor_drive_c38", "sensor_link_c39/cases.py", "air_sensor_c40", "sensor_link_c41/test_c41.py",
    "air_owner_c42", "air_link_c43", "air_link_c44", "imu_c45", "history_c47",
    "../../04_PC_Serial_Control/tests/test_monitor_c46.py",
    "../../04_PC_Serial_Control/tests/test_link_history_c47.py",
]


def check_guide():
    doc = (HERE/"README.md").read_text()
    sections = re.split(r"^## \d+\. ", doc, flags=re.M)[1:]
    assert sections and len(sections) == doc.count("```c\n")
    files = {}
    limit = {}
    for part in sections:
        explanation, rest = part.split("```c\n")
        block = rest.split("```", 1)[0]
        assert re.findall(r"^\*\*(.+?)\*\*", explanation, re.M) == ["역할", "연결", "변경", "교체 범위"]
        path, a, b, c, d = re.search(
            r"\]\(\.\./\.\./([^#]+)#L(\d+)-L(\d+)\).*?기준 (\d+)~(\d+)행", explanation, re.S).groups()
        a, b, c, d = map(int, (a, b, c, d))
        assert path in FILES and 1 <= c <= d < limit.get(path, 100000) and 1 <= a <= b
        limit[path] = c
        if path not in files:
            files[path] = subprocess.check_output(
                ["git", "show", BASE+":./"+path], cwd=FW, text=True).splitlines(True)
        assert len(files[path]) >= d
        files[path][c-1:d] = [block]
        assert "".join((FW/path).read_text().splitlines(True)[a-1:b]) == block, path
    assert set(files) == FILES
    for path, lines in files.items():
        assert "".join(lines) == (FW/path).read_text(), path
    for path in re.findall(r"\]\(([^#)]+)", doc):
        assert (HERE/path).is_file(), path
    print(f"{len(sections)} C-47 blocks verified against {BASE} and {len(files)} saved files", flush=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bin", type=Path, help="Check the user's existing BIN and sibling ELF")
    parser.add_argument("--guide-only", action="store_true")
    args = parser.parse_args()
    check_guide()
    if not args.guide_only:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        if args.bin:
            env["TMR_C47_BIN"] = str(args.bin.resolve())
        sys.exit(subprocess.call([sys.executable, "-B", "-m", "pytest", "-q", "-p",
                                  "no:cacheprovider", "--tb=short", *TESTS], cwd=FW/"tests", env=env))
