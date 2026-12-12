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
        car.set_cam_tilt_angle.assert_called_with(20)
        # Even a sign in an old frame cannot be reused after a head move.
        self.assertEqual(update(10.4, 10.1, [PARTIAL])[:2], (True, False))
        block, sign, _ = update(10.7, 10.4, [PARTIAL])
        self.assertTrue(block and sign)
        self.assertEqual(rules.decide(Observation(False, sign, 100, None), 10.7).speed, 0)
        car.set_cam_tilt_angle.assert_called_with(0)
        self.assertTrue(update(11.5, 11.2)[0])
        self.assertEqual(rules.decide(Observation(False, True, 100, None), 13.6).speed, 0)
        self.assertGreater(rules.decide(Observation(False, True, 100, None), 13.8).speed, 0)
        self.assertFalse(update(13.8, 13.5)[0])
        self.assertEqual(sweep.phase, 'idle')
        car.forward.assert_not_called()

    def test_failed_search_stays_stopped_and_ignores_duplicate_frames(self):
        car = Mock()
        sweep = RoadsideSweep(car)
        def update(now, captured, trigger=False):
            return sweep.update(now=now, captured=captured, detections=(), trigger=trigger, served=False)
        update(0, 0, True)
        update(0.7, 0.4)
        self.assertEqual(sweep.index, 1)
        update(0.8, 0.4)
        self.assertEqual(sweep.index, 1)  # Old pose frame cannot advance search.
        update(1.4, 1.0)
        update(2.1, 1.7)
        self.assertEqual(sweep.phase, 'failed')
        self.assertTrue(update(3.5, 3.2)[0])
        self.assertEqual([c.args[0] for c in car.set_cam_tilt_angle.call_args_list], [20, -20, 0])

    def test_distant_side_sign_does_not_start_stop_timer_and_creep_is_bounded(self):
        car = Mock()
        sweep = RoadsideSweep(car, side_stop_area=0.15)
        far = SimpleNamespace(label='stop sign', box=(0.7, 0.2, 0.9, 0.5))
        def step(now, captured, boxes=(), trigger=False):
            return sweep.update(now=now, captured=captured, detections=boxes,
                                trigger=trigger, served=False)
        step(0, 0, trigger=True)
        self.assertEqual(step(0.6, 0.3, [far])[:2], (True, False))
        self.assertEqual(sweep.phase, 'return_far')
        self.assertTrue(step(0.8, 0.7)[0])
        self.assertEqual(step(1.2, 0.9)[:2], (False, False))
        self.assertEqual(sweep.phase, 'creep')
        sweep.record_motion(sweep.creep_limit + 0.01)
        self.assertTrue(step(1.6, 1.3)[0])
        self.assertEqual(sweep.phase, 'search')
        near = SimpleNamespace(label='stop sign', box=(0.4, 0.1, 0.95, 0.8))
        self.assertEqual(step(2.2, 1.9, [near])[:2], (True, True))
        car.forward.assert_not_called()

    def test_calibrated_sweep_retries_empty_frame_and_never_serves_opposite_view(self):
        car = Mock()
        sweep = RoadsideSweep(car, side_stop_area=0.15)
        def step(now, captured, boxes=(), trigger=False):
            return sweep.update(now=now, captured=captured, detections=boxes,
                                trigger=trigger, served=False)
        step(0, 0, trigger=True)
        step(0.6, 0.3)
        self.assertEqual(sweep.index, 0)  # One empty settled scan is not enough.
        step(0.9, 0.6)
        self.assertEqual(sweep.index, 1)
        block, force, _ = step(1.5, 1.2, [PARTIAL])
        self.assertTrue(block)
        self.assertFalse(force)  # Never start the timer from another pose.
        self.assertEqual(sweep.phase, 'failed')

    def test_served_sign_does_not_restart_sweep(self):
        car = Mock()
        sweep = RoadsideSweep(car)
        self.assertFalse(sweep.update(now=1, captured=1, detections=[PARTIAL], trigger=True, served=True)[0])
        car.stop.assert_not_called()


if __name__ == '__main__':
    unittest.main()
