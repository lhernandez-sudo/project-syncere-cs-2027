import threading
import unittest
from unittest.mock import Mock
from continuous_drive import ContinuousDrive
from traffic_driver import Decision


class SmoothDriving(unittest.TestCase):
    def make_driver(self):
        self.now = 10.0
        self.car = Mock()
        self.halted, self.shutdown = threading.Event(), threading.Event()
        return ContinuousDrive(self.car, self.halted, self.shutdown, clock=lambda: self.now)

    def test_renewals_keep_wheels_running_without_repeated_stops(self):
        driver = self.make_driver()
        for _ in range(5):
            driver.update(Decision(12, 0, 'clear'), self.now, 30, enabled=True)
            self.now += 0.1
            driver.check()
        speeds = [call.args[0] for call in self.car.forward.call_args_list]
        self.assertEqual(speeds[0], 10)
        self.assertEqual(speeds, sorted(speeds))
        self.assertLessEqual(max(speeds), 12)
        self.car.stop.assert_not_called()
        self.car.set_dir_servo_angle.assert_called_once_with(0)
        self.assertAlmostEqual(driver.take_movement(), 0.5)

    def test_steering_slews_and_refreshes_rear_wheel_differential(self):
        driver = self.make_driver()
        driver.update(Decision(12, 0, 'straight'), self.now, 30, enabled=True)
        for expected in (9, 18, 27, 30):
            self.now += 0.1
            driver.update(Decision(10, 30, 'turn'), self.now, 30, enabled=True)
            self.assertAlmostEqual(driver.angle, expected)
        self.assertEqual(self.car.forward.call_count, 5)
        self.car.stop.assert_not_called()
        driver.update(Decision(0, 0, 'stop sign'), self.now, 30, enabled=True)
        self.car.stop.assert_called_once()

    def test_slowdown_is_immediate_and_restart_ramps_again(self):
        driver = self.make_driver()
        driver.update(Decision(12, 0, 'clear'), self.now, 30, enabled=True)
        self.now += 0.5
        driver.update(Decision(12, 0, 'clear'), self.now, 30, enabled=True)
        self.assertEqual(driver.speed, 12)
        driver.update(Decision(6, 0, 'slow'), self.now, 30, enabled=True)
        self.assertEqual(driver.speed, 6)
        driver.stop()
        driver.update(Decision(12, 0, 'restart'), self.now, 30, enabled=True)
        self.assertEqual(driver.speed, 10)

    def test_faster_cruise_ramps_without_exceeding_target(self):
        driver = self.make_driver()
        for _ in range(7):
            driver.update(Decision(18, 0, 'clear'), self.now, 30, enabled=True)
            self.now += 0.1
            driver.check()
        speeds = [call.args[0] for call in self.car.forward.call_args_list]
        self.assertEqual(speeds[0], 10)
        self.assertEqual(speeds[-1], 18)
        self.assertEqual(speeds, sorted(speeds))
        self.car.stop.assert_not_called()

    def test_stale_loop_stops_even_without_another_update(self):
        driver = self.make_driver()
        driver.update(Decision(12, 0, 'clear'), 10, 30, enabled=True)
        self.now = 10.21
        driver.check()
        self.car.stop.assert_called_once()
        self.assertFalse(driver.active)

    def test_camera_and_session_expiry_override_renewal_window(self):
        for captured, deadline in ((9.3, 30), (10, 10.05)):
            driver = self.make_driver()
            driver.update(Decision(12, 0, 'clear'), captured, deadline, enabled=True)
            self.now = 10.06
            driver.check()
            self.car.stop.assert_called_once()

    def test_hazard_voice_stop_and_preview(self):
        driver = self.make_driver()
        driver.update(Decision(12, 0, 'clear'), 10, 30, enabled=False)
        self.car.forward.assert_not_called()
        driver.update(Decision(12, 0, 'clear'), 10, 30, enabled=True)
        driver.update(Decision(0, 0, 'person or sign'), 10, 30, enabled=True)
        self.assertFalse(driver.active)
        driver.update(Decision(12, 0, 'clear'), 10, 30, enabled=True)
        self.halted.set()
        driver.check()
        self.assertFalse(driver.active)
        driver.update(Decision(12, 0, 'clear'), 10, 30, enabled=True)
        self.assertFalse(driver.active)


if __name__ == '__main__':
    unittest.main()
