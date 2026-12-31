"""DV1 timing boundaries on the PC. Real STM/ESP code, simulated UART and motors."""
from pathlib import Path
import subprocess
import sys

import pytest

from test_drive_runtime import exercise
from test_track183 import boards, bridge, driver, gate, profile
from test_manual import c25, driver as native_driver
from wifi183 import crc

REPLAY = Path(__file__).resolve().parents[3] / "assets/logs/sensor_design/2026-12-31_common_drive/browser_pi_04"
sys.path.insert(0, str(REPLAY))
from replay_overlap import commands


def frame(body):
    return body + ',' + crc(body)


def feedback(lines):
    return [row for row in lines if row.startswith("FEEDBACK,")]


def window(stm, crossing=True, change=None):
    """Same 16 SETs, arrival assumptions and speed windows as carpet replay 4."""
    frames = commands()
    ticks = [389, 454, 512, 573, 634, 694, 759, 827, 906, 975, 1042, 1102, 1166, 1225, 1284, 1346]
    ops = dict(zip(ticks, frames[:-1], strict=True))
    last = frames[-1]
    if change:
        last = frame(last.rsplit(',', 1)[0].replace(*change))
        assert last != frames[-1]
    ops[1397] = '[' + (last[:34] if crossing else '')
    rows = []
    for t in sorted(set(range(315, 1401, 5)) | set(ops)):
        if not t % 5:
            step = ((int(t <= 1290), int(t <= 1270)) if t <= 1300 else
                    (1 + int(t <= 1370), 1 + int(t <= 1355)))
            rows += stm(t, ('#' if t % 100 == 0 else '.') + '%d,%d' % step)
        if t in ops:
            rows += stm(t, ops[t])
        if t in (1000, 1300):
            assert stm.status[2:4] == (['150', '-150'] if t == 1000 else ['180', '-180'])
    assert any(r.startswith("TEL,t_ms=1400,") and "command_age_ms=54," in r for r in rows)
    assert ",00000012,0000000F,0000000E,ACCEPTED,NONE," in feedback(rows)[17]
    assert stm.status[2:4] == (['180', '-180'] if crossing else ['169', '-173'])
    return last


@pytest.mark.parametrize("busy,crossing", [(19, True), (20, True), (25, True), (25, False)])
def test_set_during_tel(boards, busy, crossing):
    stm, _ = boards
    last = window(stm, crossing)
    t = 1405 if crossing else 1410
    assert not feedback(stm(t, ']' + last[34:] if crossing else last))
    assert stm.status[1:5] == ['1', '169', '-173', '-']
    ack, = feedback(stm(1400 + busy, '%'))
    state = '00000010,APPLIED' if crossing else '0000000F,ACCEPTED'
    # In the control run an APPLIED event for 15 was sent before the TEL.
    reply = '00000013' if crossing else '00000014'
    assert f",A,{last[-4:]},{reply},00000010,{state},NONE," in ack
    print(f"TEL busy {busy} ms, crossing={crossing}, applied by {t} ms, {ack}")


@pytest.mark.parametrize("target,pwm", [
    ("+0400,-0450", ['157', '-167']),  # latest goals, exactly one integral step
    ("+0000,-0500", ['0', '-180']),    # immediate one-axis cut
    ("+0000,+0000", ['0', '0']),
    ("-0500,+0500", ['0', '0']),       # mandatory rest before new directions
])
def test_new_pair_before_write(boards, target, pwm):
    stm, _ = boards
    last = window(stm, change=("+0500,-0500", target))
    assert not feedback(stm(1405, ']' + last[34:]))
    assert stm.status[2:4] == pwm
    ack, = feedback(stm(1420, '%'))
    assert f",A,{last[-4:]},00000013,00000010," in ack
    if target == "+0000,+0000":
        assert ",00000010,OUTPUT_OFF,NONE," in ack
    elif target.startswith("+0400"):
        assert ",00000010,APPLIED,NONE," in ack
    else:
        assert ",0000000E,ACCEPTED,NONE," in ack


def test_bad_crc_cannot_replace_target(boards):
    stm, _ = boards
    last = window(stm)
    stm(1405, ']' + last[34:].replace('+0500', '+0100'))
    assert stm.status[2:4] == ['169', '-173']
    event, = feedback(stm(1425, '%'))
    assert ',E,' in event and ',0000000F,0000000F,APPLIED,NONE,' in event


@pytest.mark.parametrize("elapsed", [19, 20])
def test_partial_rx_still_vetoes(boards, elapsed):
    stm, _ = boards
    last = window(stm)
    stm(1415)
    assert stm.status[2:4] == ['180', '-180']
    if elapsed == 19:
        stm(1419, ']' + last[34:])
        assert stm.status[2:4] == ['169', '-173']
    else:
        stm(1420)
        assert stm.status[1:] == ['0', '0', '0', 'apply_late', '1000', '1420']


@pytest.mark.parametrize("op,why", [('!', 'ESTOP'), ('v', 'FAULT'), ('e', 'FAULT'),
                                     ('$', 'FAULT'), ('expire', 'TARGET_EXPIRED')])
