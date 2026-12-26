"""C-49a. Restart the host processes independently, keeping production latches intact."""
import json

import pytest

from test_c48 import old, process, select, driver, bridge, next_bridge, gate, offline_page


def check_off(stm):
    assert stm.status[1:4] == ["0", "0", "0"], stm.status


def handshake(stm, esp, offset):
    # As in the C-48 fixture, the ESP startup sequence generator returns 70.
    assert esp(500) == ["\x18"]
    assert esp(600) == ["\x18", "DISARM,seq=70"]
    ack = stm(offset+50, "DISARM,seq=70")
    assert [item for line in ack for item in esp(610, line)] == ["PING,seq=71"], ack
    pong = stm(offset+70, "PING,seq=71")
    assert not [item for line in pong for item in esp(630, line)], pong
    check_off(stm)


def sample(stm, esp, tick, pc, inputs):
    rows = stm(tick, "#" + inputs)
    check_off(stm)
    for row in rows:
        for reply in esp(pc, row):
            assert reply.startswith("E41,AIR048,"), reply
            assert not stm(tick+10, reply)
            check_off(stm)
    return rows


def original_pair(stm, esp, usb_only=False):
    stm(1, "!")
    handshake(stm, esp, 0)
    for t in range(100, 901, 100):
        rows = sample(stm, esp, t, t+550, "L" if usb_only or t < 400 else "J")
    assert esp(1460, "=") == ["MATCH 11 99"]
    assert any("ESTOP_ACTIVE" in row for row in rows)
    assert any(("state=BOTH_LOW" if usb_only else "state=J7_ONLY") in row for row in rows)
    assert not old.snapshot(esp, 1461).get("k44")
    if usb_only:
        return
    stm(920, "~")
    rows = sample(stm, esp, 1000, 1550, "J")
    assert any("ESTOP_LATCHED" in row for row in rows)
    assert not old.snapshot(esp, 1551).get("k44")


@pytest.mark.parametrize("locked,rails,can_select", [
    (True, "L", False),   # USB only
    (True, "H", False),   # high rails must never override S0
    (False, "J", False),  # released but no motor rail
    (False, "H", True),   # an explicit new selection is still needed
])
def test_restart_stm_then_esp(driver, bridge, next_bridge, locked, rails, can_select):
    with process(bridge) as esp:
        with process(driver) as first:
            original_pair(first, esp, rails == "L")
        # New STM process, old ESP process. The STM clock restarted.
        with process(driver) as stm:
            stm(1, "!" if locked else "~")
            first_rails = "L2" if rails == "L" else "J2"
            for t in range(100, 601, 100):
                sample(stm, esp, t, 1600+t, first_rails)
            assert esp(2201, "~") == ["RESTART"]
            assert not old.snapshot(esp, 2202).get("k44")
            assert esp(2203, select()) == ["WS 0"]
            # Fresh ESP process, no more communication with the old one.
            with process(next_bridge) as new:
                handshake(stm, new, 600)
                for t in range(700, 1201, 100):
                    rows = sample(stm, new, t, t-50, first_rails)
                assert new(1161, "=") == ["MATCH 12 100"]
                assert not old.snapshot(new, 1162).get("k44")
                assert any(("ESTOP_ACTIVE" if locked else "DISARMED") in r for r in rows)
                for t in range(1300, 2001, 100):
                    rows = sample(stm, new, t, t-50, rails+"2")
                final = {"L":"BOTH_LOW", "J":"J7_ONLY", "H":"BOTH_HIGH"}[rails]
                assert any("state="+final in r for r in rows)
                assert new(1960, "=") == ["MATCH 12 100"]
                clock = 1961
                snap = old.snapshot(new, clock)
                if snap.get("wait44"):
                    # The last 50 ms of the offer are reserved for renewal.
                    assert can_select and not snap.get("k44")
                    sample(stm, new, 2100, 2050, rails+"2")
                    clock = 2061
                    snap = old.snapshot(new, clock)
                assert bool(snap.get("k44")) == can_select, snap
                assert not snap["owner"] and not snap["sel"]
                # Same numeric session and ticket counters, wrong ESP boot.
                assert new(clock+1, select(ticket=snap.get("k44") or 1)) == ["WS 0"]
                check_off(stm)
                if can_select:
                    msg = select(ticket=snap["k44"]).replace("b=99,", "b=100,")
                    ok, frame = new(clock+2, msg)
                    assert ok == "WS 1" and frame.startswith("SEL,AS1,")
                    echo, = stm(clock+53, frame)
                    assert echo.startswith("ECHO,AS1,") and ",SEL," in echo
                    assert stm.status[2:4] == ["0", "0"]
                    # End without requesting ARM, START or KEEP.
                    stm(clock+54, "$")
                    check_off(stm)


