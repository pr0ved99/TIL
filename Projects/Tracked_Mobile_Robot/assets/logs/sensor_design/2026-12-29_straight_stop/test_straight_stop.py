"""Regression and rejection tests on the archived numeric observations."""
import unittest

from analyze import HERE, analyze, process, read_csv


class StraightStop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        rows = read_csv(HERE/'led.csv')
        cls.sample = rows[rows['run'] == 142]

    def test_saved_positions_and_edges(self):
        for (result, _, _), edge, extra in zip(process(), [228, 213], [.3712, .259]):
            with self.subTest(run=result['run']):
                self.assertEqual(result['red_edges_by_percent'][50], [[edge-150, edge]]*2)
                self.assertEqual(result['pads']['by_reference'][1]['to_peak_mm'], extra)
                for key in ('pads', 'body'):
                    self.assertEqual(result[key]['peak_frame'], edge+1)
                    self.assertLess(result[key]['by_reference'][1]['to_final_mm'], 0)
                for name in ('stm32_off_frame', 'stop_distance_mm', 'stop_delay_ms'):
                    self.assertIsNone(result[name])

    def test_missing_frame(self):
        with self.assertRaisesRegex(ValueError, 'sequence'):
            analyze(142, self.sample[1:])

    def test_failed_lamp(self):
        sample = self.sample.copy()
        sample['red_image_left'] = 0
        with self.assertRaisesRegex(ValueError, 'contrast'):
            analyze(142, sample)

    def test_power_loss(self):
        sample = self.sample.copy()
        sample['green_power'][228:] = 5
        with self.assertRaisesRegex(ValueError, 'power'):
            analyze(142, sample)

    def test_no_falling_edge(self):
        sample = self.sample.copy()
        sample['red_image_right'][200:] = 100
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            analyze(142, sample)

    def test_extra_pulse(self):
        sample = self.sample.copy()
        sample['red_image_right'][270:275] = 100
        with self.assertRaisesRegex(ValueError, 'ambiguous'):
            analyze(142, sample)

    def test_different_edges(self):
        sample = self.sample.copy()
        sample['red_image_left'][228] = 100
        with self.assertRaisesRegex(ValueError, 'disagreeing'):
            analyze(142, sample)


if __name__ == '__main__':
    unittest.main()
