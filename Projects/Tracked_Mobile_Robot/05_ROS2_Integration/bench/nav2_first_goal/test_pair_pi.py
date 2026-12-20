"""Offline tests. The comparison oracle is a host-only build of the C arithmetic."""
import ctypes as ct
import itertools
from pathlib import Path
import subprocess
import tempfile
import unittest

from pair_pi import PairPI, SCALE, ZERO, limit_pair

CORE = Path(__file__).resolve().parents[3] / "03_Firmware/stm32_uart_mvp/Core"

# Exercise the actual C functions in one translation unit, without HAL or a board.
ORACLE = """
#include "speed_controller.c"
int reference(char mode, int goal, int left, int right, unsigned dt, int32_t result[4])
{
    speed_control_t ctl = {.mode=mode, .integral={result[2], result[3]}};
    speed_result_t out = calculate_proportional_pwm(goal, left, right, speed_kp_milli(mode), 100);
    out = finish_common_target(&ctl, goal, left, right, dt, 100, out);
    result[0] = out.pm[0];
    result[1] = out.pm[1];
    result[2] = ctl.integral[0];
    result[3] = ctl.integral[1];
    return out.status == SPEED_LOOP_COMPUTED;
}
"""


def begin(goals=(300, 320)):
    loop = PairPI()
    loop.receive(0, 0, goals)
    return loop


