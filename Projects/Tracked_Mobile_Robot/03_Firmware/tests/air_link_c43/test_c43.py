"""Two C endpoints in a single offline host, with explicit event ordering."""
from pathlib import Path
import re
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in
                ("air_sensor_c40", "air_owner_c42", "sensor_link_c41")]
from air_policy import MASK, Ticket, vector
from authority import Binding
import test_c41 as c41
from test_c38 import gate


@pytest.fixture(scope="module")
def host(gate):
    root = gate.parent
    unit = (root/"gate.c").read_text().split("#define main read_c25")[0]
    (root/"esp_core.inc").write_text(unit)
    esp = c41.c25.pc.ESP.parent
    exe = root/"link43"
    subprocess.run([*c41.c25.FLAGS, "-Wno-unused-function", "-I", root, "-I", esp,
                    HERE/"host.c", *sorted(esp.glob("wifi_control_*.c")), "-o", exe],
                   check=True, timeout=30)

    def run(events, tag=vector("L")):
        text = "".join(f"{ms} {action}\n" for ms, action in events)
        rows = c41.c25.invoke(exe, text, tag).splitlines()
        assert rows[-1].startswith("END ")
        _, count, steps, stm, esp_reason, state = rows[-1].split()
        assert int(count) == sum(r.startswith(("TX ", "STOP ")) for r in rows)
        return rows[:-1], (int(steps), stm, esp_reason, state)
    return run


# 115200 8N1. Synthetic per-leg time includes the full message, including LF.
LEG = 9
OPS = ["SEL", "ARM", "ZERO", "START", "KEEP"]


def at(i):
    return i*20 if i <= 3 else 60 + (i - 3)*120


def stages(n):
    return [(at(i) + delay, action) for i in range(n)
            for delay, action in ((0, "fresh"), (0, "tx"), (LEG, "stm"), (2*LEG, "ack"))]


def wire(tag, i, reply):
    op = OPS[min(i, 4)]
    b = Binding(Ticket(99, 11, 1, 72, tag), 1)
    stamp = at(i) + LEG if reply else (at(i - 1) + LEG if i else 0)
    data = b.encode("ECHO" if reply else op).decode()
    if reply:
        data += "," + op
    return data + f",{72 + i:08X},{(MASK - 100 + stamp) & MASK:08X}"


@pytest.mark.parametrize("side", ["L", "R"])
def test_exchange(host, side):
    tag = vector(side)
    rows, end = host(stages(45), tag)
    assert end == (45, "-", "-", "accepted")
    for i in range(45):
        assert rows[2*i] == "TX " + wire(tag, i, False)
        assert rows[2*i + 1] == "RX " + wire(tag, i, True)
    # Terminator on the wire and space for NUL in the local C buffer.
    sizes = [len(row[3:]) + 1 for row in rows]
    assert (max(sizes[0::2]), max(sizes[1::2])) == (88, 93)
    assert all(n + 1 <= 96 and n*10*1000 <= LEG*115200 for n in sizes)
    assert all((a + b)*10*1000 <= 2*LEG*115200 for a, b in zip(sizes[::2], sizes[1::2]))


STOP = "STOP DISARM,seq=4167"


def waiting(i):
    return stages(i) + [(at(i), "fresh"), (at(i), "tx"), (at(i) + LEG, "stm")]


@pytest.mark.parametrize("i", range(6), ids=OPS + ["KEEP2"])
@pytest.mark.parametrize("cause,why", [
    ("race", "manual_stop"), ("close", "permission"), ("link_loss", "permission"),
    ("release", "permission"), ("boot", "permission"), ("owner", "permission"),
    ("selection", "permission"), ("ack_null", "reply"),
])
def test_stop_preempts_pending_reply(host, i, cause, why):
    t = at(i)
    rows, end = host(waiting(i) + [(t + 2*LEG, cause), (t + 2*LEG + 1, "ack"), (t + 2*LEG + 2, "tx")])
    assert rows[-1] == STOP and rows.count(STOP) == 1
    assert end == (i + 1, "-", why, "stop_sent")


