"""SENSOR-LINK 140. Offline carpet runs with the two frozen STM32 control laws."""
import csv
from hashlib import sha256
import json
from pathlib import Path
import runpy
from statistics import mean
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
PRIOR = HERE.with_name("2026-12-20_sensor_link_138")
REF = runpy.run_path(str(PRIOR/"compare.py"))
recover, require = (REF["CHECK"][name] for name in ("recover", "require"))
CURRENT = "ae86f0b459039a52282d68e30711735588816771"
BOOTS = {135: 1684723744, 137: 2410002501, 140: 2104258571}
SIDES = ("left", "right")


def read_run(path, batch, session):
    data = json.loads(path.read_bytes())
    m, rows = recover(data)
    require((m["surface"], m["boot"], m["session"], m["selection"], m["ui"],
             m["goal"], m["seconds"], m["limit"], m["terminal"], m["final_zero_confirmed"],
             len(rows)) == ("carpet", BOOTS[batch], session, 1, 133, 400, 5, 2100, "PASS", True, 47),
            path.name)
    require(all(b[0]-a[0] == 100 for a,b in zip(rows, rows[1:])), "cadence")
    tel = [t for _,t in data["telemetry"]]
    require(all(t["startup_state"] == "READY" and t["stm_connected"] and not t["stm_stale"]
                and t["encoder_valid"] and t["err"] == t["drop"] == 0 for t in tel), path.name)
    active = [i for i,t in enumerate(tel) if t["left_pwm"] or t["right_pwm"]]
    require(active and active == list(range(active[0], active[-1]+1)), "output discontinuity")
    require(tel[active[0]]["left_pwm"] == tel[active[0]]["right_pwm"] == 90, "startup")
    require(all(t["state"] == "ARMED" and t["encoder_arm_valid"] and
                t["encoder_arm_seq"] == m["arm"] and 0 < t["left_pwm"] <= 100 and
                0 < t["right_pwm"] <= 100 for t in tel[active[0]:active[-1]+1]), "active")
    tail = tel[active[-1]+1:]
    require(tail and tail[-1]["state"] == "DISARMED" and tail[-1]["reason"] == "DISARM"
            and tail[-1]["left_cps"] == tail[-1]["right_cps"] == 0, "final state")
    zero = next(t for t in tail if t["left_cps"] == t["right_cps"] == 0)
    counts = [[int(t[s+"_count"]) for s in SIDES] for t in (tel[0], tel[-1])]
    late = [t["stm_t_ms"]-m["first_ms"]-5000 for t in (tail[0],zero)]
    info = dict(batch=batch, session=session, boot=m["boot"], file=path.name,
                sha256=sha256(path.read_bytes()).hexdigest(), arm=m["arm"], result=m["terminal"],
                first_ms=m["first_ms"], reports=len(rows), terminal_index=data["states"][-1][1]["index"],
                final_zero=m["final_zero_confirmed"], telemetry_packets=len(tel),
                battery_available=any(t["battery_available"] for t in tel), initial_counts=counts[0],
                final_counts=counts[1], delta_counts=[b-a for a,b in zip(*counts)],
                first_pwm_zero_report_after_deadline_ms=late[0],
                first_cps_zero_report_after_deadline_ms=late[1])
    return info, rows


def compute(source, stream, tmp):
    core = tmp/REF["CORE"]
    (tmp/REF["SRC"]).write_bytes(source)
    subprocess.run(["cc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-I", tmp,
                    "-I", core/"Inc", "-I", core/"Src", PRIOR/"replay.c", "-o", tmp/"pi"], check=True)
    output = subprocess.check_output([tmp/"pi"], input=stream, text=True).splitlines()
    require(len(output) == 9*47, "incomplete control replay")
    return [tuple(map(int, row.split())) for row in output]


