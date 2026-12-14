"""Read a single zero-speed release test offline. Never open a browser or a network connection."""
import argparse
import gzip
import json
from pathlib import Path

from release_trace import OUTPUTS


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def only(rows, reason):
    require(len(rows) == 1, reason)
    return rows[0]


def elapsed_ms(start, end):
    return round((end["monotonic_ns"] - start["monotonic_ns"]) / 1e6, 3)


def verify(rows, code="Space"):
    """Strict one-ARM test. A missing observation is inconclusive, never a pass."""
    require(rows and all(a["monotonic_ns"] <= b["monotonic_ns"] for a, b in zip(rows, rows[1:])),
            "Empty or out-of-order trace")
    opened = only([r for r in rows if r["event"] == "open"], "Expected one socket")
    require(not any(r["event"] in ("closed", "invalid_frame") for r in rows[:-1]), "Interrupted trace")
    require(rows[-1]["event"] != "invalid_frame", "Invalid frame")
    sends = [r for r in rows if r["event"] == "sent"]
    arm = only([r for r in sends if r["cmd"] == "ARM"], "Missing ARM or another ARM observed")
    require(rows.index(opened) < rows.index(arm) and sends[0] == arm and
            any(r["cmd"] == "CMD" for r in sends), "No initial ARM and zero command sequence")
    part = rows[rows.index(arm):]
    tel = [r for r in part if r["event"] == "tel"]
    require(tel and all(r["boot_id"] == arm["boot_id"] for r in part if "boot_id" in r),
            "Missing telemetry or different boot")
    require(all(b["stm_t_ms"] >= a["stm_t_ms"] and b["tel_count"] >= a["tel_count"]
                for a, b in zip(tel, tel[1:])), "Telemetry reset")
    require(all(r.get("vx_mmps") == r.get("w_mradps") == 0 and r.get("distance_mm", 0) == 0
                for r in sends if r["cmd"] == "CMD"), "Movement requested")
    require(all(all(r[k] == 0 for k in OUTPUTS) for r in tel), "Nonzero or missing output")
    key = only([r for r in part if r["event"] == "keydown" and r["code"] == code and not r["repeat"]],
               "Missing or multiple keydown events")
    require(key["trusted"] and key["focused"] and not key["hidden"] and key["intent"] is True,
            "Key not received in active focused page")
    before = part[:part.index(key)]
    require(any(r.get("cmd") == "CMD" and r["event"] == "sent" for r in before),
            "No zero command before key")
    controls = [r for r in before if r["event"] == "control_state"]
    prior = [r for r in before if r["event"] == "tel"]
    require(controls and controls[-1]["phase"] == "ACTIVE" and prior and prior[-1]["state"] == "ARMED",
            "Missing ACTIVE/ARMED before the key")
    require(0 <= elapsed_ms(prior[-1],key) + prior[-1]["stm_age_ms"] < prior[-1]["stm_age_limit_ms"],
            "Old ARMED report at keydown")
    owner = controls[-1]["session_id"]
    require(owner and controls[-1]["owner_session"] == owner and
            all(r["session_id"] == owner for r in part if r["event"] == "control_state"),
            "Control owner/session changed")
    after = part[part.index(key):]
    handled = only([r for r in after if r["event"] == "keydown_after" and r["code"] == code
                    and r["event_ms"] == key["event_ms"]], "Missing matching post-handler event")
    require(handled["prevented"] and handled["intent"] is False, "Release handler did not cancel intent")
    stop = only([r for r in sends if r["cmd"] == "DISARM"], "Missing or multiple DISARM requests")
    # The trace observes the page's synchronous key handler. Reject ambiguous
    # attribution to another action, even if the board later disarmed.
    require(stop in after and after.index(stop) < after.index(handled),
            "DISARM cannot be attributed to this key handler")
    require(not any(r["event"] == "blur" or r.get("hidden") for r in after[:after.index(stop)+1]),
            "Focus loss may have triggered DISARM")
    require(sends[-1] == stop, "Command after DISARM")
    replies = [r for r in after[after.index(stop):] if r.get("cmd") == "DISARM" and
               r.get("request_id") == stop["request_id"] and r.get("session_id") == owner]
    notice = only([r for r in replies if r["event"] == "command_notice"], "Missing or repeated ESP notice")
    require(notice["stage"] == "ACCEPTED" and notice["reason"] == "QUEUED", "ESP did not accept request")
    result = only([r for r in replies if r["event"] == "command_result"], "Missing or repeated DISARM result")
    require(replies.index(notice) < replies.index(result) and result["status"] == "OK"
            and type(result.get("seq")) is int and result["seq"] != prior[-1]["last_seq"],
            "No valid new OK result")
    require(all(r["startup_state"] == "READY" and r["stm_connected"] is True and r["stm_stale"] is False
                and r["encoder_valid"] is True and 0 <= r["stm_age_ms"] < r["stm_age_limit_ms"]
                and r["err"] == r["drop"] == 0 for r in tel), "Bad telemetry during test")
    reports = [r for r in after[after.index(stop):] if r["event"] == "tel"]
    off = next((r for r in reports if r["state"] == "DISARMED"), None)
    require(off and off["tel_count"] > prior[-1]["tel_count"] and off["stm_t_ms"] > prior[-1]["stm_t_ms"],
            "Missing new DISARMED report")
    hold = reports[reports.index(off):]
    require(all(r["reason"] == "DISARM" and r["last_seq"] == result["seq"] and r["state"] == "DISARMED"
                for r in hold), "Reason/sequence mismatch or later state change")
    require(hold[-1]["stm_t_ms"] - off["stm_t_ms"] >= 200 and hold[-1]["tel_count"] > off["tel_count"],
            "Too little post-release telemetry")
    phases = [r["phase"] for r in after if r["event"] == "control_state"]
    require(phases and phases[-1] == "IDLE", "No final IDLE")
    return dict(code=code, session=owner, request_id=stop["request_id"], seq=result["seq"],
                zero_commands=sum(r["cmd"] == "CMD" for r in sends), outputs_zero=True,
                key_pc_time=key["pc_time"], send_pc_time=stop["pc_time"], key_to_send_ms=elapsed_ms(key,stop),
                send_to_notice_ms=elapsed_ms(stop,notice), send_to_ok_ms=elapsed_ms(stop,result),
                send_to_off_ms=elapsed_ms(stop,off), reports=len(tel),
                off_stm_span_ms=hold[-1]["stm_t_ms"] - off["stm_t_ms"], reason=off["reason"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--code", choices=["Space", "Escape"], default="Space")
    args = parser.parse_args()
    try:
        read = gzip.open if args.file.suffix == ".gz" else open
        with read(args.file, "rt") as stream:
            print(json.dumps(verify(list(map(json.loads, stream)), args.code), indent=2))
    except (ValueError, TypeError, KeyError, OSError) as exc:
        parser.error(f"Unconfirmed release ({exc})")