class Checks(unittest.TestCase):
    def stopped(self, loop, reason):
        self.assertEqual(loop.closed, reason)
        self.assertEqual((loop.pm, loop.integral, loop.goals), (ZERO, ZERO, ZERO))
        loop.receive(500, 500, (300, 320))
        self.assertEqual(loop.update(500, (300, 320)), ZERO)
        self.assertEqual(loop.closed, reason)

    def test_same_goal_matches_stm_math(self):
        with tempfile.TemporaryDirectory() as folder:
            work = Path(folder)
            (work / "main.h").write_text("#define TMR_DUTY_BENCH_ENABLED 1\n")
            (work / "ref.c").write_text(ORACLE)
            subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                            "-fPIC", "-shared", "-I", work, "-I", CORE/"Src", "-I", CORE/"Inc",
                            work/"ref.c", "-o", work/"ref.so"], check=True)
            ref = ct.CDLL(str(work/"ref.so")).reference
            ref.argtypes = [ct.c_char, ct.c_int, ct.c_int, ct.c_int, ct.c_uint, ct.POINTER(ct.c_int32)]
            for mode, direction, target in itertools.product(("OFF", "P", "PI"), (-1, 1), (280, 300, 320)):
                goal = direction * target
                loop, expected, now = PairPI(mode), (ct.c_int32 * 4)(), 0
                for i, speed in enumerate((310, 260, 350, 280, 310, 1, 1, 1, 510, 450, 380, 300, 0)):
                    dt = 100 if i % 2 == 0 else 120
                    now += dt
                    pair = direction * speed, direction * (240 + i*10)
                    loop.receive(now, now, (goal, goal))
                    ok = ref(mode[0].encode() if mode != "PI" else b"I", goal, *pair, dt, expected)
                    loop.update(now, pair)
                    self.assertEqual((loop.closed is None, *loop.pm, *loop.integral),
                                     (bool(ok), *expected), (mode, goal, pair))

    def test_independent_integrals_and_signs(self):
        for left, right in itertools.product((-1, 1), repeat=2):
            loop = begin((300*left, 320*right))
            expected = (67 if left > 0 else -69, 72 if right > 0 else -74)
            self.assertEqual(loop.update(0, (310*left, 310*right)), expected)
            self.assertEqual(loop.integral, (-200000, 200000))
        a, b = begin(), begin()
        for now in range(0, 2000, 100):
            for loop, speed in ((a, 310), (b, 240)):
                loop.receive(now, now, (300, 320))
                loop.update(now, (310, speed))
            self.assertEqual((a.pm[0], a.integral[0]), (b.pm[0], b.integral[0]))
            self.assertNotEqual(a.pm[1], b.pm[1])

    def test_symmetric_swap_all_goals(self):
        for a, b in itertools.product(range(280, 321), repeat=2):
            original, mirror = begin((a, b)), begin((b, a))
            self.assertEqual(original.update(0, (330, 250)), mirror.update(0, (250, 330))[::-1])
            self.assertEqual(original.integral, mirror.integral[::-1])
            self.assertTrue(all(0 < p <= 100 for p in original.pm))

    def test_one_stopped_and_reactivation(self):
        for i in (0, 1):
            loop = begin()
            loop.update(0, (280, 280))
            goals = (0, 320) if i == 0 else (300, 0)
            loop.receive(80, 80, goals)
            self.assertEqual((loop.pm[i], loop.integral[i]), ZERO)
            self.assertGreater(loop.update(100, goals)[1-i], 0)
            self.assertEqual((loop.pm[i], loop.integral[i]), ZERO)
            loop.receive(110, 110, (300, 320))
            self.stopped(loop, "restart_required")
            loop = begin(goals)
            loop.update(0, (310, 310))
            self.stopped(loop, "idle_moving")

    def test_invalid_side_stops_both(self):
        for pair, reason in [((300, 0), "lost_motion"), ((-300, 320), "direction"),
                             ((310, 1200), "nonpositive"), ((310, None), "sample")]:
            loop = begin()
            loop.update(0, (280, 280))
            loop.update(100, pair)
            self.stopped(loop, reason)

    def test_range_and_zero(self):
        self.assertEqual(limit_pair(0, -640), (0, -320))
        self.assertEqual(limit_pair(640, -600), (320, -300))
        self.stopped(begin((319.9, 320)), "turn_resolution")
        for value in (279.99, 0.01, -147, 321, float('nan')):
            self.stopped(begin((320, value)), "outside_band")
        for pair, reason in [(ZERO, "zero"), ((-300, 320), "restart_required")]:
            loop = begin()
            loop.update(0, (310, 310))
            loop.receive(30, 30, pair)
            self.stopped(loop, reason)

    def test_no_double_integration_and_timeout(self):
        loop = begin()
        loop.update(0, (310, 310))
        loop.receive(80, 80, (320, 300))
        self.assertEqual(loop.integral, (-200000, 200000))
        loop.update(100, (310, 310))
        self.assertEqual(loop.integral, ZERO)
        loop.update(100, (310, 310))
        self.stopped(loop, "sample")
        loop = begin()
        loop.update(0, (310, 310))
        loop.update(100, (310, 310))
        self.assertTrue(loop.poll(149))
        loop.receive(150, 150, (300, 320))
        self.stopped(loop, "expired")
        loop = begin()
        loop.update(0, (310, 310))
        loop.poll(121)
        self.stopped(loop, "feedback_gap")

    def test_abort_and_bad_input(self):
        for reason in ("cancel", "emergency_stop", "owner_closed"):
            loop = begin()
            loop.update(0, (300, 300))
            loop.stop(reason)
            self.stopped(loop, reason)

        for now, stamp, reason in ((50, 51, "stamp"), (160, 0, "stamp"), (-1, 0, "clock")):
            loop = PairPI()
            loop.receive(now, stamp, (300, 320))
            self.stopped(loop, reason)

    def test_no_command_or_feedback(self):
        loop = PairPI()
        loop.update(0, (300, 320))
        self.stopped(loop, "no_command")
        loop = begin()
        loop.update(0, (300, 320), valid=False)
        self.stopped(loop, "sample")

    def test_limit_and_unwind(self):
        loop = begin((320, -320))
        loop.update(0, (1, -1))
        self.assertEqual(loop.pm, (100, -100))
        self.assertEqual(loop.integral, ZERO)
        for now in range(100, 1001, 100):
            loop.receive(now, now, (320, -320))
            loop.update(now, (200, -200))
        self.assertEqual(loop.integral, (10*SCALE, 10*SCALE))
        loop.update(1100, (330, -330))
        self.assertEqual(loop.integral, (9800000, 9800000))


if __name__ == "__main__":
    unittest.main(verbosity=2)
