"""C-42 offline only. Actual C-41 probes and AS1 design checks are separate."""
from dataclasses import replace
import json
from pathlib import Path
import subprocess
import sys

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / name) for name in ("air_sensor_c40", "sensor_link_c41")]
import test_c41 as c41
from air_policy import Block, FIXTURES, Frame, MASK, OFF, REV, Ticket, Trial, View, vector
from authority import Binding, Controller, Operator, Owner, Pair, SPAN, decode


@pytest.fixture(scope="module")
def host(tmp_path_factory):
    pc = c41.c25.pc
    root = tmp_path_factory.mktemp("owner42")
    src = pc.ESP.read_text()
    unit = pc.native(src, pc.owner.host(src), preview=False)
    unit = unit[:unit.index("static void reset_fixture(void)")]
    unit = unit.replace("#define httpd_resp_set_type",
        "#define httpd_resp_send_chunk(a,b,c) ((void)(b), ESP_OK)\n#define httpd_resp_set_type")
    (root/"main.c").write_text(unit + (HERE/"owner_host.c").read_text())
    subprocess.run([*c41.c25.FLAGS, "-Wno-unused-function", "-I", pc.ESP.parent,
                    "-I", c41.c25.HERE, root/"main.c", *sorted(pc.ESP.parent.glob("wifi_control_*.c")),
                    "-o", root/"probe"], check=True, timeout=25)
    return lambda case: c41.c25.invoke(root/"probe", "", case).strip()


@pytest.mark.parametrize("case,expect", [
    ("sensor", "blocked"), ("queue", "retired"), ("busy", "CANCEL"),
    ("offer149", "1 1 1149"), ("offer150", "0 1 1000"),
    ("owner199", "1 1 1199"), ("owner200", "0 0 1000"),
    ("pending49", "1 1 1049"), ("pending50", "0 0 1000"),
    *[(x, "0 1 1000") for x in ("other", "boot", "selection", "request", "unready")],
    *[(x, "0 0 1000") for x in ("closed", "disconnect", "release")],
])
def test_esp_owner_functions(host, case, expect):
    assert host(case) == expect


# Everything below uses PC-only policy examples unless a production fixture is explicit.
LINK = Pair(99, 11, REV, True, True, 0, 0)
BOOTS = (LINK.esp, LINK.stm)
OWNER = Owner(1, 1, vector("L"), 1000, True, True, True)
BASE = 72
LAST = BASE + SPAN - 1


def endpoints():
    return Operator(BOOTS, BASE, FIXTURES), Controller(BOOTS, FIXTURES)


def exchange(owner=OWNER):
    esp, stm = endpoints()
    line = esp.reserve(1000, 995, LINK, owner, stm.invite(10, LINK))
    echo = stm.accept(20, LINK, line)
    assert echo and esp.binding == stm.selected
    return esp, stm, line, echo


def test_actual_status_has_no_air_grants():
    data = c41.c25.DATA / "sensor_link_c41"
    rows = list(map(json.loads, (data / "status.jsonl").read_text().splitlines()))
    assert len(rows) == 276 and sum("pair41" in r for r in rows) == 189
    for row in rows:
        pair = Pair.from_status(row)
        if "pair41" in row:
            assert pair.matched and pair.mode == "SENSOR" and row["pair41"]["drive"] is False
            assert row["reason"] == "ESTOP_ACTIVE" and row["k1"]["state"] == "BOTH_LOW"
        # Even granting all other prerequisites, a sensor-only or old peer is insufficient.
        boots = (pair.esp, pair.stm)
        assert not Controller(boots, FIXTURES).invite(10, pair)
        esp = Operator(boots, BASE, FIXTURES)
        assert esp.reserve(1000, 995, pair, OWNER, 1) is None
        assert esp.next_seq == BASE


def test_empty_default_on_either_board():
    assert Operator(BOOTS, BASE).reserve(1000, 995, LINK, OWNER, 1) is None
    stm = Controller(BOOTS)
    _, _, line, _ = exchange()
    assert stm.invite(10, LINK) and stm.accept(20, LINK, line) is None


