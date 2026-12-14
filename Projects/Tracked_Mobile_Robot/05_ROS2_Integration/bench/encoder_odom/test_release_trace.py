"""Offline diagnostics. Use the archived Chrome/PC runs, never an ESP32 endpoint."""
import gzip
from io import StringIO
import json
from pathlib import Path
import unittest

from check_release import verify
from release_trace import PREFIX, Trace, sent_fields

EVIDENCE = (Path(__file__).resolve().parents[3] / "assets/logs/sensor_design"
            / "2026-12-14_space/chrome.jsonl.gz")


def example(code="Space"):
    with gzip.open(EVIDENCE) as f:
        return next(x["records"] for x in map(json.loads, f) if x["key"] == code)


def stop(rows, event):
    return next(r for r in rows if r["event"] == event and r.get("cmd") == "DISARM")


class ReleaseTrace(unittest.TestCase):
    def test_no_ticket_or_unknown_command(self):
        self.assertIsNone(sent_fields("HELLO,secret=123"))
        self.assertIsNone(sent_fields(b"ARM"))
        self.assertEqual(sent_fields("CMD,boot_id=7,request_id=9,ticket=333,vx_mmps=0,w_mradps=0"),
                         dict(cmd="CMD", boot_id=7, request_id=9, vx_mmps=0, w_mradps=0))

    def test_no_other_keys_or_text(self):
        surface = StringIO()
        trace = Trace(surface)
        for text in ("other", PREFIX+"[]", PREFIX+"{", PREFIX+'{"type":"keydown","code":"KeyZ","event_ms":2}'):
            trace.dom(text)
        self.assertEqual(surface.getvalue(), "")
        trace.dom(PREFIX+'{"type":"keydown","code":"Space","event_ms":3,"text":"ignore me"}')
        self.assertEqual(json.loads(surface.getvalue())["code"], "Space")
        self.assertNotIn("ignore me", surface.getvalue())

    def test_end_is_terminal(self):
        surface = StringIO()
        trace = Trace(surface)
        trace.finish()
        trace.sent("DISARM,request_id=1")
        trace.receive(dict(source="STM_UART", state="DISARMED"))
        trace.finish()
        self.assertEqual(json.loads(surface.getvalue())["event"], "closed")

    def test_both_keys(self):
        for key in ("Space", "Escape"):
            result = verify(example(key), key)
            self.assertEqual(result["reason"], "DISARM")
            self.assertTrue(result["outputs_zero"])
            self.assertGreater(result["zero_commands"], 0)

    def test_each_missing_stage(self):
        for stage in ("keydown", "keydown_after", "sent", "command_notice", "command_result", "tel"):
            with self.subTest(stage=stage), self.assertRaises(ValueError):
                verify([r for r in example() if r["event"] != stage])

    def test_only_keyup_or_untrusted(self):
        for field, value in (("trusted", False), ("focused", False), ("hidden", True), ("intent", False)):
            rows = example()
            next(r for r in rows if r["event"] == "keydown")[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                verify(rows)

    def test_rejected_or_wrong_response(self):
        for stage, key, value in (("command_notice", "stage", "REJECTED"), ("command_result", "seq", 999),
                                  ("command_result", "status", "STM_ERROR"), ("command_result", "boot_id", 3),
                                  ("command_result", "request_id", 4), ("command_notice", "session_id", 4)):
            rows = example()
            stop(rows, stage)[key] = value
            with self.subTest(stage=stage, key=key), self.assertRaises(ValueError):
                verify(rows)

    def test_no_pass_on_stale_or_nonzero_or_rearmed(self):
        for key, value in (("stm_stale", True), ("stm_connected", False), ("stm_age_ms", 501),
                           ("left_pwm", 1), ("right_cps", -1), ("state", "ARMED"), ("reason", "CMD_TIMEOUT"),
                           ("stm_t_ms", 1), ("encoder_valid", False), ("err", 1)):
            rows = example()
            next(r for r in reversed(rows) if r["event"] == "tel")[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify(rows)

    def test_blur_not_mistaken_for_space(self):
        rows = example()
        send = stop(rows, "sent")
        rows.insert(rows.index(send), dict(event="blur", monotonic_ns=send["monotonic_ns"]))
        with self.assertRaises(ValueError):
            verify(rows)

    def test_late_disarm_cannot_be_attributed_to_key(self):
        rows = example()
        sent = stop(rows, "sent")
        rows.remove(sent)
        index = next(i for i,r in enumerate(rows) if r["event"] == "keydown_after")
        sent["monotonic_ns"] = rows[index]["monotonic_ns"]
        rows.insert(index+1, sent)
        with self.assertRaises(ValueError):
            verify(rows)

    def test_no_cmd_or_notice_in_wrong_order(self):
        rows = example()
        with self.assertRaises(ValueError):
            verify([r for r in rows if r.get("cmd") != "CMD"])
        notice, result = stop(rows, "command_notice"), stop(rows, "command_result")
        rows.remove(notice)
        notice["monotonic_ns"] = result["monotonic_ns"]
        rows.insert(rows.index(result)+1, notice)
        with self.assertRaises(ValueError):
            verify(rows)

    def test_new_command_or_socket(self):
        for change in (dict(event="sent", cmd="ARM"), dict(event="sent", cmd="CMD", vx_mmps=0, w_mradps=0),
                       dict(event="open"), dict(event="closed")):
            rows = example()
            rows.insert(-1, dict(**change, monotonic_ns=rows[-1]["monotonic_ns"]))
            with self.assertRaises(ValueError):
                verify(rows)

    def test_different_clocks_do_not_affect_result(self):
        rows = example()
        for r in rows:
            if "event_ms" in r:
                r["event_ms"] += 1000000
        self.assertEqual(verify(rows), verify(example()))

    def test_same_status_repeated_is_not_a_hold(self):
        rows = example()
        off = [r for r in rows if r["event"] == "tel" and r["reason"] == "DISARM"]
        for r in off[1:]:
            r["stm_t_ms"] = off[0]["stm_t_ms"]
            r["tel_count"] = off[0]["tel_count"]
        with self.assertRaises(ValueError):
            verify(rows)


if __name__ == "__main__":
    unittest.main()
