"""C-60: exercise independent ESP and STM admission checks on the host only."""
import pytest

from test_c48 import boards, bridge, build_bridge, driver, exercise, gate, next_bridge, old, process, select
from test_recovery import handshake, sample


def test_esp_restart_after_left_does_not_allow_second_selection(boards, next_bridge):
    stm, esp = boards
    adc_tick = 300

    def record(t, op="."):
        nonlocal adc_tick
        if op == "#":
            adc_tick = t
        response = stm(t, op)
        record.status = stm.status
        return response

    result, on, _, _ = exercise((record, esp), "L")
    assert result["phase"] == "LINK_OK" and len(on) == 500

    # Keep 100 ms ADC updates continuous while no ESP is delivering messages.
    for t in range(adc_tick + 100, 8001, 100):
        stm(t, "#")
    # The old STM is still running. The second ESP has no knowledge of the left run.
    with process(next_bridge) as new:
        handshake(stm, new, 8000)
        for t in range(8100, 9201, 100):
            sample(stm, new, t, t - 7450, "H")
            if t < 8900:
                continue
            now = t - 7450 + 10
            snapshot = old.snapshot(new, now)
            if snapshot.get("k44"):
                break
        assert snapshot.get("k44"), snapshot
        request = select("R", ticket=snapshot["k44"]).replace("b=99,", "b=100,")
        ok, frame = new(now + 1, request)
        assert ok == "WS 1" and frame.startswith("SEL,AS1,")
        replies = stm(t + 20, frame)
        assert not any(r.startswith("ECHO,AS1,") for r in replies)
        assert stm.status[1:4] == ["0", "0", "0"]


def test_right_request_expires_before_uart(gate, driver, tmp_path, monkeypatch):
    # Reproduce one possible reason for the JSON message on a fresh STM.
    # Advance only the host fixture clock between WS admission and UART work.
    host = (old.HERE / "esp.c").read_text()
    trace = 'printf("WS %u\\n", accepted);'
    assert host.count(trace) == 1
    (tmp_path / "esp.c").write_text(host.replace(
        trace, trace + " if (accepted) mock_now_ms += WIFI_CONTROL_QUEUE_MS;"))
    with monkeypatch.context() as patch:
        patch.setattr(old, "HERE", tmp_path)
        delayed = build_bridge(gate, 102)
    with process(driver) as stm, process(delayed) as esp:
        handshake(stm, esp, 0)
        for t in (100, 200, 300):
            sample(stm, esp, t, t + 550, "H")
        ticket = old.snapshot(esp, 860)["k44"]
        outputs = esp(862, select("R", ticket).replace("b=99,", "b=102,"))
        assert "WS 1" in outputs and not any(r.startswith("SEL,") for r in outputs)
        assert esp.status[1:] == ["0", "link_not_ready"]
        assert stm.status[1:4] == ["0", "0", "0"]
