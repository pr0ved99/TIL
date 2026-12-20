"""Host-only checks. --guide tests the Markdown block in isolation. Default reads the saved source."""
import argparse
import hashlib
from pathlib import Path
import re
import runpy
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
FW = HERE.parents[1]
PRIOR = FW.parent / "assets/logs/sensor_design/2026-12-20_sensor_link_138"
CHECK = runpy.run_path(str(PRIOR / "compare.py"))
SRC, CORE = CHECK["SRC"], CHECK["CORE"]


def guide_source(base):
    block, = re.findall(r"^```c\n(.*?)^```$", (HERE/"README.md").read_text(), re.M | re.S)
    lines = base.splitlines(keepends=True)
    assert lines[225].strip() == "int64_t integral = ctl->integral[i];"
    assert lines[228].strip() == "if (candidate_i < -I_LIMIT) candidate_i = -I_LIMIT;"
    lines[225:229] = [block]
    return "".join(lines)


def verify_pi(tmp, guide):
    CHECK["materialize"](tmp)
    source = guide_source((tmp/SRC).read_text()) if guide else (FW/SRC).read_text()
    print("Input:", "Markdown guide" if guide else "saved STM32 source")
    print("Source SHA-256:", hashlib.sha256(source.encode()).hexdigest())
    cc = ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", tmp,
          "-I", tmp/CORE/"Inc", "-I", tmp/CORE/"Src"]
    reference = CHECK["unchanged_controls"](tmp, cc)
    for rel in ("shared", CORE/"Inc"):
        for path in (tmp/rel).iterdir():
            assert path.read_bytes() == (FW/path.relative_to(tmp)).read_bytes(), path
    (tmp/SRC).write_text(source)
    subprocess.run([*cc, HERE/"limits.c", "-o", tmp/"limits"], check=True)
    subprocess.run([tmp/"limits"], check=True)
    assert CHECK["unchanged_controls"](tmp, cc) == reference
    print("PASS 8460 other control samples + 5001 ROOM goals unchanged")

    runs = CHECK["read_records"]()
    CHECK["replay"](runs)
    pairs = [(l, r) for run in runs for l, r in zip(run[::2], run[1::2])]
    stream = "".join(f"{l['cps']} {r['cps']}\n" for l, r in pairs)
    subprocess.run([*cc, PRIOR/"replay.c", "-o", tmp/"replay"], check=True)
    output = subprocess.check_output([tmp/"replay"], input=stream, text=True).splitlines()
    assert len(pairs) == len(output) == 799
    for (l, r), line in zip(pairs, output):
        lp, rp, li, ri = map(int, line.split())
        assert (lp, rp) == (l["i+2"], r["i+2"]), (l["batch"], l["session"], l["n"])
        assert all(-10_000_000 <= i <= 12_000_000 for i in (li, ri))
    print("PASS 17 recorded inputs, 799 PWM pairs match the 138 i+2 candidate")


def ground_checks(controller):
    # 133 invokes the native C compiler with the original Path. Only substitute
    # the temporary, already-tested controller. Preserve all its fixtures.
    sys.path.insert(0, str(HERE.parent/"ground_pi_133"))
    import check133
    native = subprocess.run
    compiled = False

    def host(args, *rest, **kwargs):
        nonlocal compiled
        if FW/SRC in args:
            args = [controller if arg == FW/SRC else arg for arg in args]
            compiled = True
        return native(args, *rest, **kwargs)

    with patch.object(subprocess, "run", host), patch.object(sys, "argv", ["check133.py"]):
        check133.main()
    assert compiled, "133 fixture did not compile candidate"
    print("PASS ground_pi_133 regression")


if __name__ == "__main__":
    if not __debug__:
        sys.exit("Run without -O")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--guide", action="store_true")
    args = parser.parse_args()
    with TemporaryDirectory() as temp:
        work = Path(temp)
        verify_pi(work, args.guide)
        ground_checks(work/SRC)
