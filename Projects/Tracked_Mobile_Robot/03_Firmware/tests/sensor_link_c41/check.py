"""Run the C-41 Markdown or the user's saved code in an isolated PC tree."""
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
NEW = "shared/sensor_pair.h"


def digest(text):
    return sha256(text.encode()).hexdigest()


def materialize(tmp):
    project = tmp / "Tracked_Mobile_Robot"
    dest = project / FW.name
    for sub in ("stm32_uart_mvp/Core", "esp32_wifi_link/main", "shared", "tests"):
        shutil.copytree(FW / sub, dest / sub, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    for sub in ("assets", "04_PC_Serial_Control", "03_Firmware/stm32_uart_mvp/Drivers",
                "03_Firmware/stm32_uart_mvp/stm32_uart_mvp.ioc"):
        (project / sub).symlink_to(FW.parent / sub)
    base, target = {}, {}
    for row in (HERE / "hashes.txt").read_text().splitlines():
        before, after, path = row.split()
        base[path], target[path] = before, after
    saved = {}
    for path in base:
        f = dest / path
        saved[path] = f.read_text() if f.is_file() else ""
    actual = {path: digest(text) for path, text in saved.items()}
    if actual not in (base, target):
        raise SystemExit("Partial or divergent edits. Check " +
                         ", ".join(k for k in actual if actual[k] != target[k]))
    guide = (HERE / "README.md").read_text()
    sections = re.split(r"^## \d+\. ", guide, flags=re.M)[1:]
    assert len(sections) == guide.count("```c\n") == 21
    last = {}
    for i, section in enumerate(sections):
        intro, body = section.split("```c\n")
        block = body.split("```", 1)[0]
        assert re.findall(r"^\*\*(.+?)\*\*", intro, flags=re.M) == ["역할", "연결", "변경", "교체 범위"]
        if i == 0:
            assert NEW in intro
            assert actual == base or saved[NEW] == block
            (dest / NEW).write_text(block)
            last[NEW] = 0
            continue
        path, a, b = re.search(r"\]\(\.\./\.\./([^#]+)#L(\d+)-L(\d+)\)", intro).groups()
        a, b = int(a), int(b)
        assert path in base and 1 <= a <= b < last.get(path, 100000)
        last[path] = a
        if actual == target:
            assert block.rstrip() in saved[path]
            continue
        file = dest / path
        lines = file.read_text().splitlines(True)
        assert all(lines[n].strip() in intro for n in (a-1, b-1))
        lines[a-1:b] = [block]
        file.write_text("".join(lines))
    assert set(last) == set(base)
    assert {p: digest((dest/p).read_text()) for p in base} == target
    print("C-41 saved edits" if actual == target else "C-41 Markdown in temporary copy", flush=True)
    return dest


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Do not run with -O")
    with tempfile.TemporaryDirectory(prefix="tmr-c41-") as tmp:
        tree = materialize(Path(tmp))
        suites = ["k1_voltage_c24", "k1_voltage_c25", "current_adc_c29", "temperature_adc_c32",
                  "sensor_drive_c38", "sensor_link_c39/cases.py", "air_sensor_c40", "sensor_link_c41/test_c41.py"]
        sys.exit(subprocess.call([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                  "--tb=short", *suites, *sys.argv[1:]], cwd=tree / "tests",
                                 env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}))
