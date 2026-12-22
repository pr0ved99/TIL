"""Run the STM32 sensor-link bench's saved user sections and UART code on the PC."""
import argparse
from contextlib import contextmanager
import hashlib
import shutil
from pathlib import Path
import re
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
CORE = HERE.parent / "stm32_uart_mvp/Core"
MODULES = ("uart_frame_parser", "ring_buffer", "distance_move", "drive_command_mapper",
           "encoder_speed", "motor_output", "uart_mvp_protocol")


def copy_parser_headers(core, target):
    """The trial decoder shares uart_frame_parser.c, even in normal drive builds."""
    if '#include "duty_uart.h"' in (core / 'Src/uart_frame_parser.c').read_text():
        for name in ('duty_uart.h', 'duty_trial.h'):
            shutil.copyfile(core / 'Inc' / name, target / name)


def section(source, name):
    start = f"/* USER CODE BEGIN {name} */"
    end = f"/* USER CODE END {name} */"
    assert source.count(start) == source.count(end) == 1, name
    return source.split(start)[1].split(end)[0]


def apply_guide(core, dest):
    """Apply only the listed source ranges to a temporary copy of the pre-edit files."""
    original = {
        "Inc/main.h": "b3ed4dc51931c3e0cf168130070f5d749e7a3f9860673b2f57821ef8e803b71b",
        "Src/uart_mvp_protocol.c": "194b81b51e004f7c4a62bf96662b9ae8b9783aa244d6e25879ff92d9296369e2",
        "Src/main.c": "083eca73b5d0bce5326ad0bd7c64c62b8c17515643e5f95e442fd86602485f8a",
    }
    for folder in ("Src", "Inc"):
        shutil.copytree(core / folder, dest / folder)
    for name, expected in original.items():
        text = (dest / name).read_text(encoding="utf-8")
        if hashlib.sha256(text.encode()).hexdigest() != expected:
            raise SystemExit(f"{name} changed. Omit --candidate to test the saved files.")
    guide = (HERE / "stm32_sensor_link_bench_ko.md").read_text(encoding="utf-8")
    blocks = re.findall(r"^### \d+\. \[([^ ]+) (\d+)(?:~(\d+))?행\][^\n]*\n"
                        r"\n[^\n]+\n\n\x60{3}c\n(.*?)\n\x60{3}$", guide, re.M | re.S)
    assert len(blocks) == 14
    previous = {}
    for name, start, end, code in blocks:
        lo, hi = int(start), int(end or start)
        if name not in original or not 1 <= lo <= hi < previous.get(name, 10000):
            raise ValueError("Unexpected guide location or ordering")
        path = dest / name
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        lines[lo - 1:hi] = [code + "\n"]
        path.write_text("".join(lines), encoding="utf-8")
        previous[name] = lo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--core", type=Path, default=CORE, help="STM32 Core source directory")
    parser.add_argument("--cc", default="cc", help="native host C compiler")
    parser.add_argument("--candidate", action="store_true", help="try the guide on a temporary copy")
    args = parser.parse_args()
    with tempfile.TemporaryDirectory(prefix="tmr-link-input-") as work:
        core = args.core
        if args.candidate:
            core = Path(work) / "Core"
            apply_guide(args.core, core)
        print("Native PC mock", "guide" if args.candidate else "saved", flush=True)
        run(core, args.cc)


BASE_CASES = ("normal", "busy", "timeout", "bus_error", "oversize", "mismatch",
              "silent", "boot_fail", "wrap", "delayed", "estop", "multi")


@contextmanager
def native_fixture(core, cc):
    source = (core / "Src/main.c").read_text(encoding="utf-8")
    header = (core / "Inc/main.h").read_text(encoding="utf-8")
    assert re.search(r"^#define\s+TMR_SENSOR_LINK_BENCH_ENABLED\s+1U\s*$", header, re.M)
    for name in ("TMR_ADC_BENCH_ENABLED", "MOTOR_OUTPUT_PIN_TEST_ENABLED",
                 "MOTOR_FAULT_INJECTION_TEST_ENABLED"):
        assert re.search(rf"^#define\s+{name}\s+0U\s*$", source + "\n" + header, re.M), name
    protocol = (core / "Src/uart_mvp_protocol.c").read_text(encoding="utf-8")
    assert not re.search(r"^#define\s+UART_MVP_\w*TEST_ENABLED\s+[1-9]", protocol, re.M)
    for vector in ("I2C1_EV_IRQHandler", "I2C1_ER_IRQHandler"):
        definitions = sum(len(re.findall(rf"\bvoid\s+{vector}\s*\(", p.read_text(encoding="utf-8")))
                          for p in (core / "Src").glob("*.c"))
        assert definitions == 1, vector

    with tempfile.TemporaryDirectory(prefix="tmr-sensor-link-") as temp:
        # Preserve the ../../../shared includes used by the real Core/Src modules.
        workspace = Path(temp)
        root = workspace / "stm32_uart_mvp/Core/Src"
        root.mkdir(parents=True)
        shared = core.resolve().parents[1] / "shared"
        shutil.copytree(shared if shared.is_dir() else HERE.parent / "shared", workspace / "shared")
        (root / "stm32f4xx_hal.h").touch()
        (root / "main.h").write_text(header, encoding="utf-8")
        copy_parser_headers(core, root)
        for module in MODULES:
            for directory, suffix in (("Src", ".c"), ("Inc", ".h")):
                path = core / directory / (module + suffix)
                (root / path.name).write_bytes(path.read_bytes())
        # The generator closes the while loop inside section 3.
        loop = section(source, "3").rstrip()
        assert loop.endswith("}")
        for label, content in (
            ("functions", "\n".join(section(source, x) for x in ("Includes", "PD", "PV", "PFP", "0", "4"))),
            ("start", section(source, "1") + section(source, "2")),
            ("step", loop[:-1]),
        ):
            (root / (label + ".inc")).write_text(content, encoding="utf-8")
        binary = root / "pc-test"
        fixture = HERE / "sensor_link_host_fixture.c"
        extra = []
        if re.search(r"^#define\s+TMR_K1_RUNTIME_ENABLED\s+1U\b", header, re.M):
            (root / "stm32f4xx_ll_adc.h").touch()
            for path in ("Inc/k1_voltage.h", "Src/k1_runtime.inc"):
                shutil.copyfile(core / path, root / Path(path).name)
            extra = ["-I", HERE / "k1_voltage_c24", core / "Src/k1_voltage.c",
                     "-fsanitize=undefined", "-fno-sanitize-recover=all"]
        subprocess.run([cc, "-std=c11", "-Wall", "-Werror", "-I", root,
                        fixture, *extra, "-o", binary], check=True, timeout=20)
        yield binary


def run(core, cc):
    with native_fixture(core, cc) as binary:
        for case in BASE_CASES:
            subprocess.run([binary, case], check=True, timeout=5, cwd=binary.parent)


if __name__ == "__main__":
    main()