@pytest.mark.parametrize("side", ["L", "R"])
def test_exact_echo_handoff_to_c40(side):
    owner = replace(OWNER, tag=vector(side))
    esp, stm, line, echo = exchange(owner)
    t = Ticket(*BOOTS, owner.session, BASE, owner.tag)
    assert decode(line, "SEL", FIXTURES) == Binding(t, 1)
    assert max(len(line), len(echo)) <= 127
    trial = Trial(t, 0)
    v = View(t, Block(3, 0, "BOTH_HIGH", True), REV, REV, "READY", True, True,
             esp_high=True, estop=False, still=True)
    assert trial.cycle(20, v, Frame(t, "SELECT", BASE)) == OFF
    assert trial.phase == "SELECTED"
    arm = esp.confirm(1020, LINK, owner, echo)
    assert arm == Frame(t, "ARM", BASE+1)
    assert stm.take_arm(30, LINK, arm)
    assert trial.cycle(30, v, arm) == OFF and trial.phase == "ARMED"
    assert not stm.take_arm(31, LINK, arm)
    assert not esp.confirm(1021, LINK, owner, echo)
    assert esp.stop_seq == LAST


def test_c_sequence_allocator_and_session_restart(host):
    ranges = [tuple(map(int, r.split())) for r in host("range").splitlines()]
    esp, stm, first, echo = exchange()
    assert (esp.binding.ticket.trial, esp.stop()) == ranges[0] == (BASE, LAST)
    stm.cancel()
    esp.retire(stopped=True, key_up=True)
    n = stm.invite(21, LINK)
    assert not esp.reserve(1010, 1000, LINK, OWNER, n)
    # A different tab starts at q=1 again. Neither the old session nor the old echo may transfer.
    other = replace(OWNER, session=2)
    second = esp.reserve(1011, 1001, LINK, other, n)
    assert first != second and stm.accept(22, LINK, second)
    assert not esp.confirm(1012, LINK, other, echo)
    assert (stm.selected.ticket.trial, esp.stop_seq) == ranges[1] == (LAST+1, LAST+SPAN)


@pytest.mark.parametrize("field,value", [
    ("esp", 0), ("stm", 0), ("esp", 100), ("stm", 12), ("ready", False), ("matched", False),
    ("mode", "SENSOR"), ("mode", "AS0"), ("age_ms", 300), ("age_ms", -1),
    ("tel_ms", 250), ("tel_ms", -1), ("tel_ms", None),
])
def test_pair_loss_at_each_boundary(field, value):
    bad = replace(LINK, **{field:value})
    esp, stm = endpoints()
    assert not esp.reserve(1000, 995, bad, OWNER, 1)
    assert not stm.invite(10, bad)
    n = stm.invite(11, LINK)
    line = esp.reserve(1000, 995, LINK, OWNER, n)
    assert not stm.accept(20, bad, line)
    assert not stm.accept(21, LINK, line)
    esp, stm, _, echo = exchange()
    assert not esp.confirm(1020, bad, OWNER, echo)
    assert esp.stop_seq == LAST and not esp.confirm(1021, LINK, OWNER, echo)
    esp, stm, _, echo = exchange()
    arm = esp.confirm(1020, LINK, OWNER, echo)
    assert not stm.take_arm(30, bad, arm)
    assert not stm.take_arm(31, LINK, arm)
    assert not esp.poll(1022, bad, OWNER)
    assert not esp.poll(1023, LINK, OWNER)


@pytest.mark.parametrize("delta", [
    dict(session=2), dict(selection=2), dict(live=False), dict(tag=vector("R")),
    dict(air=False), dict(key=False), dict(refreshed=820), dict(refreshed=1021),
])
def test_owner_loss_before_and_after_echo(delta):
    wrong = replace(OWNER, **delta)
    for confirmed in (False, True):
        esp, _, _, echo = exchange()
        if confirmed:
            assert esp.confirm(1010, LINK, OWNER, echo)
            assert not esp.poll(1020, LINK, wrong)
        else:
            assert not esp.confirm(1020, LINK, wrong, echo)
        assert esp.stop_seq == LAST and not esp.poll(1021, LINK, OWNER)


@pytest.mark.parametrize("part,value", [
    (1, b"AS0"), (2, b"00000000"), (2, b"00000064"), (3, b"0000000C"), (4, b"00000000"),
    (5, b"00000000"), (5, b"FFFFF001"), (6, b"00000002"), (6, b"00000000"),
    (7, vector("L")[:-1].encode()), (7, b"MXULF090050100"), (7, b"MXULF090050143\x00"),
    (7, b"MXULF090050143\r"), (2, b"63"), (3, b"0000000b"),
])
def test_reject_noncanonical_wrong_or_stale(part, value):
    def corrupt(data):
        fields = data.split(b",")
        fields[part] = value
        return b",".join(fields)
    esp, _, line, echo = exchange()
    _, stm = endpoints()
    assert stm.invite(10, LINK)
    assert not stm.accept(20, LINK, corrupt(line))
    assert not stm.accept(21, LINK, line)
    assert not esp.confirm(1020, LINK, OWNER, corrupt(echo))
    assert not esp.confirm(1021, LINK, OWNER, echo)