def replay(runs):
    stream = "".join(f"{r[2]} {r[3]}\n" for _,rows in runs for r in rows)
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        REF["materialize"](tmp)
        old = compute((tmp/REF["SRC"]).read_bytes(), stream, tmp)
        source = subprocess.check_output(["git", "show", f'{CURRENT}:./{REF["SRC"]}'], cwd=REF["FW"])
        build = json.loads((REF["FW"]/"tests/ground_pi_139/build.json").read_text())
        require(sha256(source).hexdigest() == build["source"]["sha256"], "revision")
        new = compute(source, stream, tmp)
    records = []
    for k, (run, rows) in enumerate(runs):
        recent = run["batch"] == 140
        run["limit_pm"] = 12 if recent else 10
        for i, (ms, at, l, r, lp, rp) in enumerate(rows):
            a, b = old[k*47+i], new[k*47+i]
            applied = b if recent else a
            require(applied[:2] == (lp,rp), (run["file"], i))
            records.append(dict(batch=run["batch"], session=run["session"], n=i+1, ms=ms,
                                applied_ms=at, cps_L=l, cps_R=r, pwm_L=lp, pwm_R=rp,
                                limit_pm=run["limit_pm"], i_L=applied[2]/1e6, i_R=applied[3]/1e6,
                                pwm10_L=a[0], pwm10_R=a[1], pwm12_L=b[0], pwm12_R=b[1]))
    return records


def avg(values):
    return round(mean(values), 4)


def summarize(records):
    out = {"runs":len(records)//47, "pwm_samples":2*len(records),
           "pwm_max":sum(p["pwm_"+s] == 100 for p in records for s in "LR"),
           "i_max":sum(p["i_"+s] == p["limit_pm"] for p in records for s in "LR"),
           "pairs_different":sum(any(p["pwm10_"+s] != p["pwm12_"+s] for s in "LR") for p in records),
           "outputs_different":sum(p["pwm10_"+s] != p["pwm12_"+s] for p in records for s in "LR")}
    # Match PWM i and reconstructed I i with the encoder window ending at sample i+1.
    for label, start in [("full",1),("early",1),("late",17),("last",37)]:
        stop = 16 if label == "early" else 46
        pwm = [p for p in records if start <= p["n"] <= stop]
        motion = [p for p in records if start < p["n"] <= stop+1]
        cps = [p["cps_"+s] for p in motion for s in "LR"]
        values = [p["pwm_"+s] for p in pwm for s in "LR"]
        out[label] = dict(n=len(cps), cps=avg(cps), left=avg(cps[::2]), right=avg(cps[1::2]),
                          mae=avg(abs(v-400) for v in cps), peak_cps=max(cps), min_cps=min(cps),
                          gap=avg(abs(p["cps_L"]-p["cps_R"]) for p in motion),
                          pwm_pm=avg(values), pwm_max=values.count(100),
                          i_max=sum(p["i_"+s] == p["limit_pm"] for p in pwm for s in "LR"),
                          same_input_delta_pm=avg(p["pwm12_"+s]-p["pwm10_"+s] for p in pwm for s in "LR"))
    return out


def main(inbox):
    runs = []
    for batch, boot in BOOTS.items():
        folder = inbox if batch == 140 else HERE.with_name(f"2026-12-20_sensor_link_{batch}")
        for session in ([1,2,3] if batch == 140 else [4,5,6]):
            name = f"ground119-carpet-400cps-5s-2100ct-{boot}-{session}-1.json"
            runs.append(read_run(folder/name, batch, session))
    records = replay(runs)
    for k, (run, _) in enumerate(runs):
        run.update(summarize(records[k*47:k*47+47]))
    groups = {str(b):summarize([p for p in records if p["batch"] == b]) for b in BOOTS}
    groups["before"] = summarize([p for p in records if p["batch"] != 140])
    require(groups["before"]["late"]["cps"] == 380.25, "138 window mismatch")
    require(groups["before"]["late"]["i_max"] == 232, "138 integral mismatch")
    with (HERE/"samples.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    result = dict(revisions={"10":REF["REV"],"12":CURRENT}, groups=groups, runs=[m for m,_ in runs])
    (HERE/"summary.json").write_text(json.dumps(result, indent=2)+"\n")
    print("Matched measured PWM pairs: 282 with +10 and 141 with +12.")
    for group in ("before", "140"):
        print(group, groups[group])


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
