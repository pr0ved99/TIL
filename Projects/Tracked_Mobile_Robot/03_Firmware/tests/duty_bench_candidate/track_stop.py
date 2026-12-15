"""Export the end of each single bench sweep. PC receive times are not MCU ACK times."""
import csv
from datetime import datetime
import gzip
import json
from pathlib import Path
import sys

from levels import samples


def stop_rows(path):
    # A recording can contain power transitions. Bind the terminal state to the trial.
    with (gzip.open(path, "rt") if path.suffix == ".gz" else path.open()) as src:
        pv = [(datetime.fromisoformat(t), x) for t, _, x in map(json.loads, src)
              if x.get("kind") == "pv_state"]
    start = next(i for i, (_, x) in enumerate(pv) if x["phase"] == "RUNNING")
    trial = pv[start][1]
    key = ("boot", "owner", "sel")
    matches = [(t, x) for t, x in pv[start:] if all(x[k] == trial[k] for k in key)]
    stopping = next(t for t, x in matches if x["phase"] == "STOPPING")
    terminal, result = next((t, x) for t, x in matches
                            if x["phase"] in {"PASS", "ABORTED", "UNCONFIRMED"})
    if any(t > terminal and x["phase"] == "RUNNING" for t, x in pv):
        raise ValueError(f"{path} includes multiple trials, split before analysis")
    tel = [(datetime.fromisoformat(t), x) for t, x in samples([path])
           if x["boot_id"] == trial["boot"] and x["encoder_valid"]]
    for t, x in tel:
        dt = round((t - stopping).total_seconds() * 1000)
        if -400 <= dt <= 1000:
            yield (path.name, result["phase"], result["reason"], result["sides"],
                   result["level"], round((terminal-stopping).total_seconds()*1000),
                   t.isoformat(timespec="milliseconds"), dt, x["stm_t_ms"], x["encoder_t_ms"],
                   x["state"], x["reason"], x["left_pwm"], x["right_pwm"], x["left_cps"],
                   x["right_cps"], x["left_count"], x["right_count"], x["err"], x["drop"])


if __name__ == "__main__":
    out = csv.writer(sys.stdout, lineterminator="\n")
    out.writerow("run phase cause sides last_level terminal_rx_ms received rx_from_stopping_ms "
                 "stm_ms encoder_ms state reason left_pwm right_pwm left_cps right_cps "
                 "left_count right_count err drop".split())
    for name in sys.argv[1:]:
        out.writerows(stop_rows(Path(name)))
