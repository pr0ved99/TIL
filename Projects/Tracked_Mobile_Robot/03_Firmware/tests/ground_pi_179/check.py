"""Read-only GD1 guide check. Exercise host copies only, no MCU builds or device I/O."""
import argparse
import difflib
from functools import lru_cache
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from archived_guide import read_guide  # noqa: E402

FW = HERE.parents[1]
BASE = "05da6cbb"
NEW = "stm32_uart_mvp/Core/Src/ground179.inc"


@lru_cache(None)
def original(path):
    return tuple(subprocess.check_output(
        ["git", "show", BASE + ":./" + path], cwd=FW, text=True).splitlines(True))


def check_before(history, path, start, end, number):
    labels = re.findall(r"^\*\*(.+?)\*\*[^\S\n]+\S", history, re.M)
    assert labels == ["기존 코드", "변경 판단"], f"Missing explanation at {number}"
    before, reason = history.split("**변경 판단**")
    blocks = re.findall(r"^```c\n(.*?)^```\n", before, re.M | re.S)
    assert "```" not in reason and len(blocks) == before.count("```c\n")
    if path == NEW:
        refs = re.findall(r"^비교용 발췌 · \[[^\]]+\]\(\.\./\.\./([^#]+)#L(\d+)-L(\d+)\)", before, re.M)
        assert len(refs) == 3, "Expected excerpts for start, PI and settling"
    else:
        refs = [(path, start, end)]
    assert len(blocks) == len(refs), f"Incorrect original block count at {number}"
    for block, (file, first, last) in zip(blocks, refs):
        source = original(file)
        assert 1 <= int(first) <= int(last) <= len(source)
        assert block == "".join(source[int(first)-1:int(last)]), (number, file, first, last)


def render():
    hashes = dict(line.split(maxsplit=1)[::-1] for line in (HERE/"hashes.txt").read_text().splitlines())
    assert len(hashes) == 15 and NEW in hashes
    doc = read_guide(HERE / "README.md", BASE)
    sections = re.split(r"^## (\d+)\. ", doc, flags=re.M)[1:]
    assert len(sections) == 2 * doc.count("### 교체 코드 · 입력용\n") == 148
    lines, limit = {}, {}
    for index, (num, section) in enumerate(zip(sections[::2], sections[1::2]), 1):
        assert int(num) == index
        history, replacement = section.split("### 교체 코드 · 입력용\n\n")
        note, code = replacement.split("```c\n")
        text = code.split("```", 1)[0]
        assert text.endswith("\n")
        assert re.findall(r"^\*\*(.+?)\*\*", note, re.M) == ["역할", "연결", "변경", "교체 범위"]
        if f"`{NEW}`" in note:
            path, start, end = NEW, 1, 1
            assert "빈 파일 기준 1~1행" in note and "air48.inc#L23-L23" in note
        else:
            path, a, b, c, d = re.search(
                r"\]\(\.\./\.\./([^#]+)#L(\d+)-L(\d+)\) 기준 (\d+)~(\d+)행", note).groups()
            assert (a, b) == (c, d)
            start, end = int(a), int(b)
        assert path in hashes and 1 <= start <= end < limit.get(path, 100000)
        check_before(history, path, start, end, index)
        limit[path] = start
        if path not in lines:
            lines[path] = [""] if path == NEW else list(original(path))
        assert end <= len(lines[path])
        lines[path][start-1:end] = [text]
    files = {path: "".join(body) for path, body in lines.items()}
    assert files.keys() == hashes.keys()
    for path, body in files.items():
        assert hashlib.sha256(body.encode()).hexdigest() == hashes[path], path
    return files, len(sections)//2


def main():
    if not __debug__:
        sys.exit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", action="store_true", help="require all saved sources to match")
    parser.add_argument("--guide-only", action="store_true")
    parser.add_argument("--focused", action="store_true", help="only the pivot cases")
    args = parser.parse_args()
    files, count = render()
    print(f"Verified {count} GND179 blocks and {len(files)} files", flush=True)
    if args.installed:
        different = False
        for path, code in files.items():
            actual = (FW/path).read_text() if (FW/path).is_file() else ""
            if actual != code:
                different = True
                print("".join(difflib.unified_diff(code.splitlines(True), actual.splitlines(True),
                                                   "GND179/" + path, "disk/" + path, n=2)))
        if different:
            sys.exit("Saved source differs from GND179")
        print("All saved sources match the guide", flush=True)
    if args.guide_only:
        return
    with TemporaryDirectory(prefix="tmr-179-") as tmp:
        root = FW
        if not args.installed:
            top = Path(subprocess.check_output(["git", "rev-parse", "--show-toplevel"], cwd=FW, text=True).strip())
            root = Path(tmp) / FW.relative_to(top)
            for part in ("stm32_uart_mvp/Core", "esp32_wifi_link/main", "shared", "tests"):
                shutil.copytree(FW / part, root / part,
                                ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
            for part in ("stm32_uart_mvp/Drivers", "../assets", "../04_PC_Serial_Control",
                         "../05_ROS2_Integration"):
                (root / part).symlink_to((FW / part).resolve(), target_is_directory=True)
            for path, body in files.items():
                (root / path).write_text(body)
        suites = ["ground_pi_179/pivot_cases.py"]
        if not args.focused:
            suites += ["air_start_c67/selection_cases.py", "air_stop_c64/cases.py", "air_drive_c48", "air_link_c44", "history_c47",
                       "sensor_link_c41/test_c41.py",
                       "../../04_PC_Serial_Control/tests/test_monitor_c46.py",
                       "../../04_PC_Serial_Control/tests/test_link_history_c47.py"]
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
        env.pop("TMR_AIR_TEST_CORE", None)
        if not args.installed:
            # C-61 reads the old firmware with git show REV:./path. Preserve
            # the project prefix even though the two PC targets live in tmp.
            env["GIT_DIR"] = subprocess.check_output(
                ["git", "rev-parse", "--absolute-git-dir"], cwd=FW, text=True).strip()
            env["GIT_WORK_TREE"] = tmp
            env["GIT_OPTIONAL_LOCKS"] = "0"
        sys.exit(subprocess.call([sys.executable, "-B", "-m", "pytest", "-q", "-p",
                                  "no:cacheprovider", "--tb=short", *suites],
                                 cwd=root / "tests", env=env))


if __name__ == "__main__":
    main()