@pytest.mark.parametrize("i", range(6), ids=OPS + ["KEEP2"])
@pytest.mark.parametrize("delay", [149, 150, 151])
def test_expire_before_reply(host, i, delay):
    t = at(i)
    rows, end = host(waiting(i) + [(t + delay, "ack")])
    if delay < 150:
        assert STOP not in rows and end == (i + 1, "-", "-", "accepted")
    else:
        assert rows[-1] == STOP and end == (i + 1, "-", "ack_timeout", "stop_sent")


def test_esp_stops_without_reply_and_requires_two_zero_reports(host):
    t = at(5)
    lost = waiting(5) + [(t + 2*LEG + 29, "tx")]
    assert host(lost)[1] == (6, "-", "-", "pending")
    stop = lost + [(t + 150, "tx"), (t + 152, "ack")]
    rows, end = host(stop)
    assert rows[-1] == STOP and end == (6, "-", "ack_timeout", "stop_sent")
    assert host(stop + [(t + 450, "tx")])[1][-1] == "unconfirmed"
    once = stop + [(t + 161, "ack_stop"), (t + 261, "zero")]
    assert host(once)[1][-1] == "zero_wait"
    rows, end = host(once + [(t + 361, "zero"), (t + 362, "ack"), (t + 363, "tx")])
    assert rows.count(STOP) == 1 and rows[-1] == STOP
    assert end == (6, "disarm", "ack_timeout", "aborted")


def test_lost_reply_and_lost_disarm_independent_expiry(host):
    t = at(4)
    # The last valid request reached STM at t+LEG. Neither ACK nor DISARM is delivered.
    events = waiting(4) + [(t + 150, "tx"), (t + LEG + 299, "stm_idle")]
    rows, end = host(events)
    assert rows[-1] == STOP and end == (5, "-", "ack_timeout", "stop_sent")
    rows, end = host(events + [(t + LEG + 300, "stm"), (t + LEG + 301, "stm"), (t + 450, "tx")])
    assert end == (5, "stm_timeout", "ack_timeout", "unconfirmed")
    assert rows.count(STOP) == 1 and rows[-1] == STOP


@pytest.mark.parametrize("event,reason", [
    ("stm_s0", "estop"), ("stm_fault", "sensor"), ("stm_restart", "request"),
    ("stm_old", "request"), ("stm_null", "request"), ("stm_truncate", "request"),
    ("stm_small", "reply_size"),
])
def test_stm_rejects_same_poll_then_latches(host, event, reason):
    t = at(5)
    rows, end = host(stages(5) + [(t, "fresh"), (t, "tx"), (t + LEG, event), (t + LEG + 1, "stm"), (t + 150, "tx")])
    assert end == (5, reason, "ack_timeout", "stop_sent")
    assert rows[-2].startswith("TX KEEP,") and rows[-1] == STOP


def change(line, index, value):
    fields = line.split(",")
    fields[index] = value
    return ",".join(fields)


@pytest.mark.parametrize("index,value", [
    (0, "OTHER"), (1, "AS0"), (2, "00000062"), (3, "0000000C"), (4, "00000002"),
    (5, "00001048"), (6, "00000002"), (7, vector("R")), (-2, "00000050"),
    (-2, "0000004B"), (-2, "0000004c"), (-1, "FFFFFFFFF"), (-1, "1"),
])
def test_wrong_or_noncanonical_exchange(host, index, value):
    t = at(4)
    for is_reply in (False, True):
        parts = waiting(4)
        if not is_reply:
            parts.pop()
        bad = change(wire(vector("L"), 4, is_reply), index, value)
        parts += [(t + 2*LEG, ("ack=" if is_reply else "stm=") + bad), (t + 150, "tx")]
        rows, end = host(parts)
        assert rows[-1] == STOP
        assert end == ((5, "-", "reply", "stop_sent") if is_reply else
                       (4, "request", "ack_timeout", "stop_sent"))


