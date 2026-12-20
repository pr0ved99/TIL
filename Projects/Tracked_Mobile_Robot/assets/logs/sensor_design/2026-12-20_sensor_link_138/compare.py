"""Replay saved ground119 measurements against the frozen 137 PI math on the PC."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import runpy
from statistics import mean
import subprocess
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
FW = HERE.parents[3] / "03_Firmware"
REV = "6fcef49433f2be351ebc8b10735b2da60b78a88d"
CORE = Path("stm32_uart_mvp/Core")
SRC = CORE / "Src/speed_controller.c"
DEF = Path("shared/ground_pi.def")
CHECK = runpy.run_path(str(HERE.with_name("2026-12-20_sensor_link_136") / "check.py"))
require = CHECK["require"]
SITES = ("air", "marble", "carpet")
# Pair each output with the next complete speed sample. Keep 47 for replay.
WINDOWS = {"early": slice(0, 16), "late": slice(16, 46), "last": slice(36, 46)}
CASES = [("base", 0, 0)] + [(f"ff+{k}", k, 0) for k in range(1, 4)] + [
    (f"i+{k}", 0, k) for k in range(1, 4)]


def read_records():
    runs = []
    excluded = []
    for batch in (134, 135, 137):
        folder = HERE.with_name(f"2026-12-20_sensor_link_{batch}")
        hashes = {line.split()[-1]: line.split()[0]
                  for line in (folder / "ARTIFACTS.sha256").read_text().splitlines()}
        for path in sorted(folder.glob("ground119-*-400cps-5s-2100ct-*.json")):
            require(sha256(path.read_bytes()).hexdigest() == hashes[path.name], path.name)
            meta, raw = CHECK["recover"](json.loads(path.read_text()))
            if meta["terminal"] != "PASS":
                excluded.append((batch, meta["surface"], meta["session"], meta["terminal"]))
                continue
            require(meta["final_zero_confirmed"], path.name)
            points = list(CHECK["replay"](path))
            require(len(points) == 94, path.name)
            for k, p in enumerate(points):
                p["batch"] = batch
                p["lag_ms"] = raw[k//2][1] - p["ms"]
                require(0 <= p["lag_ms"] < 100, path.name)
            runs.append(points)
    require(excluded == [(135, "marble", 3, "ABORTED")], "exclusions changed")
    require([sum(r[0]["surface"] == s for r in runs) for s in SITES] == [6, 5, 6],
            "wrong run count")
    require(len({(r[0]["batch"], r[0]["surface"], r[0]["session"]) for r in runs})
            == len(runs), "duplicate session")
    return runs


def materialize(tmp):
    for rel in (SRC, DEF, CORE / "Inc/speed_controller.h", CORE / "Inc/duty_trial.h",
                Path("shared/ground_pi.h"), Path("shared/speed_modes.h"),
                Path("tests/refactor_rf26/controller.c")):
        data = subprocess.check_output(["git", "show", f"{REV}:./{rel}"], cwd=FW)
        (tmp / rel).parent.mkdir(exist_ok=True, parents=True)
        (tmp / rel).write_bytes(data)
    (tmp / "main.h").write_text("#define TMR_DUTY_BENCH_ENABLED 1U\n")


def unchanged_controls(tmp, compiler):
    """Check RF-2..6 controller traces outside the 400 CPS trial."""
    subprocess.run(compiler + [tmp/SRC, tmp/"tests/refactor_rf26/controller.c", "-o", tmp/"other"],
                   check=True)
    lines = subprocess.check_output([tmp/"other"]).splitlines()
    others = [line for line in lines if not line.startswith(b"I 400 ")]
    require(len(others) == 9*47*20 + 5001 and len(lines)-len(others) == 47*20, "trace count")
    return others


def replay(runs):
    flat = [p for run in runs for p in run]
    stream = "".join(f"{l['cps']} {r['cps']}\n" for l, r in zip(flat[::2], flat[1::2]))
    with TemporaryDirectory() as name:
        tmp = Path(name)
        materialize(tmp)
        defs, src = (tmp / DEF).read_text(), (tmp / SRC).read_text()
        base, upper = "GROUND_SPEED(400, 79098)", "if (candidate_i > I_LIMIT) candidate_i = I_LIMIT;"
        require(defs.count(base) == src.count(upper) == 1, "unexpected PI code")
        compiler = ["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", tmp,
                    "-I", tmp/CORE/"Inc", "-I", tmp/CORE/"Src"]
        reference = None
        for case, ff, extra in CASES:
            # Only the positive I bound changes. The negative limit stays at -10 permille.
            (tmp / DEF).write_text(defs.replace(base, f"GROUND_SPEED(400, {79098+ff*1000})"))
            bound = ("const int32_t upper_i = (ctl->mode == SPEED_MODE_PI && goal_cps == 400 && "
                     f"right_goal_cps == 400) ? {10+extra} * SCALE : I_LIMIT;\n"
                     "        if (candidate_i > upper_i) candidate_i = upper_i;")
            (tmp / SRC).write_text(src.replace(upper, bound) if extra else src)
            controls = unchanged_controls(tmp, compiler)
            if case == "base":
                reference = controls
            require(controls == reference, f"{case} changed another control trace")
            subprocess.run(compiler + [HERE/"replay.c", "-o", tmp/"pi"], check=True)
            output = subprocess.check_output([tmp/"pi"], input=stream, text=True).splitlines()
            require(len(output)*2 == len(flat), "truncated C output")
            for line, l, r in zip(output, flat[::2], flat[1::2]):
                lp, rp, li, ri = map(int, line.split())
                for p, pwm, integral in ((l, lp, li), (r, rp, ri)):
                    require(1 <= pwm <= 100 and -10_000_000 <= integral <= (10+extra)*1_000_000,
                            f"{case} out of range")
                    if case == "base":
                        require(pwm == p["pwm_pm"] and integral == round(p["integral_pm"]*1e6),
                                "C, saved PWM or reconstructed I disagree")
                    p[case] = pwm


def avg(values):
    return round(mean(values), 4)


def measured(points):
    return dict(n=len(points), cps=avg(p["next_cps"] for p in points),
                pwm_pm=avg(p["base"] for p in points), i_pm=avg(p["integral_pm"] for p in points),
                i_max=sum(p["at_i_max"] for p in points), pwm_max=sum(p["base"] == 100 for p in points),
                clipped=sum(p["i_clipped"] for p in points))


def comparison(points, case):
    return dict(n=len(points), mean_pm=avg(p[case] for p in points),
                changed=sum(p[case] != p["base"] for p in points),
                delta_pm=avg(p[case]-p["base"] for p in points),
                at_cap=sum(p[case] == 100 for p in points),
                newly_at_cap=sum(p[case] == 100 > p["base"] for p in points),
                higher_at_or_above_goal=sum(p[case] > p["base"] and p["cps"] >= 400 for p in points))


def save(name, rows):
    with (HERE / name).open("w", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    runs = read_records()
    replay(runs)
    per_run, groups, changes = [], [], []
    for run in runs:
        for i, side in enumerate("LR"):
            for label, window in WINDOWS.items():
                points = run[i::2][window]
                p = points[0]
                per_run.append(dict(batch=p["batch"], surface=p["surface"], session=p["session"],
                                    side=side, window=label, start_ms=p["ms"], end_ms=points[-1]["ms"]+100,
                                    **measured(points)))
    save("runs.csv", per_run)
    for site in SITES:
        group = [run for run in runs if run[0]["surface"] == site]
        for label, window in WINDOWS.items():
            points = [p for run in group for i in (0, 1) for p in run[i::2][window]]
            groups.append(dict(surface=site, window=label, runs=len(group), **measured(points)))
        for label, samples in (("all", slice(0, 47)), ("late", WINDOWS["late"])):
            points = [p for run in group for i in (0, 1) for p in run[i::2][samples]]
            for case, _, _ in CASES:
                changes.append(dict(surface=site, window=label, case=case, **comparison(points, case)))
    save("windows.csv", groups)
    save("alternatives.csv", changes)
    print("PASS", len(runs), "runs,", 47*len(runs), "matched PWM pairs,", len(CASES), "C settings")
    print("PASS 8460 other control samples + 5001 ROOM goals match for each alternative")
    print("max apply lag (ms)", max(p["lag_ms"] for r in runs for p in r))


if __name__ == "__main__":
    main()
