"""Validate C-45 in place or apply its guide to a disposable C-44.1 tree."""
from hashlib import sha256
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
MAIN = Path("stm32_uart_mvp/Core/Src/main.c")


def materialize():
    doc = (HERE / "README.md").read_text()
    before, after = re.findall(r"`([0-9a-f]{64})`", doc)
    text = (FW / MAIN).read_text()
    digest = sha256(text.encode()).hexdigest()
    if digest == after:
        return text, "saved"
    if digest != before:
        raise SystemExit("Unexpected main.c. Review the edits before testing this revision.")
    rows = text.splitlines(True)
    sections = re.split(r"^## \d+\. ", doc, flags=re.M)[1:]
    for section in sections:
        intro, code = section.split("```c\n")
        a, b = map(int, re.search(r"기준 (\d+)~(\d+)행", intro).groups())
        rows[a-1:b] = [code.split("```", 1)[0]]
    result = "".join(rows)
    if sha256(result.encode()).hexdigest() != after:
        raise SystemExit("Guide does not reconstruct the saved main.c")
    return result, "guide on temporary copy"


if __name__ == "__main__":
    source, kind = materialize()
    with tempfile.TemporaryDirectory(prefix="tmr-c45-") as tmp:
        dest = Path(tmp) / "Tracked_Mobile_Robot" / FW.name
        for part in ("stm32_uart_mvp/Core", "shared", "tests"):
            shutil.copytree(FW / part, dest / part,
                            ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
        for part in ("assets", "03_Firmware/stm32_uart_mvp/Drivers", "03_Firmware/stm32_uart_mvp/stm32_uart_mvp.ioc"):
            (dest.parent / part).symlink_to(FW.parent / part)
        (dest / MAIN).write_text(source)
        print("C-45", kind, flush=True)
        sys.exit(subprocess.call([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                                  "--tb=short", "imu_c45"], cwd=dest / "tests"))