@pytest.mark.parametrize("index,wrong", [(0, ""), (1, ",extra"), (2, "")])
def test_old_replies_never_advance(host, index, wrong):
    # A known-valid response from an earlier phase, including from the first KEEP.
    t = at(5)
    old = wire(vector("L"), (0, 2, 4)[index], True) + wrong
    rows, end = host(waiting(5) + [(t + 2*LEG, "ack=" + old), (t + 2*LEG + 1, "ack")])
    assert end == (6, "-", "reply", "stop_sent") and rows[-1] == STOP


def test_duplicate_ack_when_not_waiting(host):
    rows, end = host(stages(5) + [(at(4) + 2*LEG + 1, "ack")])
    assert end == (5, "-", "reply", "stop_sent") and rows[-1] == STOP


@pytest.mark.parametrize("i", [0, 3, 4])
def test_receipt_clock_and_tel_skew_in_ack(host, i):
    t = at(i)
    for stamp in (0, 299, 300):
        # Repeating the prior receipt or skipping 299/300 ms when TEL is still current.
        tick = (MASK - 100 + (at(i - 1) + LEG if i else 0) + stamp) & MASK
        bad = change(wire(vector("L"), i, True), -1, f"{tick:08X}")
        rows, end = host(waiting(i) + [(t + 2*LEG, "ack=" + bad)])
        # For the first KEEP, the prior receipt was 111 ms before the last TEL.
        # A 299 ms step is then inside BOTH configured windows (188 ms skew).
        if stamp == 299 and i == 4:
            assert end[-1] == "accepted" and STOP not in rows
        else:
            assert rows[-1] == STOP and end[2] == "reply"


@pytest.mark.parametrize("age,ok", [(249, True), (250, False)])
def test_ack_stamp_vs_tel_boundary(host, age, ok):
    echo = change(wire(vector("L"), 0, True), -1, f"{(MASK - 100 + age) & MASK:08X}")
    rows, end = host(waiting(0) + [(18, "ack=" + echo)])
    assert (end[-1] == "accepted") == ok and (STOP in rows) != ok


@pytest.mark.parametrize("i", [0, 1, 4])
def test_transport_partial_write_remains_unconfirmed(host, i):
    rows, end = host(stages(i) + [(at(i), "fresh"), (at(i), "short")])
    assert rows[-1] == STOP and end[2:] == ("short_write", "unconfirmed")


@pytest.mark.parametrize("event,why", [
    ("exhausted", "sequence"), ("stop", "manual_stop"), ("boot", "permission")
])
def test_stop_in_place_of_due_keep(host, event, why):
    t = at(4)
    rows, end = host(stages(4) + [(t, "fresh"), (t, event)])
    assert rows[-1] == STOP and len(rows) == 9 and end[2] == why


def test_owner_tel_and_keep_deadlines(host):
    assert host([(199, "tx")])[1][-1] == "pending"
    assert host([(200, "tx")])[1][2] == "permission"
    assert host([(150, "hold"), (249, "tx")])[1][-1] == "pending"
    assert host([(150, "hold"), (250, "tx")])[1][2] == "stale_tel"
    for age, expected in ((119, "accepted"), (120, "pending"), (219, "pending"), (220, "stop_sent")):
        rows, end = host(stages(4) + [(160, "fresh"), (60 + age, "tx")])
        assert end[-1] == expected
        if age == 220:
            assert rows[-1] == STOP and end[2] == "keep_late"


def test_installed_sensor_only_parser_rejects_and_cancels_partial_line(host):
    rows, _ = host(stages(5) + [(200, "stop")])
    requests = [row[3:] for row in rows if row.startswith("TX ")]
    assert len(requests) == 5 and rows[-1] == STOP
    with c41.adc_host(c41.c25.CORE, c41.HERE/"stm.c") as board:
        # The ESP fixture checked the exact CAN + LF prefix before printing STOP.
        data = ["@107", "#", *requests, requests[-1][:30] + "\x18", rows[-1][5:], "PING,seq=4168"]
        trace = c41.run(board, data)
    assert len(c41.select(trace, "ERR,")) == len(requests)
    ack, = c41.select(trace, "ACK,seq=4167,type=DISARM,")
    assert ack.endswith("t_ms=107")
    _, end = host(stages(5) + [(200, "stop"), (208, "wire=" + ack), (308, "zero"), (408, "zero")])
    assert end == (5, "disarm", "manual_stop", "aborted")
    assert c41.select(trace, "PONG,seq=4168,")
    assert not c41.select(trace, "ACK,seq=73,type=ARM,")


