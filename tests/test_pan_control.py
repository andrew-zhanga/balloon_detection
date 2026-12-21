import unittest
from control.pan_control import PanController


class PanControllerTests(unittest.TestCase):
    def test_center_and_lost_target_hold_position(self):
        c = PanController()
        for t, error in ((0, 0), (.1, 20), (.2, None), (100, None)):
            self.assertEqual(c.update(error, 640, t), 90)

    def test_both_directions_and_reverse(self):
        c = PanController()
        c.update(160, 640, 0)
        self.assertLess(c.update(160, 640, .1), 90)
        angle = c.angle
        c.reverse()
        self.assertGreater(c.update(160, 640, .2), angle)

    def test_speed_limits_and_stale_frame_cap(self):
        c = PanController()
        c.update(320, 640, 0)
        self.assertGreaterEqual(c.update(320, 640, 10), 87.5)
        for i in range(1000):
            c.update(320, 640, 10 + i / 30)
        self.assertEqual(c.angle, 45)
        for i in range(1000):
            c.update(-320, 640, 50 + i / 30)
        self.assertEqual(c.angle, 135)

    def test_paused_and_dead_zone_stop_filter_drift(self):
        c = PanController()
        c.update(200, 640, 0)
        c.update(200, 640, .1)
        angle = c.angle
        self.assertEqual(c.update(0, 640, .2), angle)
        self.assertEqual(c.update(200, 640, .3, enabled=False), angle)

    def test_frame_rate_independence(self):
        positions = []
        for fps in (15, 30, 60):
            c = PanController()
            for i in range(fps + 1):
                c.update(160, 640, i / fps)
            positions.append(c.angle)
        self.assertLess(max(positions) - min(positions), 1e-6)

    def test_invalid_parameters(self):
        for kwargs in ({'minimum': 140}, {'direction': 0}, {'dead_zone': 1}, {'max_speed': -1}):
            with self.assertRaises(ValueError):
                PanController(**kwargs)


if __name__ == '__main__':
    unittest.main()
