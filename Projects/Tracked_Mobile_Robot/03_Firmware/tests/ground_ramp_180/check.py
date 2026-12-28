"""Check both versions of each GD2 guide block against Git and the saved firmware."""
from pathlib import Path
import argparse
import hashlib
import shutil
from tempfile import TemporaryDirectory
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
BASE = "496ef20c07ff6768df1ebeb33c0cc5b06b6639f2"
NEW = "stm32_uart_mvp/Core/Src/ground180.inc"


def baseline(path):
    return subprocess.check_output(["git", "show", BASE + ":./" + path],
                                   cwd=FW, text=True).splitlines(True)


def check(installed):
    doc = (HERE / "README.md").read_text()
    for link in re.findall(r"\]\((\.\./[^#)]+|[a-z_]+\.py)", doc):
        assert (HERE / link).is_file(), link
    sections = re.split(r"^## \d+\. ", doc, flags=re.M)[1:]
    assert len(sections) == 30
    digests = dict(line.split()[::-1] for line in (HERE / "hashes.txt").read_text().splitlines())
    files, limit = {}, {}
    fence = chr(96) * 3
    for section in sections:
        head, body = section.split("### 교체 코드 · 반영본\n\n")
        assert re.findall(r"^\*\*(.+?)\*\*", head, re.M) == ["기존 코드", "변경 판단"]
        assert re.findall(r"^\*\*(.+?)\*\*", body, re.M) == ["역할", "연결", "변경", "교체 범위"]
        source, a, b = re.search(BASE + r"/Projects/Tracked_Mobile_Robot/03_Firmware/"
                                 r"([^#]+)#L(\d+)-L(\d+)", head).groups()
        path, first, last = re.search(r"\]\(\.\./\.\./([^#]+)#L(\d+)-L(\d+)\)", body).groups()
        before, after = re.findall("^" + fence + "c\n(.*?)^" + fence + "\n", section, re.S | re.M)
        assert before == "".join(baseline(source)[int(a)-1:int(b)]), source
        assert path in digests
        if installed:
            assert after == "".join((FW/path).read_text().splitlines(True)[int(first)-1:int(last)]), path
        if path == NEW:
            assert "빈 파일 기준 1~1행" in body
            lines, lo, hi = [""], 1, 1
        else:
            assert source == path and f"기존 {a}~{b}행" in body
            lines, lo, hi = baseline(path), int(a), int(b)
        assert 1 <= lo <= hi < limit.get(path, len(lines)+1)
        limit[path] = lo
        files.setdefault(path, lines)[lo-1:hi] = [after]
    assert len(files) == 10 and files.keys() == digests.keys()
    for path, parts in files.items():
        assert hashlib.sha256("".join(parts).encode()).hexdigest() == digests[path], path
        if installed:
            assert "".join(parts) == (FW/path).read_text(), path
    print(f"GD2 guide matches {len(files)} files in {len(sections)} blocks", flush=True)
    return files


def simulate(files):
    # Replay the guide even if the two target builds have not been committed.
    with TemporaryDirectory(prefix="tmr-gd2-") as tmp:
        root = Path(tmp) / "03_Firmware"
        for path in ("shared", "stm32_uart_mvp/Core", "esp32_wifi_link/main", "tests"):
            shutil.copytree(FW/path, root/path, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        for path in ("stm32_uart_mvp/Drivers", "../assets", "../04_PC_Serial_Control", "../05_ROS2_Integration"):
            (root/path).symlink_to((FW/path).resolve(), target_is_directory=True)
        for path, parts in files.items():
            (root/path).write_text("".join(parts))
        subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        "--tb=short", "tests/ground_ramp_180/ramp_cases.py"], cwd=root, check=True)


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-guide", action="store_true", help="run PC tests from the guide in a temporary directory")
    args = parser.parse_args()
    files = check(not args.from_guide)
    if args.from_guide:
        simulate(files)
