"""Refresh the two local IntelliSense data files. No build or firmware edits."""
import argparse
import json
from pathlib import Path
import shlex
import shutil


def database(project, compiler, context):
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
    main = project / "Core/Src/main.c"
    entry, = (row for row in rows if row["file"] == str(main))
    inc = str(main.with_name("k1_runtime.inc").resolve(strict=True))
    # An open .inc can be parsed as a separate C translation unit by cpptools.
    # Only that virtual unit needs the declarations preceding its include.
    args = entry["arguments"][:-2] + ["-x", "c", "-include", str(context), "-c", inc]
    rows.append(dict(directory=str(debug), file=inc, arguments=args))
    text = main.read_text()
    start = text.index('#include "main.h"')
    end = text.index("/* USER CODE END PV */", start)
    prefix = text[start:end].rstrip()
    if "s_adc_dma_completed_blocks" not in prefix or '#include "k1_runtime.inc"' not in text[end:]:
        raise ValueError("Review main.c ADC declarations and the K1 include location")
    return rows, "/* IntelliSense only. Generated from main.c. */\n" + prefix + "\n"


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
    context = folder / "k1_runtime_context.h"
    rows, prefix = database(project, args.compiler.absolute(), context)
    folder.mkdir(exist_ok=True)
    context.write_text(prefix)
    db = folder / "compile_commands.json"
    db.write_text(json.dumps(rows, indent=2) + "\n")
    print(f"{len(rows) - 1} C files + k1_runtime.inc in {db}")


if __name__ == "__main__":
    main()