def test_clock_rollback_preempts_keep(host):
    rows, end = host(stages(4) + [(180, "fresh"), (179, "tx")])
    assert end[2:] == ("clock", "stop_sent") and rows[-1] == STOP


@pytest.mark.parametrize("target", ["stm", "ack"])
def test_request_or_reply_for_same_trial_but_wrong_phase(host, target):
    # Keep seq, both boot IDs, offer, owner, tick and tag. Only replace the op.
    echo = target == "ack"
    prefix = waiting(4) if echo else waiting(4)[:-1]
    line = wire(vector("L"), 4, echo).replace("KEEP", "START")
    rows, end = host(prefix + [(198, target + "=" + line), (330, "tx")])
    assert rows[-1] == STOP
    assert end[1:3] == (("-", "reply") if echo else ("request", "ack_timeout"))


@pytest.mark.parametrize("event", ["stm_idle", "stm"])
def test_300_ms_stm_boundary_beats_new_request(host, event):
    # Delay the first SELECT, independently of the state of the sender.
    rows, end = host([(0, "tx"), (300, event), (301, "stm")])
    assert end[:2] == (0, "stm_timeout") and len(rows) == 1


def test_disarm_received_but_its_ack_lost(host):
    rows, end = host(waiting(4) + [(198, "race"), (201, "deliver_stop"),
                                 (202, "stm"), (498, "tx"), (499, "ack_stop")])
    assert rows.count(STOP) == 1 and rows[-1] == STOP
    assert end == (5, "disarm", "manual_stop", "unconfirmed")


def test_previous_reply_with_matching_ids_but_no_new_stamp(host):
    corrupt = change(wire(vector("L"), 5, False), -1, f"{(MASK - 100 + 69) & MASK:08X}")
    rows, end = host(stages(5) + [(300, "fresh"), (300, "tx"), (309, "stm=" + corrupt)])
    assert end[:2] == (5, "request") and rows[-1].startswith("TX KEEP,")


def test_no_revive_after_owner_loss_and_stop(host):
    rows, end = host(waiting(4) + [(198, "close"), (206, "ack_stop"), (207, "ack"),
                                 (306, "zero"), (406, "zero"), (409, "tx"), (410, "stm")])
    assert end == (5, "disarm", "permission", "aborted")
    assert rows[-1] == STOP and rows.count(STOP) == 1


def test_uart_budget_with_one_frame_already_sending(host):
    # Serialization only. No HAL time or RTOS scheduling delay is implied here.
    core = c41.c25.CORE / "Src"
    uart = (core/"usart.c").read_text()
    for name, value in (("BaudRate", "115200"), ("WordLength", "UART_WORDLENGTH_8B"),
                        ("StopBits", "UART_STOPBITS_1"), ("Parity", "UART_PARITY_NONE")):
        assert f"huart1.Init.{name} = {value};" in uart
    code = (core/"uart_mvp_protocol.c").read_text()
    capacity = int(re.search(r"#define UART_TX_BUFFER_SIZE\s+(\d+)u", code)[1])
    assert capacity == 512
    t = at(4)
    req = len(wire(vector("L"), 4, False)) + 1
    reply = len(wire(vector("L"), 4, True)) + 1
    # Add a whole in-progress line ahead of ECHO on the STM side.
    wait = ((capacity - 1)*10*1000 + 115199) // 115200
    age = 2*LEG + wait
    assert req <= 88 and reply <= 93 and age == 63
    rows, end = host(waiting(4) + [(t + age, "ack"), (t + 120, "fresh"), (t + 120, "tx")])
    assert rows[-1].startswith("TX KEEP,") and end == (5, "-", "-", "pending")
