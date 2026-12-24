"""Check C-44 saved edits or reproduce the Markdown on an isolated C-41 tree."""
from hashlib import sha256
from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
SUITES = ["k1_voltage_c24", "k1_voltage_c25", "current_adc_c29", "temperature_adc_c32",
          "sensor_drive_c38", "sensor_link_c39/cases.py", "air_sensor_c40",
          "sensor_link_c41/test_c41.py", "air_owner_c42", "air_link_c43", "air_link_c44"]


def digest(text):
    return sha256(text.encode()).hexdigest()


def materialize(tmp):
    dest = tmp / "Tracked_Mobile_Robot" / FW.name
    for part in ("stm32_uart_mvp/Core", "esp32_wifi_link/main", "shared", "tests"):
        shutil.copytree(FW / part, dest / part, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for part in ("assets", "04_PC_Serial_Control", "03_Firmware/stm32_uart_mvp/Drivers",
                 "03_Firmware/stm32_uart_mvp/stm32_uart_mvp.ioc"):
        (dest.parent / part).symlink_to(FW.parent / part)
    base, target, actual = {}, {}, {}
    for row in (HERE / "hashes.txt").read_text().splitlines():
        before, after, path = row.split()
        base[path], target[path] = before, after
        src = dest / path
        actual[path] = digest(src.read_text() if src.exists() else "")
    if actual not in (base, target):
        raise SystemExit("Partial or divergent files: " + ", ".join(p for p in actual if actual[p] != target[p]))
    doc = (HERE / "README.md").read_text()
    parts = re.split(r"^## \d+\. ", doc, flags=re.M)[1:]
    fence = chr(96)*3
    assert parts and len(parts) == doc.count(fence+"c\n")
    last = {}
    for i, part in enumerate(parts, 1):
        intro, code = part.split(fence+"c\n")
        block = code.split(fence, 1)[0]
        assert re.findall(r"^\*\*(.+?)\*\*", intro, flags=re.M) == ["역할", "연결", "변경", "교체 범위"], i
        path, a, b, c, d = re.search(
            r"\]\(\.\./\.\./([^#]+)#L(\d+)-L(\d+)\).*?기준 (\d+)~(\d+)행", intro, re.S).groups()
        a, b, c, d = map(int, (a, b, c, d))
        assert path in target and 1 <= a <= b and 1 <= c <= d < last.get(path, 100000)
        last[path] = c
        f = dest / path
        if actual == base:
            if base[path] == digest(""):
                assert c == d == 1 and not f.exists()
                f.write_text(block)
            else:
                lines = f.read_text().splitlines(True)
                assert d <= len(lines)
                lines[c-1:d] = [block]
                f.write_text("".join(lines))
        else:
            assert "".join(f.read_text().splitlines(True)[a-1:b]) == block, (path, a, b)
    assert set(last) == set(target)
    assert all(digest((dest / p).read_text()) == target[p] for p in target)
    print(f"C-44 {len(parts)} blocks / {len(target)} files, " +
          ("saved edits" if actual == target else "guide applied to temporary copy"), flush=True)
    return dest


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Do not run with -O")
    with tempfile.TemporaryDirectory(prefix="tmr-c44-") as tmp:
        tree = materialize(Path(tmp))
        sys.exit(subprocess.call([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                  "--tb=short", *SUITES], cwd=tree / "tests",
                                 env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}))