def test_esp_reset_alone_cannot_clear_stm_latch(driver, bridge, next_bridge):
    with process(driver) as stm:
        with process(bridge) as esp:
            original_pair(stm, esp)
        with process(next_bridge) as new:
            handshake(stm, new, 1000)
            for t in range(1100, 1901, 100):
                rows = sample(stm, new, t, t-450, "J")
            assert new(1460, "=") == ["MATCH 11 100"]
            assert any("ESTOP_LATCHED" in r for r in rows)
            assert not old.snapshot(new, 1461).get("k44")
            check_off(stm)


def test_no_reset_keeps_estop_latched_through_relay_cycle(driver, bridge, tmp_path):
    """C-50. Closing K1 after releasing S0 must not offer a trial without a reset."""
    views = []
    with process(driver) as stm, process(bridge) as esp:
        original_pair(stm, esp)  # Locked at boot, J7 high, then S0 released.
        for t in range(1100, 4100, 100):
            if t == 2300:
                stm(t - 50, "!")  # Re-lock S0 while J8 still reads high.
                check_off(stm)
            rails = "H" if t < 2900 else "J" if t < 3500 else "L"
            rows = sample(stm, esp, t, t + 550, rails)
            view = old.snapshot(esp, t + 561)
            assert view["phase"] == "WAIT"
            assert not (view.get("k44") or view.get("wait44"))
            assert not any(view[k] for k in ("owner", "ticket", "sel", "left", "right"))
            views.append([t, view])
            if t in (2200, 2800, 3400, 4000):
                expected = {"H": "BOTH_HIGH", "J": "J7_ONLY", "L": "BOTH_LOW"}[rails]
                reason = "ESTOP_LATCHED" if t == 2200 else "ESTOP_ACTIVE"
                assert any("state=" + expected in row for row in rows)
                assert any(reason in row for row in rows)
                assert esp(t + 562, "=") == ["MATCH 11 99"]

    with old.c25.Chrome(tmp_path) as chrome:
        chrome.page(offline_page(bridge))
        assert chrome.evaluate("peer.onopen();sent.pop()") == "HELLO"
        assert chrome.evaluate(json.dumps(views) + """.every(([t, x]) => {
            clock=t+561;feed(x);
            return arm.disabled && !air.checked && !side.value && !sent.length
                && result.textContent === '준비 잠금 · 전압과 통신 확인 중';
        })""")


