import unittest
from unittest.mock import Mock
from types import SimpleNamespace
from roadside_sweep import RoadsideSweep, partial_sign_at_edge
from traffic_driver import TrafficRules, Observation


PARTIAL = SimpleNamespace(label='stop sign', box=(0.85, 0.1, 1, 0.6))


class SweepTests(unittest.TestCase):
    def test_partial_sign_stops_and_forward_view_required_before_resume(self):
        car = Mock()
        sweep = RoadsideSweep(car)
        rules = TrafficRules()
        def update(now, captured, detections=(), trigger=False):
            return sweep.update(now=now, captured=captured, detections=detections,
                                trigger=trigger, served=rules.sign_served)
        self.assertTrue(partial_sign_at_edge([PARTIAL]))
        self.assertEqual(update(10, 9.9, trigger=True)[:2], (True, False))
        car.stop.assert_called_once()
        car.set_cam_tilt_angle.assert_called_with(-20)
        # Even a sign in an old frame cannot be reused after a head move.
        self.assertEqual(update(10.4, 10.1, [PARTIAL])[:2], (True, False))
        block, sign, _ = update(10.7, 10.4, [PARTIAL])
        self.assertTrue(block and sign)
        self.assertEqual(rules.decide(Observation(False, sign, 100, None), 10.7).speed, 0)
        self.assertEqual(rules.decide(Observation(False, True, 100, None), 13.6).speed, 0)
        self.assertGreater(rules.decide(Observation(False, True, 100, None), 13.8).speed, 0)
        self.assertTrue(update(13.8, 13.5)[0])
        car.set_cam_tilt_angle.assert_called_with(0)
        self.assertTrue(update(14, 13.9)[0])
        self.assertFalse(update(14.5, 14.2)[0])
        car.forward.assert_not_called()

    def test_failed_search_stays_stopped_and_ignores_duplicate_frames(self):
        car = Mock()
        sweep = RoadsideSweep(car)
        def update(now, captured, trigger=False):
            return sweep.update(now=now, captured=captured, detections=(), trigger=trigger, served=False)
        update(0, 0, True)
        update(0.7, 0.4)
        update(0.8, 0.4)
        self.assertEqual(sweep.samples, 1)
        update(0.9, 0.6)
        update(1.6, 1.3)
        update(1.9, 1.6)
        update(2.6, 2.3)
        update(2.9, 2.6)
        self.assertEqual(sweep.phase, 'failed')
        self.assertTrue(update(3.5, 3.2)[0])
        self.assertEqual([c.args[0] for c in car.set_cam_tilt_angle.call_args_list], [-20, 20, 0])

    def test_served_sign_does_not_restart_sweep(self):
        car = Mock()
        sweep = RoadsideSweep(car)
        self.assertFalse(sweep.update(now=1, captured=1, detections=[PARTIAL], trigger=True, served=True)[0])
        car.stop.assert_not_called()


if __name__ == '__main__':
    unittest.main()
