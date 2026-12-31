"""Reconstruct the C-48 firmware files from the guide and run only the PC tests."""
import argparse
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from archived_guide import read_guide  # noqa: E402

FW = HERE.parents[1]
BASE = "597f7d5c"
NEW = {
    "esp32_wifi_link/main/ui/air48.inc",
    "shared/air48.h",
    "stm32_uart_mvp/Core/Src/air48.inc",
    "stm32_uart_mvp/Core/Src/air48_port.h",
}
FILES = NEW | {
    "esp32_wifi_link/main/bench/bench_owner.inc",
    "esp32_wifi_link/main/bench/bench_web.inc",
    "esp32_wifi_link/main/bench/bench_ws_parser.inc",
    "esp32_wifi_link/main/bench/link44.inc",
    "esp32_wifi_link/main/ui/duty_page.inc",
    "esp32_wifi_link/main/ui/k1_panel.inc",
    "esp32_wifi_link/main/wifi_link_main.c",
    "shared/link44.h",
    "shared/sensor_pair.h",
    "stm32_uart_mvp/Core/Src/k1_runtime.inc",
    "stm32_uart_mvp/Core/Src/main.c",
    "stm32_uart_mvp/Core/Src/uart_mvp_protocol.c",
}
TESTS = [
    "k1_voltage_c24", "k1_voltage_c25", "current_adc_c29", "temperature_adc_c32",
    "sensor_drive_c38", "sensor_link_c39/cases.py", "air_sensor_c40", "sensor_link_c41/test_c41.py",
    "air_owner_c42", "air_link_c43", "air_link_c44", "imu_c45", "history_c47", "air_drive_c48",
    "../../04_PC_Serial_Control/tests/test_monitor_c46.py",
    "../../04_PC_Serial_Control/tests/test_link_history_c47.py",
]


def source(path, ref):
    if ref is None:
        return (FW/path).read_text()
    return subprocess.check_output(["git", "show", ref+":./"+path], cwd=FW, text=True)


def render_guide(folder, base, paths, new):
    """Apply the numbered replacements in memory, including their destination checks."""
    revision = {
        "air_drive_c48": "e60d9b2f", "air_adc_c55": "962a00a6", "air_coast_c62": "9c3dd50b",
        "air_stop_c64": "29daa81d", "air_start_c67": "39e3a544",
    }[folder.name]
    doc = read_guide(folder / "README.md", revision)
    locations = []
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
        assert path in paths and 1 <= c <= d < limit.get(path, 100000) and 1 <= a <= b
        limit[path] = c
        if path not in files:
            files[path] = [""] if path in new else source(path, base).splitlines(True)
        assert len(files[path]) >= d
        files[path][c-1:d] = [block]
        locations.append((path, a, b, block))
    assert set(files) == paths
    result = {path: "".join(lines) for path, lines in files.items()}
    for path, a, b, block in locations:
        assert "".join(result[path].splitlines(True)[a-1:b]) == block, path
    return result, len(sections)


def check_guide(folder=HERE, base=BASE, paths=FILES, new=NEW, revision="950eb31a", label="C-48"):
    files, count = render_guide(folder, base, paths, new)
    for path, body in files.items():
        assert body == source(path, revision), path
    print(f"{count} {label} blocks verified against {base} and {len(files)} files ({revision or 'working tree'})", flush=True)


def main(current=None):
    if not __debug__:
        sys.exit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide-only", action="store_true")
    args = parser.parse_args()
    check_guide()
    if current:
        current()
    if not args.guide_only:
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        sys.exit(subprocess.call([sys.executable, "-B", "-m", "pytest", "-q", "-p",
                                  "no:cacheprovider", "--tb=short", *TESTS], cwd=FW/"tests", env=env))


if __name__ == "__main__":
    main()
