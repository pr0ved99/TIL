"""Run the C-62 Markdown candidate in a private PC fixture or compare both saved files."""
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

BASE = "f591db29"
FILES = ("stm32_uart_mvp/Core/Src/air48.inc", "stm32_uart_mvp/Core/Src/main.c")


def copy_core(root, files):
    """Copy only the controller Core. Existing driver and shared headers are read-only inputs."""
    core = root / "stm32_uart_mvp/Core"
    shutil.copytree(FW / "stm32_uart_mvp/Core", core)
    for folder in ("shared", "stm32_uart_mvp/Drivers"):
        (root / folder).symlink_to(FW / folder, target_is_directory=True)
    for name in FILES:
        (root / name).write_text(files[name])
    return core


def main():
    if not __debug__:
        sys.exit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--installed", action="store_true", help="check user-entered source, without building")
    parser.add_argument("--guide-only", action="store_true")
    args = parser.parse_args()
    files, count = render_guide(HERE, BASE, set(FILES), set())
    assert count == 6
    print("C-62 guide ranges and links verified, 6 blocks", flush=True)
    if args.installed:
        mismatch = False
        for name, body in files.items():
            actual = source(name, None)
            if actual != body:
                mismatch = True
                print("".join(difflib.unified_diff(body.splitlines(True), actual.splitlines(True),
                                                   "C-62/"+name, "disk/"+name, n=2)))
        if mismatch:
            sys.exit("C-62 source differs")
        print("Both source files match C-62", flush=True)
    if args.guide_only:
        return
    with TemporaryDirectory(prefix="tmr-c62-") as temp:
        core = FW / "stm32_uart_mvp/Core" if args.installed else copy_core(Path(temp), files)
        env = dict(os.environ, TMR_AIR_TEST_CORE=str(core), PYTHONDONTWRITEBYTECODE="1")
        print("PC native tests on", core, flush=True)
        subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                        "--tb=short", "air_drive_c48", "air_coast_c62/cases.py",
                        "../../04_PC_Serial_Control/tests/test_monitor_c46.py"],
                       cwd=HERE.parent, env=env, check=True)


if __name__ == "__main__":
    main()