@pytest.mark.parametrize("part,value", [(4, b"00000002"), (5, b"00000049"), (7, vector("R").encode())])
def test_valid_but_different_selection_must_not_arm(part, value):
    esp, _, line, _ = exchange()
    _, stm = endpoints()
    assert stm.invite(10, LINK)
    fields = line.split(b",")
    fields[part] = value
    other_echo = stm.accept(20, LINK, b",".join(fields))
    assert other_echo  # The other selection is syntactically valid at STM.
    assert not esp.confirm(1020, LINK, OWNER, other_echo)
    assert esp.stop_seq == LAST
    assert not stm.take_arm(30, LINK, Frame(Ticket(*BOOTS, 1, BASE, OWNER.tag), "ARM", BASE+1))


@pytest.mark.parametrize("age,ok", [(49, True), (50, False), (-1, False)])
def test_queue_expiry(age, ok):
    esp, _ = endpoints()
    assert bool(esp.reserve(1000, 1000-age, LINK, OWNER, 1)) == ok


@pytest.mark.parametrize("age,ok", [(149, True), (150, False), (-1, False)])
def test_ack_and_late_replay(age, ok):
    esp, _, _, echo = exchange()
    assert bool(esp.confirm(1000+age, LINK, OWNER, echo)) == ok
    assert not esp.confirm(1151, LINK, replace(OWNER, refreshed=1150), echo)
    assert esp.stop_seq == LAST


@pytest.mark.parametrize("age,ok", [(299, True), (300, False), (-1, False)])
def test_controller_age_with_clock_wrap(age, ok):
    esp, stm = endpoints()
    start = MASK - 45
    token = stm.invite(start, LINK)
    line = esp.reserve(1000, 995, LINK, OWNER, token)
    when = (start+age) & MASK
    assert bool(stm.accept(when, LINK, line)) == ok
    esp, stm, _, echo = exchange()
    arm = esp.confirm(1010, LINK, OWNER, echo)
    assert bool(stm.take_arm(20+age, LINK, arm)) == ok
    assert not stm.take_arm(21, LINK, arm)


def test_consume_range_even_if_echo_is_lost():
    esp, stm, line, echo = exchange()
    assert not esp.poll(1150, LINK, OWNER)
    assert esp.stop() == LAST
    stm.cancel()
    assert not stm.accept(22, LINK, line)
    for stopped, key_up in ((False, False), (True, False), (False, True)):
        esp.retire(stopped=stopped, key_up=key_up)
        assert not esp.reserve(1151, 1150, LINK, replace(OWNER, session=2), 2)
    esp.retire(stopped=True, key_up=True)
    other = replace(OWNER, session=2)
    n = stm.invite(24, LINK)
    line2 = esp.reserve(1152, 1150, LINK, other, n)
    echo2 = stm.accept(25, LINK, line2)
    assert echo2 and echo != echo2
    arm = esp.confirm(1153, LINK, other, echo2)
    assert arm.seq == LAST+2 and stm.take_arm(26, LINK, arm)


@pytest.mark.parametrize("base", [BASE-1, BASE, BASE+1, LAST])
def test_old_or_overlapping_block_in_new_offer(base):
    _, stm, _, _ = exchange()
    stm.cancel()
    t = Ticket(*BOOTS, 2, base, OWNER.tag)
    line = Binding(t, stm.invite(50, LINK)).encode("SEL")
    assert not stm.accept(51, LINK, line)
    assert stm.last_seq == LAST and not stm.selected


def test_no_wrap_or_fallback_after_exhaustion():
    _, stm = endpoints()
    esp = Operator(BOOTS, MASK-SPAN+1, FIXTURES)
    line = esp.reserve(1000, 995, LINK, OWNER, stm.invite(10, LINK))
    assert stm.accept(20, LINK, line)
    assert esp.stop() == MASK and stm.last_seq == MASK
    esp.retire(stopped=True, key_up=True)
    assert not esp.reserve(1020, 1010, LINK, replace(OWNER, session=2), 2)
    stm.cancel()
    stm.round = MASK
    assert not stm.invite(30, LINK)
    for base in (0, -1, MASK-SPAN+2, MASK+1):
        assert not Operator(BOOTS, base, FIXTURES).reserve(1000, 990, LINK, OWNER, 1)


