"""Audit connection loss and reconnection from archived PC callbacks only."""
from events import read, time_ms
import json


def only(rows):
    assert len(rows) == 1, len(rows)
    return rows[0]


def diff_ms(later, earlier):
    return round(time_ms(later) - time_ms(earlier), 3)


def inspect():
    ui = read("once")
    direct = read("direct3")
    reports = [r for r in ui if r["type"] == "report"]
    assert all(isinstance(r.get("status"), dict) for r in direct)
    stamps = [row["elapsed_ms"] for row in direct]
    gaps = [b-a for a,b in zip(stamps, stamps[1:])]
    assert min(gaps)>0 and max(gaps)<250
    index = {}
    for r in direct:
        s = r["status"]
        k = (s["boot_id"],s["uptime_ms"])
        assert k not in index
        index[k] = s
    pairs = 0
    for r in reports:
        s = r["status"]
        k = s["boot_id"], s["uptime_ms"]
        if k in index:
            assert s == index[k]
            pairs += 1
    assert len({r["status"]["boot_id"] for r in direct + reports}) == 1
    assert all(a["status"]["stm_t_ms"] <= b["status"]["stm_t_ms"] for a,b in zip(direct,direct[1:]))
    for row in direct + reports:
        s = row["status"]
        assert s["stm_connected"] and not s["stm_stale"] and s["startup_state"]=="READY"
        assert all(s[k] == 0 for k in ("left_cps","right_cps","left_pwm","right_pwm",
                                        "vx_mmps","w_mradps","err","drop"))
        assert s["left_count"] == s["right_count"] == "0"

    # Index slice, not millisecond sorting. Multiple events can arrive in one callback.
    closed = only([r for r in ui if r["type"] == "closed"])
    checked = only([r for r in ui if r["type"] == "close_checked"])
    assert checked["ok"] is True
    split = ui.index(closed)
    old, new = ui[:split], ui[split+1:]
    opens = [r for r in ui if r["type"] == "open"]
    assert len(opens)==2
    active = only([r for r in old if r.get("phase") == "ACTIVE"])
    idle = next(r for r in new if r.get("phase") == "IDLE")
    assert active["owner"] == active["session"] != idle["session"] and idle["owner"] == 0
    assert not any(r["type"]=="focus" and r["kind"] in ("blur","hidden","pagehide")
                   for r in old[old.index(active):])
    sends = [[r for r in span if r["type"]=="sent"] for span in (old,new)]
    for seq in sends:
        assert seq[0]["cmd"] == "HELLO" and seq[1]["cmd"] == "ARM"
        assert all((r["vx_mmps"],r["w_mradps"],r.get("distance_mm",0)) == (0,0,0)
                   for r in seq if r["cmd"]=="CMD")
    assert all(r["cmd"] == "CMD" for r in sends[0][2:])
    assert all(r["cmd"] == "CMD" for r in sends[1][2:-1]) and sends[1][-1]["cmd"]=="DISARM"
    assert sends[0][-1]["ts"] < closed["ts"] < idle["ts"] < sends[1][1]["ts"]
    edges = [direct[0]]+[b for a,b in zip(direct,direct[1:]) if a["status"]["state"] != b["status"]["state"]]
    assert [r["status"]["state"] for r in edges]==["DISARMED","ARMED","DISARMED","ARMED","DISARMED"]
    off = edges[2]
    again = sends[1][1]
    assert all(r["status"]["reason"]=="DISARM" for r in (off,edges[4]))
    assert time_ms(edges[1]) < time_ms(checked) <= time_ms(closed) < time_ms(off) < time_ms(opens[1])
    assert time_ms(idle) < time_ms(again) <= time_ms(edges[3])
    assert all(r["status"]["state"]=="DISARMED" for r in direct
               if time_ms(off) <= time_ms(r) < time_ms(again))
    assert diff_ms(direct[-1],edges[4])>0
    assert next(r for r in new if r["type"]=="report")["status"]["state"]=="DISARMED"
    return dict(
        direct_rows=len(direct), browser_rows=len(reports), matching_pairs=pairs,
        max_direct_gap_ms=round(max(gaps),3), zero_outputs_and_counts=True,
        old_session=active["session"], new_session=idle["session"],
        old_zero_cmd=len(sends[0])-2, new_zero_cmd=len(sends[1])-3,
        browser_disarm_before_close=False, closed=closed["pc_time"], first_disarmed=off["pc_time"],
        close_request_to_report_ms=diff_ms(off,checked), closed_event_to_report_ms=diff_ms(off,closed),
        closed_to_new_idle_ms=diff_ms(idle,closed), new_idle_to_arm_request_ms=diff_ms(again,idle),
        second_arm=again["pc_time"], second_disarmed=edges[4]["pc_time"],
        final_disarmed_observed_ms=diff_ms(direct[-1],edges[4]), last_direct=direct[-1]["pc_time"])


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
