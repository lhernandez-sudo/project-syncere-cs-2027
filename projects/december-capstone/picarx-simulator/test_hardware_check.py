"""Verify bench-test cleanup; these tests never access motors."""
import unittest
from unittest.mock import Mock, patch

from hardware_check import motor_check, servo_check


class CleanupTests(unittest.TestCase):
    def test_motor_interruption_stops(self):
        car = Mock()
        with patch('hardware_check.time.sleep', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                motor_check(car)
        self.assertEqual(car.method_calls[-1][0], 'stop')

    def test_servo_interruption_centers_and_stops(self):
        car = Mock()
        with patch('hardware_check.time.sleep', side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                servo_check(car)
        self.assertEqual(car.set_dir_servo_angle.call_args.args, (0,))
        self.assertEqual(car.method_calls[-1][0], 'stop')


if __name__ == '__main__':
    unittest.main()