@pytest.mark.parametrize("field", ["esp", "stm"])
def test_new_boot_even_if_all_other_ids_are_reused(field):
    _, _, old, old_echo = exchange()
    pair = replace(LINK, **{field:123})
    boots = pair.esp, pair.stm
    esp = Operator(boots, BASE, FIXTURES)
    stm = Controller(boots, FIXTURES)
    _ = esp.reserve(1000, 995, pair, OWNER, stm.invite(10, pair))
    assert not stm.accept(20, pair, old)
    assert not esp.confirm(1010, pair, OWNER, old_echo)
    assert esp.stop_seq == LAST


def test_stop_preempts_late_valid_messages_and_keeps_reserved_number():
    esp, stm, line, echo = exchange()
    t = stm.selected.ticket
    assert esp.stop() == LAST
    stm.cancel()
    assert not esp.confirm(1001, LINK, OWNER, echo)
    assert not stm.take_arm(21, LINK, Frame(t, "ARM", BASE+1))
    assert not stm.accept(22, LINK, line)
    assert esp.stop_seq == LAST
    trial = Trial(t, 0)
    view = View(t, Block(3, 0, "BOTH_HIGH", True), REV, REV, "READY", True, True,
                esp_high=True, estop=False, still=True)
    trial.cycle(20, view, Frame(t, "SELECT", BASE))
    assert trial.phase == "SELECTED"
    foreign = replace(t, owner=2, trial=LAST+1)
    assert trial.cycle(21, view, Frame(foreign, "DISARM", LAST)) == OFF
    assert trial.first_fault == ("SELECTED", 21, "disarm")


@pytest.mark.parametrize("change", [
    dict(session=0), dict(selection=0), dict(air=False), dict(live=False), dict(key=False),
    dict(tag=""), dict(tag=vector("B")), dict(tag=vector("R") + " "),
])
def test_bad_owner_or_plan_cannot_reserve(change):
    esp, _ = endpoints()
    assert not esp.reserve(1000, 995, LINK, replace(OWNER, **change), 1)
    assert esp.next_seq == BASE


def test_c41_parser_does_not_treat_pc_proposal_as_a_command():
    _, _, line, echo = exchange()
    with c41.adc_host(c41.c25.CORE, c41.HERE / "stm.c") as board:
        # The fixture asserts the real STM32 parser never arms or starts PWM.
        trace = c41.run(board, ["@100", "#", line.decode(), echo.decode(),
                                "ARM,seq=73", "DISARM,seq=4167"])
    assert len(c41.select(trace, "ERR,")) == 3
    assert any("SENSOR_LINK_ONLY" in r for r in trace)
    assert c41.select(trace, "ACK,seq=4167,type=DISARM,")


@pytest.mark.parametrize("case,reason", [
    ("lock", "estop"), ("low", "k1"), ("old_dma", "adc_age"),
    ("moving", "moving"), ("uart", "transport"), ("pending", "capture"),
])
def test_valid_binding_cannot_override_c40(case, reason):
    esp, stm, _, echo = exchange()
    t = stm.selected.ticket
    trial = Trial(t, 0)
    v = View(t, Block(1, 0, "BOTH_HIGH", True), REV, REV, "READY", True, True,
             esp_high=True, estop=False, still=True)
    assert trial.cycle(20, v, Frame(t, "SELECT", BASE)) == OFF
    arm = esp.confirm(1010, LINK, OWNER, echo)
    assert stm.take_arm(30, LINK, arm)
    bad = {"lock": dict(estop=True), "low": dict(block=Block(2, 20, "BOTH_LOW", True)),
           "old_dma": dict(block=Block(2, (30-300)&MASK, "BOTH_HIGH", True)),
           "moving": dict(still=False), "uart": dict(comm_fault=True),
           "pending": dict(pending_dma=True)}
    assert trial.cycle(30, replace(v, **bad[case]), arm) == OFF
    assert trial.first_fault == ("SELECTED", 30, reason)
    assert trial.cycle(31, v, arm) == OFF and trial.phase == "ABORT"


def test_old_invitation_even_before_first_request_was_processed():
    esp, stm = endpoints()
    old = esp.reserve(1000, 995, LINK, OWNER, stm.invite(10, LINK))
    assert stm.invite(11, LINK) == 2
    assert not stm.accept(12, LINK, old) and not stm.selected
    stm.round = MASK
    assert stm.invite(13, LINK) is None


def test_wrong_sequence_and_duplicate_confirmation_cancel():
    esp, stm, _, echo = exchange()
    arm = esp.confirm(1005, LINK, OWNER, echo)
    assert not stm.take_arm(25, LINK, replace(arm, seq=arm.seq+1))
    assert not stm.take_arm(26, LINK, arm)
    assert not esp.confirm(1006, LINK, OWNER, echo)
    assert esp.stop_seq == LAST
