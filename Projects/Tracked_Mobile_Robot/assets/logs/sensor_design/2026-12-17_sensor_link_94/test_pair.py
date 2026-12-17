"""Test data classification only. No motors, serial interface or current model."""
import contextlib
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from pair_window import HERE, read, staged
from replay import RUNS, history


def simulated(dl=600, dr=500, lead='left', n=24):
    alone = [(110, 0), (250, 0), (400, 0)] if lead == 'left' else [(0, 110), (0, 250), (0, 400)]
    signed = [(x if dl > 0 else -x, y if dr > 0 else -y) for x, y in alone]
    return [('pc', i, 100*i, 100, l, r) for i, (l, r) in
            enumerate(signed + [(dl, dr)]*n, start=1)]


class PairTest(unittest.TestCase):
    def test_all_directions_and_both_orders(self):
        for (key, l, r) in [('W',600,500), ('S',-600,-500), ('A',-600,500), ('D',600,-500)]:
            for lead in ['left', 'right']:
                with self.subTest(key=key, lead=lead):
                    result = staged(simulated(l, r, lead), key, lead)
                    self.assertEqual((result['left_cps'],result['right_cps']), (10*l,10*r))
                    self.assertEqual((result['lead_only_ms'],result['start_ms'],result['end_ms']),
                                     (300, 500, 2500))
                    self.assertTrue(result['both_within_5pct_span'])

    def test_peaks_do_not_merge_between_intervals(self):
        rows = simulated(400, 400)
        rows[10] = (*rows[10][:4], 800, 400)
        rows[15] = (*rows[15][:4], 400, 900)
        result = staged(rows,'W','left')
        self.assertEqual(result['left_peak_abs_cps'],8000)
        self.assertEqual(result['right_peak_abs_cps'],9000)
        self.assertEqual(result['peak_common_floor_cps'],4000)
        self.assertFalse(result['both_within_5pct_span'])

    def test_lost_or_repeated_sample(self):
        a = simulated()
        for data in [a[:8]+a[9:], a[:8]+a[7:], a[:8]+a[:20]]:
            with self.assertRaises(ValueError):
                staged(data,'W','left')

    def test_stall_drift_direction_and_stop(self):
        for idx, pair in [(0,(-100,0)), (1,(1,0)), (1,(100,1)),
                          (15,(0,300)), (15,(2,300)), (15,(300,0)), (15,(300,-300))]:
            a = simulated()
            a[idx] = (*a[idx][:4], *pair)
            with self.assertRaises(ValueError):
                staged(a,'W','left')

    def test_missing_lead_or_second_and_short_overlap(self):
        for data in [simulated()[3:], simulated()[:3], simulated(n=21)]:
            with self.assertRaises(ValueError):
                staged(data,'W','left')

    def test_old_forward_and_reverse(self):
        for args, expected in zip(RUNS,[(-884.5,-833), (1027,1026), (966.5,987)]):
            result = history(*args)
            self.assertEqual((result['left_cps'],result['right_cps']),expected)
            self.assertEqual(result['duration_ms'],2000)

    def test_four_independent_runs_90_are_not_joint(self):
        path = HERE.with_name('2026-12-17_sensor_link_90')
        with contextlib.redirect_stdout(io.StringIO()):
            log = [row for row in read(path/'stm_usb.txt') if row[0] >= '21:41:20']
        for run in json.loads((path/'summary.json').read_text()):
            data = [r for r in log if run['start_seq'] <= r[1] <= run['end_seq']]
            self.assertEqual(len(data), run['change_intervals'])
            with self.assertRaisesRegex(ValueError, 'distinct'):
                staged(data, 'W' if run['direction'] == 'forward' else 'S', run['track'])

    def test_staged_from_raw_timer_wrap(self):
        # Synthetic fixture: TIM3 counts down, TIM5 counts up through the wrap.
        left, right = 10, 2**32-10
        with TemporaryDirectory() as folder:
            f = Path(folder)/'usb.txt'
            with f.open('w') as out:
                for _, seq, ms, _, dl, dr in [('pc',0,0,100,0,0)] + simulated():
                    left = (left-dl) % (2**16)
                    right = (right+dr) % (2**32)
                    print(f'2000-01-01T00:00:00.000 ENC,seq={seq},t_ms={ms},tim3={left},tim5={right}',file=out)
            result = staged(list(read(f)), 'W', 'left')
        self.assertEqual((result['left_cps'],result['right_cps']), (6000,5000))

    def test_simultaneous_93_is_not_staged(self):
        with contextlib.redirect_stdout(io.StringIO()):
            log = list(read(HERE.with_name('2026-12-17_sensor_link_93')/'stm_usb.txt'))
        for key, start in zip('WSAD', [420,1001,1398,1659]):
            data = [r for r in log if start <= r[1] < start+11]
            self.assertEqual(len(data),11)
            with self.assertRaisesRegex(ValueError, 'distinct'):
                staged(data,key,'left')


if __name__ == '__main__':
    unittest.main()
