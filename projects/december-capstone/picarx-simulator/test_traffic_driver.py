"""Traffic policy and motor interlocks, tested without real hardware."""

import unittest
from unittest.mock import Mock, patch

from traffic_driver import (Decision, Observation, TrafficRules, execute,
                            read_distance, road_status, validate_calibration)


def scene(*, human=False, sign=False, distance=80, road=(True, True, True)):
    return Observation(human, sign, distance, road)


class TrafficTests(unittest.TestCase):
    def test_camera_only_is_explicit_and_preserves_person_and_sign_stops(self):
        self.assertEqual(TrafficRules().decide(scene(distance=None, road=None), 0).speed, 0)
        rules = TrafficRules(camera_only=True, speed=10)
        self.assertEqual(rules.decide(scene(distance=None, road=None), 0).speed, 10)
        self.assertEqual(rules.decide(scene(human=True, distance=None, road=None), 1).speed, 0)
        self.assertEqual(rules.decide(scene(sign=True, distance=None, road=None), 3).speed, 0)
        self.assertEqual(rules.decide(scene(sign=True, distance=None, road=None), 5.9).speed, 0)
        self.assertEqual(rules.decide(scene(sign=True, distance=None, road=None), 6).speed, 10)

    def test_straight_only_keeps_hazard_rules_without_claiming_road_tracking(self):
        self.assertEqual(TrafficRules().decide(scene(road=None), 0).angle, 0)
        self.assertGreater(TrafficRules().decide(scene(road=None), 0).speed, 0)
        self.assertEqual(TrafficRules().decide(scene(human=True, road=None), 0).speed, 0)
        self.assertEqual(TrafficRules().decide(scene(sign=True, road=None), 0).speed, 0)
        self.assertEqual(TrafficRules().decide(scene(distance=-1, road=None), 0).speed, 0)
        self.assertEqual(TrafficRules().decide(scene(distance=20, road=None), 0).speed, 0)

    def test_person_stops_and_clear_view_must_persist(self):
        rules = TrafficRules()
        self.assertEqual(rules.decide(scene(human=True), 0).speed, 0)
        self.assertEqual(rules.decide(scene(), 0.9).speed, 0)
        self.assertGreater(rules.decide(scene(), 1.1).speed, 0)

    def test_stop_sign_waits_even_when_detection_disappears(self):
        rules = TrafficRules()
        self.assertEqual(rules.decide(scene(sign=True), 0).speed, 0)
        self.assertEqual(rules.decide(scene(), 2.9).speed, 0)
        self.assertGreater(rules.decide(scene(), 3).speed, 0)

    def test_visible_served_sign_does_not_cause_infinite_repeated_stops(self):
        rules = TrafficRules()
        rules.decide(scene(sign=True), 0)
        self.assertGreater(rules.decide(scene(sign=True), 3).speed, 0)
        self.assertGreater(rules.decide(scene(sign=True), 4).speed, 0)

    def test_human_overrides_served_sign(self):
        rules = TrafficRules()
        rules.decide(scene(sign=True), 0)
        rules.decide(scene(sign=True), 3)
        self.assertEqual(rules.decide(scene(human=True, sign=True), 4).speed, 0)
        self.assertEqual(rules.decide(scene(sign=True), 4.9).speed, 0)

    def test_new_sign_requires_clear_interval_and_actual_motion_to_rearm(self):
        rules = TrafficRules()
        rules.decide(scene(sign=True), 0)
        rules.decide(scene(sign=True), 3)
        rules.decide(scene(), 4)
        rules.decide(scene(), 7)
        self.assertTrue(rules.sign_served)  # Preview never pretends to travel.
        rules.record_motion(1.1)
        rules.decide(scene(), 8)
        self.assertFalse(rules.sign_served)
        self.assertEqual(rules.decide(scene(sign=True), 9).speed, 0)

    def test_obstacle_invalid_and_nonfinite_readings_stop(self):
        for value in (29, 0, -1, float('nan'), float('inf')):
            with self.subTest(value=value):
                self.assertEqual(TrafficRules().decide(scene(distance=value), 0).speed, 0)
        self.assertGreater(TrafficRules().decide(scene(distance=30), 0).speed, 0)

    def test_corrections_lost_road_and_ambiguous_print(self):
        rules = TrafficRules()
        self.assertEqual(rules.decide(scene(road=(True, True, False)), 0).angle, -20)
        self.assertEqual(rules.decide(scene(road=(False, True, True)), 0).angle, 20)
        self.assertEqual(rules.decide(scene(road=(False, False, False)), 0).speed, 0)
        self.assertEqual(rules.decide(scene(road=(True, False, True)), 0).speed, 0)

    def test_calibration_supports_dark_or_light_road(self):
        data = validate_calibration({'road': [800]*3, 'background': [3000]*3})
        self.assertEqual(road_status([900, 1000, 2900], data), (True, True, False))
        data = validate_calibration({'road': [3000]*3, 'background': [800]*3})
        self.assertEqual(road_status([2900, 1000, 900], data), (True, False, False))
        with self.assertRaises(ValueError):
            validate_calibration({'road': [800]*3, 'background': [850]*3})
        with self.assertRaises(ValueError):
            road_status([100, float('nan'), 200], data)

    def test_nearest_echo_and_invalid_echo(self):
        car = Mock()
        car.ultrasonic.read.side_effect = [80, 25, 90]
        with patch('traffic_driver.time.sleep'):
            self.assertEqual(read_distance(car), 25)
        car.ultrasonic.read.side_effect = [80, -1, 90]
        with patch('traffic_driver.time.sleep'):
            self.assertEqual(read_distance(car), -1)

    def test_preview_never_steers_or_moves(self):
        car = Mock()
        execute(car, Decision(15, -20, 'test'), drive=False, pulse=0.08)
        car.forward.assert_not_called()
        car.set_dir_servo_angle.assert_not_called()
        self.assertEqual(car.stop.call_count, 2)

    def test_interrupt_always_stops_motors(self):
        car = Mock()
        with patch('traffic_driver.time.sleep', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                execute(car, Decision(15, -20, 'test'), drive=True, pulse=0.08)
        self.assertEqual(car.method_calls[-1][0], 'stop')


if __name__ == '__main__':
    unittest.main()
