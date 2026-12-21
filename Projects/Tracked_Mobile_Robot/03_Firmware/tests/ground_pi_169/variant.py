"""Exercise independent launch settings in verify.py's disposable project."""
import argparse
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'ground_pi_145'))
import check145 as pivot


def check(pm, browser):
    base = pivot.base
    original = base.instrument

    def signed(w):
        original(w)
        pivot.instrument(w)
        # Keep the two fields equal. Only the selected turn setting can reject this pair.
        path = w/'lanes69.inc'
        marker = '            assert(!start_sent);'
        change = pivot.test.base.c.change
        path.write_text(change(path.read_text(), marker, marker + f"""
            if (CASE("stale_uart")) mutate(body,"lo={pm},hi={pm},","lo=90,hi=90,");"""))

    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        page = base.build(w)
        assert 'SENSOR-LINK 169' in page or 'SENSOR-LINK 176' in page
        base.exercise(w, 'match400', 400, 5, 2100)
        if browser:
            from browser133 import web, trial
            with TemporaryDirectory() as profile, web.Chrome(Path(profile)) as chrome:
                chrome.resize(980, 900)
                trial(w, chrome, page, 400, 5, 2100, turn_pm=pm)

    with TemporaryDirectory() as tmp:
        w = Path(tmp)
        with patch.object(base, 'instrument', signed):
            assert base.build(w) == page
        for turn in 'AD':
            # A stale page still requests the old nominal 90.
            pivot.run(w, turn, 'stale_start', 'IDLE', turn_pm=90)
            pivot.run(w, turn, 'stale_uart', 'ABORTED', 'stm_rejected', turn_pm=pm)
            pivot.run(w, turn, 'match400', turn_pm=pm)
            pivot.run(w, turn, 'skew', 'ABORTED', 'ground_skew', turn_pm=pm)
        pivot.run(w, 'L', 'match400', turn_pm=pm)
        if browser:
            with TemporaryDirectory() as profile, web.Chrome(Path(profile)) as chrome:
                chrome.resize(980, 900)
                for turn in 'ADL':
                    with patch.dict(os.environ, TMR_TEST_TURN='A' if turn == 'L' else turn):
                        trial(w, chrome, page, 400, 5, 2100, motion=turn, turn_pm=pm)
    print(f'PASS turn {pm}, straight 90, lifted 95/90 (host only)')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('pm', type=int, choices=(95, 100))
    parser.add_argument('--browser', action='store_true')
    args = parser.parse_args()
    assert __debug__
    check(args.pm, args.browser)