def test_terminal_ref_before_tx(boards, op, why):
    stm, _ = boards
    # The short-lived SET has 33 - (1405 - 1346 + 2 - 30) = 2 ms left.
    last = window(stm, change=(',168,', ',033,') if op == 'expire' else None)
    stm(1405, ']' + last[34:])
    assert stm.status[2:4] == ['169', '-173']
    if op == 'expire':
        stm(1406)
        assert stm.status[1] == '1'
        stm(1407)
    else:
        stm(1410, op)
    assert stm.status[1:4] == ['0', '0', '0']
    ack, = feedback(stm(1425, '%'))
    assert f",A,{last[-4:]},00000013,00000010,00000010,OUTPUT_OFF,{why}," in ack
    rows = []
    for t in range(1430, 1751, 5):
        rows += stm(t, '#' if t % 100 == 0 else '.')
        assert stm.status[2:4] == ['0', '0']
    event, = feedback(rows)
    assert f",E,{last[-4:]},00000014,00000010,00000010,STOPPED,{why}," in event


def test_no_applied_on_write_failure(boards):
    stm, _ = boards
    last = window(stm)
    stm(1402, 'w')
    stm(1405, ']' + last[34:])
    assert stm.status[1:5] == ['0', '0', '0', 'output']
    ack, = feedback(stm(1425, '%'))
    assert f",A,{last[-4:]},00000013,00000010,0000000E,OUTPUT_OFF,FAULT," in ack


@pytest.mark.parametrize("case,seconds", [("time", 2), ("time", 5), ("release", 2), ("estop", 2)])
def test_esp_accepts_delayed_ack(boards, case, seconds):
    """Hold a real request and TEL, then let the unmodified peer verify STOPPED."""
    stm, esp = boards
    held = []
    suffix = None

    def overlap(t, op):
        nonlocal suffix
        rows = []
        if t == 1155 and op.startswith('SET,'):
            suffix = ']' + op[34:]
            overlap.prefix = '[' + op[:34]
            return []
        for line in stm(t, op):
            if t == 1200 and line.startswith('TEL,'):
                held.append(line)
            else:
                rows.append(line)
        if t == 1225 and held:
            rows += held
            held.clear()
            rows += stm(t, '%')
        if t == 1195 and op.startswith('.'):
            rows += stm(t, overlap.prefix)
        if t == 1205 and suffix and op.startswith('.'):
            rows += stm(t, suffix)
            suffix = None
            assert held and stm.status[2:4] == ['180', '-162']
        if t == 1210 and case == "estop":
            rows += stm(t, '!')
            assert stm.status[2:4] == ['0', '0']
        overlap.status = stm.status
        return rows

    overlap.status = stm.status
    end = 900 + seconds*1000
    trace, _, states, replies, _ = exercise(
        (overlap, esp), command=lambda t: (500, -500), period=50, seconds=seconds,
        release=1200 if case == 'release' else end+350)
    assert not held and not suffix
    reason = dict(time="TIME_LIMIT", release="RELEASE", estop="ESTOP")[case]
    assert states[-1]['reason'] == reason and states[-1]['state'] == 'STOPPED', stm.status
    assert states[-1]['phase'] == ('LINK_ABORTED' if case == 'estop' else 'LINK_OK')
    assert any(f",OUTPUT_OFF,{reason}," in row for row in replies)
    assert any(f",STOPPED,{reason}," in row for row in replies)
    if case == 'time':
        assert any(t == end-5 and l > 0 and r < 0 for t,l,r in trace)
    assert not any(l or r for t,l,r in trace if t >= dict(time=end, release=1205, estop=1210)[case])


class TestRxDuringPI:
    @pytest.fixture(scope="class")
    def driver(self, native_driver, profile):
        # Inject into the disposable host copy only. The RX ISR sees the
        # first byte of a line just as the second axis finishes computing.
        root = native_driver.parent
        tests = Path(__file__).resolve().parents[1]
        inc = root / "drive_runtime.inc"
        supervisor = root / "drive_supervisor.inc"
        assert not inc.exists() and not supervisor.exists()
        original = (c25.CORE / "Src" / inc.name).read_text()
        step = "const char *fault = track_compute_duty_pair(next_duty, dv.pi_interval_ms);"
        assert original.count(step) == 1
        inject = """
            static bool injected;
            if (!injected && HAL_GetTick() == 1405U) {
                injected = true;
                feed("SET,");
            }
        """
        exe = root / "collision_pi"
        try:
            supervisor.write_bytes((c25.CORE / "Src" / supervisor.name).read_bytes())
            inc.write_text("static void feed(const char *line);\n" + original.replace(step, step + inject))
            subprocess.run([*c25.FLAGS, profile.flag, "-I", root, "-I", tests,
                            "-I", tests / "k1_voltage_c24", "-I", c25.CORE / "Src",
                            tests / "ground_pi_179/stm.c", c25.CORE / "Src/k1_voltage.c",
                            "-o", exe], check=True)
        finally:
            inc.unlink(missing_ok=True)
            supervisor.unlink(missing_ok=True)
        return exe

    @pytest.mark.parametrize("when", [1410, 1420])
    def test_interrupt(self, boards, when):
        stm, _ = boards
        last = window(stm, change=("+0500,-0500", "+0400,-0450"))
        stm(1405, ']' + last[34:])
        assert stm.status[1:4] == ['1', '180', '-180']
        # Finish a duplicate request, or let the original deadline elapse.
        stm(when, "]" + last[4:] if when == 1410 else ".")
        if when == 1410:
            assert stm.status[1:4] == ['1', '157', '-167'], stm.status
        else:
            assert stm.status[1:5] == ['0', '0', '0', 'apply_late']
