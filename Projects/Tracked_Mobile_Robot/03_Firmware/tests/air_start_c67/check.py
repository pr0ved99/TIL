"""PC only. Apply the C-67 guide to an isolated copy or compare five saved files."""
import argparse
import difflib
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from air_drive_c48.check import FW, render_guide, source

BASE = "6f07207a"
FILES = {"stm32_uart_mvp/Core/Src/air48.inc", "esp32_wifi_link/main/bench/link44.inc",
         "esp32_wifi_link/main/bench/bench_web.inc", "esp32_wifi_link/main/wifi_link_main.c",
         "esp32_wifi_link/main/ui/air48.inc"}


def main():
    if not __debug__:
        sys.exit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", action="store_true", help="require all saved sources to match")
    parser.add_argument("--guide-only", action="store_true")
    parser.add_argument("--focused", action="store_true", help="only C-67 cases")
    args = parser.parse_args()
    files, count = render_guide(HERE, BASE, FILES, set())
    assert count == 12
    print("C-67 guide links and all twelve blocks verified", flush=True)
    if args.installed:
        different = False
        for path, code in files.items():
            actual = source(path, None)
            if actual != code:
                different = True
                print("".join(difflib.unified_diff(code.splitlines(True), actual.splitlines(True),
                                                   "C-67/" + path, "disk/" + path, n=2)))
        if different:
            sys.exit("Saved source differs from C-67")
        print("All saved sources match the guide", flush=True)
    if args.guide_only:
        return
    with TemporaryDirectory(prefix="tmr-c67-") as tmp:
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
        suites = ["air_start_c67/selection_cases.py"]
        if not args.focused:
            suites += ["air_stop_c64/cases.py", "air_drive_c48", "air_link_c44", "history_c47",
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
