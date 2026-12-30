"""Native C on a PC with simulated registers and UART timing. No hardware access."""
import json
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

import pytest

HERE = Path(__file__).resolve().parent
FW = HERE.parents[4] / "03_Firmware"
sys.path.insert(0, str(FW / "tests/track_183"))
from test_track183 import boards, bridge, c25, driver as native_driver, gate, profile
from wifi183 import crc


def commands():
    with ZipFile(HERE / 'capture.zip') as z:
        trial = json.loads(z.read("trial-3779865176-2588294236-3813487039.json"))
    # Keep all command values, ages and ACK references. Use the PC fixture's IDs.
    requests = [e for e in trial['events'] if e.get('dv1') in ('BEGIN', 'SET')]
    frames = []
    for i, item in enumerate(requests):
        words = item['wire'].split(',')
        assert crc(','.join(words[:-1])) == words[-1]
        words[3:5] = ['00000063', '0000000B']
        words[6] = f'{72+i:08X}'
        if not i:
            words[7] = '00000002'
        msg = ','.join(words[:-1])
        frames.append(msg + ',' + crc(msg))
    assert len(frames) == 17
    return frames


@pytest.fixture(scope="module")
def driver(native_driver, profile):
    # Pin the pre-mailbox control and UART code in the disposable host tree.
    # The current firmware is exercised separately by test_drive_mailbox.py.
    root = native_driver.parent
    version = "a4fef447eae8dc3eb23b917b7796ef32569af09b"
    for name in ("uart_mvp_protocol.c", "air48.inc", "drive_runtime.inc",
                 "ground179.inc", "track183.inc"):
        (root / name).write_bytes(subprocess.check_output(
            ["git", "show", f"{version}:./stm32_uart_mvp/Core/Src/{name}"], cwd=FW))
    # Only instrument the PC harness. The stock '~' test command assumes the
    # output is still pending, which is false for a 25 ms completion.
    tests = FW / "tests"
    src = (tests / "ground_pi_179/stm.c").read_text()
    guard = "assert(huart1.busy && dry44.pending && g179.pending && !s_line_len);"
    assert src.count(guard) == 1
    src = src.replace(guard, """
            assert(huart1.busy && !s_line_len && !ring_buffer_available(&s_rx_rb));
            if (ms <= 1420) {
                assert(dry44.pending && dv.queued_ack && g179.pending);
                assert(dv.ack.report.accepted_seq == 16 && g179.pending_ms == 1400);
            } else if (dry44.active) {
                assert(dry44.pending && dv.queued_ack && !g179.pending);
                assert(dv.ack.report.accepted_seq == 16 && g179.updates == 2);
            } else {
                assert(air48.off == 1420);
            }""")
    host = root / "collision.c"
    host.write_text(src)
    exe = root / "collision"
    subprocess.run([*c25.FLAGS, profile.flag, "-I", root, "-I", tests,
                    "-I", tests / "k1_voltage_c24", "-I", c25.CORE / "Src",
                    host, c25.CORE / "Src/k1_voltage.c", "-o", exe], check=True)
    return exe


@pytest.fixture(scope="module")
def matcher(tmp_path_factory):
    exe = tmp_path_factory.mktemp("dv1_match") / "match"
    subprocess.run([*c25.FLAGS, "-DTMR_TRACK183_ENABLED=1", "-I", FW / "shared",
                    HERE / "match.c", "-o", exe], check=True)
    return exe


@pytest.mark.parametrize("busy, crossing", [(19, True), (20, True), (25, True), (25, False)])
def test_set_crossing_tel(boards, busy, crossing, matcher):
    stm, _ = boards
    frames = commands()
    # Approximate arrivals from the recorded ESP SET intervals and STM TEL ages.
    ticks = [389, 454, 512, 573, 634, 694, 759, 827, 906, 975, 1042, 1102, 1166, 1225, 1284, 1346]
    ops = dict(zip(ticks, frames[:-1], strict=True))
    # '[' holds the next TEL in the mock UART. In the control case the
    # SET begins only after the controller has applied the new PWM pair.
    ops[1397] = '[' + (frames[16][:34] if crossing else '')
    if crossing:
        ops[1405] = ']' + frames[16][34:]
    else:
        ops[1410] = frames[16]
    ops[1400 + busy] = '~'
    rows = []
    for t in sorted(set(range(315, 1441, 5)) | set(ops)):
        if t in ops and ops[t] == '~':
            rows.extend(stm(t, ops[t]))
        # The completion callback already polls the same sample tick.
        if not t % 5 and ops.get(t) != "~":
            # The first PI window uses 180/140 CPS, then 340/310 CPS.
            step = ((int(t <= 1290), int(t <= 1270)) if t <= 1300 else
                    (1 + int(t <= 1370), 1 + int(t <= 1355)))
            rows.extend(stm(t, ('#' if t % 100 == 0 else '.') + '%d,%d' % step))
        if t in ops and ops[t] != '~':
            rows.extend(stm(t, ops[t]))
        if t in (1000, 1300) or (t == 1405 and crossing):
            expected = ['150', '-150'] if t == 1000 else ['180', '-180']
            assert stm.status[2:4] == expected
    fb = [line for line in rows if line.startswith("FEEDBACK,")]
    assert ",00000012,0000000F,0000000E,ACCEPTED,NONE," in fb[17]
    assert any(r.startswith("TEL,t_ms=1400,") and "command_age_ms=54," in r for r in rows)
    if not crossing:
        assert stm.status[1:5] == ['1', '169', '-173', '-']
        assert any(',00000010,0000000F,ACCEPTED,NONE,' in f for f in fb[18:])
    elif busy == 19:
        assert stm.status[1:5] == ['1', '169', '-173', '-']
        assert ",00000013,00000010,0000000E,ACCEPTED,NONE," in fb[18]
    else:
        assert stm.status[1:] == ['0', '0', '0', 'apply_late', '1000', '1420']
        assert ",00000014,00000010,0000000E,OUTPUT_OFF,FAULT," in fb[18]
        assert len(fb) == 19
        # The missing ACK for 16 leaves the ESP peer at 15. A later event
        # for 16 does not match. Verify with the actual shared receiver.
        data = '\n'.join([frames[0], frames[-1], fb[17], fb[18]]) + '\n'
        subprocess.run([matcher], input=data, text=True, check=True)
    print(f"TEL busy {busy} ms, crossing={crossing}, simulated STM status {stm.status}")
