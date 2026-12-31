"""Refresh local IntelliSense commands and include contexts without building."""
import argparse
import json
from pathlib import Path
import shlex
import shutil


def inc_contexts(src, uart_args):
    """Provide the declarations before each active include, outermost first."""
    main = (src / "main.c").read_text()
    start = main.index('#include "main.h"')
    end = main.index("/* USER CODE END PV */", start)
    prefix = main[start:end].rstrip()
    if "s_adc_dma_completed_blocks" not in prefix or '#include "k1_runtime.inc"' not in main[end:]:
        raise ValueError("Review main.c ADC declarations and the K1 include location")
    yield "main.c", "k1_runtime.inc", "k1_runtime_context.h", prefix

    gd2 = "-DTMR_GROUND180_ENABLED=1" in uart_args
    pivot = gd2 or "-DTMR_GROUND181_ENABLED=1" in uart_args or "-DTMR_GROUND179_ENABLED=1" in uart_args
    track = "-DTMR_TRACK183_ENABLED=1" in uart_args
    axes = pivot or track or "-DTMR_AIR182_ENABLED=1" in uart_args
    drive = axes or "-DTMR_AIR48_ENABLED=1" in uart_args
    parent = "uart_mvp_protocol.c"
    previous = ""
    for enabled, child, header, guard in (
        (drive, "drive_supervisor.inc", "uart_before_supervisor.h",
         "#if TMR_K1_RUNTIME_ENABLED && TMR_SENSOR_LINK_BENCH_ENABLED\n#if TMR_DRIVE_LINK_ENABLED"),
        (axes, "drive_motion_monitor.inc", "supervisor_before_motion.h", "#if TMR_AXIS_CONTROL_ENABLED"),
        (track, "track_controller.inc", "motion_before_controller.h",
         '#if TMR_GROUND180_ENABLED\n#include "ground180.inc"\n#elif TMR_TRACK183_ENABLED') if track else
        (gd2, "ground180.inc", "motion_before_ground180.h", "#if TMR_GROUND180_ENABLED"),
    ):
        if not enabled:
            break
        # Stop before the opening guard, so each generated header is balanced.
        prefix, marker, _ = (src / parent).read_text().partition(f'{guard}\n#include "{child}"')
        if not marker:
            raise ValueError(f"Review {parent} guard and include for {child}")
        yield "uart_mvp_protocol.c", child, header, previous + prefix.rstrip()
        previous = f'#include "{header}"\n'
        parent = child

    if track:
        # The DV1 runtime is a sibling of the motion monitor. It needs the full
        # controller plus the safety declaration, but must not include itself.
        supervisor = (src / "drive_supervisor.inc").read_text()
        prefix, marker, rest = supervisor.partition('#include "drive_runtime.inc"')
        if not marker or not rest.startswith("\n#endif"):
            raise ValueError("Review drive_runtime.inc guard in drive_supervisor.inc")
        context = '#include "uart_before_supervisor.h"\n' + prefix + '#endif'
        yield "uart_mvp_protocol.c", "drive_runtime.inc", "supervisor_before_runtime.h", context


def database(project, compiler, folder):
    # Read CubeIDE's generated per-directory compiler flags, not the ROS profile.
    debug = project / "Debug"
    rows = []
    for makefile in sorted(debug.rglob("subdir.mk")):
        lines = makefile.read_text().splitlines()
        recipe = next((s for s in lines if s.strip().startswith('arm-none-eabi-gcc "$<"')), None)
        if not recipe:
            continue
        flags = []
        for arg in shlex.split(recipe):
            if arg.startswith("-I"):
                flags.append("-I" + str((debug / arg[2:]).resolve(strict=True)))
            elif arg.startswith(("-m", "-std=", "-D", "-O")):
                flags.append(arg)
        for line in lines:
            name = line.strip().rstrip("\\").strip()
            if name.startswith("../") and name.endswith(".c"):
                source = str((debug / name).resolve(strict=True))
                rows.append(dict(directory=str(debug), file=source,
                                 arguments=[str(compiler), *flags, "-c", source]))
    src = project / "Core/Src"
    commands = {Path(r["file"]): r["arguments"][:-2] for r in rows}
    contexts = {}
    for owner, child, header, prefix in inc_contexts(src, commands[src / "uart_mvp_protocol.c"]):
        inc = str((src / child).resolve(strict=True))
        context = folder / header
        contexts[context] = f"/* IntelliSense only. Generated for {child}. */\n{prefix}\n"
        # Only the virtual .inc unit gets a forced include. Resolve the copied
        # source's relative #includes from Core/Src, not the .vscode directory.
        args = [*commands[src / owner], f"-I{src}", "-x", "c", "-include", str(context), "-c", inc]
        rows.append(dict(directory=str(debug), file=inc, arguments=args))
    return rows, contexts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, default=shutil.which("arm-none-eabi-gcc"),
                        help="absolute path to the CubeIDE arm-none-eabi-gcc executable")
    parser.add_argument("--workspace", type=Path, default=Path.cwd(),
                        help="open VS Code folder, normally the TIL repository root")
    args = parser.parse_args()
    if not args.compiler or not args.compiler.is_file():
        parser.error("provide the path to arm-none-eabi-gcc with --compiler")
    workspace = args.workspace.resolve()
    project = Path(__file__).resolve().parents[1] / "stm32_uart_mvp"
    if not project.is_relative_to(workspace) or not (workspace / ".vscode").is_dir():
        parser.error("select the open workspace containing stm32_uart_mvp and .vscode")
    folder = workspace / ".vscode/tmr-stm32"
    rows, contexts = database(project, args.compiler.absolute(), folder)
    folder.mkdir(exist_ok=True)
    for context, prefix in contexts.items():
        context.write_text(prefix)
    db = folder / "compile_commands.json"
    db.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"{len(rows) - len(contexts)} C files + {len(contexts)} .inc files in {db}")


if __name__ == "__main__":
    main()