def test_idle_voltage_gate_and_estop_before_rail_decay(driver, next_bridge, tmp_path):
    """C-49c. S0 must revoke a fresh offer even before J8 discharges."""
    with process(driver) as stm, process(next_bridge) as esp:
        stm(1, "~")
        handshake(stm, esp, 0)

        views = []

        def observe(t, rails):
            rows = sample(stm, esp, t, t+550, rails+"2")
            view = old.snapshot(esp, t+561)
            assert view["phase"] == "WAIT" and not any(view[k] for k in (
                "owner", "ticket", "sel", "left", "right", "lc", "rc"))
            views.append([t, view])
            return rows, view

        for t in range(100, 901, 100):
            rows, view = observe(t, "J")
            assert not (view.get("k44") or view.get("wait44"))
        assert esp(1462, "=") == ["MATCH 12 100"]
        assert any("state=J7_ONLY" in row for row in rows)
        offers = []
        for t in range(1000, 2001, 100):
            rows, view = observe(t, "H")
            if view.get("k44"):
                offers.append(view["k44"])
        assert offers and (view.get("k44") or view.get("wait44"))
        assert any("state=BOTH_HIGH" in row for row in rows)

        stm(2020, "!")
        for t in range(2100, 3601, 100):
            rows, view = observe(t, "H" if t < 2600 else "J" if t < 3100 else "L")
            assert not (view.get("k44") or view.get("wait44"))
            if t in (2500, 3000, 3600):
                rail = {2500: "BOTH_HIGH", 3000: "J7_ONLY", 3600: "BOTH_LOW"}[t]
                assert any("state="+rail in row for row in rows)
                assert any("ESTOP_ACTIVE" in row for row in rows)
        check_off(stm)

    # Replay actual host-firmware snapshots into the unmodified C-48 UI logic.
    # With both controls untouched, a visible voltage confirmation must never arm.
    with old.c25.Chrome(tmp_path) as chrome:
        chrome.page(offline_page(next_bridge))
        assert chrome.evaluate("peer.onopen();sent.pop()") == "HELLO"
        messages = chrome.evaluate(json.dumps(views) + """.map(([t, x])=>{
            clock=t+561;feed(x);
            if(!arm.disabled || air.checked || side.value || sent.length) throw Error(t);
            return result.textContent;
        })""")
        locked = "준비 잠금 · 전압과 통신 확인 중"
        matched = "전압과 통신 확인됨"
        for (t, view), text in zip(views, messages, strict=True):
            expected = matched if view.get("k44") or view.get("wait44") else locked
            assert text == expected, (t, view, text)
        assert messages[0] == locked and messages[19] == matched
        assert all(text == locked for text in messages[20:])


def test_c52_release_after_boot_then_restart_under_high_rails(driver, bridge, tmp_path):
    """Host only. MATCH with a latched stop and RESTART with a disarmed MCU both block."""
    views = []
    with process(bridge) as esp:
        # Begin at the ESP boot for which the STM still sampled S0 active.
        with process(driver) as stm:
            stm(1, "!")
            handshake(stm, esp, 0)
            for t in range(100, 2100, 100):
                if t == 900:
                    stm(t-50, "~")
                rows = sample(stm, esp, t, t+550, "J" if t < 1300 else "H")
                if t in (800, 1200, 2000):
                    assert esp(t+560, "=") == ["MATCH 11 99"]
                    reason = "ESTOP_ACTIVE" if t == 800 else "ESTOP_LATCHED"
                    assert any("state=FAULT" in line and reason in line for line in rows)
                    views.append(old.snapshot(esp, t+561))
        with process(driver) as restarted:
            restarted(1, "~")
            for t in range(100, 1100, 100):
                rows = sample(restarted, esp, t, t+2600, "H2")
            assert any("state=DISARMED" in line for line in rows)
            assert esp(3610, "~") == ["RESTART"]
            views.append(old.snapshot(esp, 3611))
            assert esp(3612, select()) == ["WS 0"]
            check_off(restarted)

    assert all(not (v.get("k44") or v.get("wait44") or v["owner"]) for v in views)
    with old.c25.Chrome(tmp_path) as chrome:
        chrome.page(offline_page(bridge))
        assert chrome.evaluate("peer.onopen();sent.pop()") == "HELLO"
        assert chrome.evaluate(json.dumps(views) + """.every(x => {
            clock+=100; feed(x);
            return arm.disabled && !sent.length &&
                result.textContent === '준비 잠금 · 전압과 통신 확인 중';
        })""")
