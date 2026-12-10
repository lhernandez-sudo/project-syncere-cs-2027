import unittest
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch
from ultrasonic_reader import UltrasonicReader, navigation_distance
from traffic_driver import TrafficRules, Observation


class EchoTiming(unittest.TestCase):
    def test_complete_long_pulse_is_no_return_not_edge_fault(self):
        reader = self.make_reader('silent')
        reader.callback = Mock()
        reader._edge_pulse = Mock(return_value=0.07072)
        self.assertEqual(reader.read(), -1)
        self.assertEqual(reader.last_error, 'no_return')
        self.assertEqual(reader._edge_pulse.call_count, 1)
        self.assertEqual(navigation_distance(-1, reader.last_error, reader.last_pulse_us), 400)
        reader._edge_pulse = Mock(return_value=0.03)
        reader.read(times=1)
        self.assertEqual(reader.last_error, 'pulse_outside_2_to_400_cm')
        self.assertEqual(navigation_distance(-1, reader.last_error, reader.last_pulse_us), -1)

    def test_faults_never_become_open_space(self):
        for error in ('no_echo_rising_edge', 'echo_did_not_fall',
                      'echo_stuck_high_before_trigger', 'pulse_outside_2_to_400_cm', None):
            self.assertEqual(navigation_distance(-1, error, 70720), -1)
        for pulse in (None, 0, 30000, 100000, float('nan')):
            self.assertEqual(navigation_distance(-1, 'no_return', pulse), -1)
        self.assertEqual(navigation_distance(15, None, 875), 15)

    def test_open_space_preserves_people_stop_sign_and_close_object_stops(self):
        distance = navigation_distance(-1, 'no_return', 70720)
        rules = TrafficRules(speed=12, stop_cm=20)
        self.assertGreater(rules.decide(Observation(False, False, distance, None), 0).speed, 0)
        self.assertEqual(rules.decide(Observation(True, False, distance, None), 1).speed, 0)
        # Person hold has expired before a newly encountered sign.
        self.assertEqual(rules.decide(Observation(False, True, distance, None), 3).speed, 0)
        self.assertEqual(rules.decide(Observation(False, True, distance, None), 5.9).speed, 0)
        self.assertGreater(rules.decide(Observation(False, True, distance, None), 6).speed, 0)
        self.assertEqual(rules.decide(Observation(False, False, 15, None), 7).speed, 0)
        self.assertEqual(rules.decide(Observation(False, False, -1, None), 8).speed, 0)

    def test_lgpio_timestamp_capture_and_cleanup(self):
        class Pin:
            _chip = 4
            _pin_num = 22
            def value(self):
                return 0
        registered = []
        callback = Mock()
        def register(chip, pin, edge, handler):
            registered.append(handler)
            return callback
        lgpio = SimpleNamespace(gpio_free=Mock(), gpio_claim_alert=Mock(),
                                callback=register, BOTH_EDGES=3, SET_PULL_DOWN=32)
        def pulse():
            registered[0](0, 22, 1, 1000000000)
            registered[0](0, 22, 0, 1001200000)
        sensor = SimpleNamespace(echo=Pin(), trig=SimpleNamespace(on=pulse, off=lambda: None), close=Mock())
        with patch.dict(sys.modules, {'lgpio': lgpio}):
            reader = UltrasonicReader(sensor)
            self.assertEqual(reader.backend, 'lgpio edge timestamps')
            self.assertAlmostEqual(reader.read(), 20.6, delta=0.02)
            self.assertEqual(reader.last_pulse_us, 1200)
            lgpio.gpio_claim_alert.assert_called_once_with(4, 22, 3, 32)
            reader.close()
            callback.cancel.assert_called_once()
            sensor.close.assert_called_once()

    def make_reader(self, mode):
        class Clock:
            now = 0.0
            def __call__(self):
                self.now += 0.000001
                return self.now
            def sleep(self, seconds):
                self.now += seconds
        clock = Clock()
        class GPIO:
            trigger_time = None
            @property
            def value(self):
                if mode == 'high':
                    return 1
                if mode == 'silent' or self.trigger_time is None:
                    return 0
                elapsed = clock.now - self.trigger_time
                return int(0.0002 <= elapsed <= 0.0014)
        gpio = GPIO()
        trig = SimpleNamespace(off=lambda: None,
                               on=lambda: setattr(gpio, 'trigger_time', clock.now))
        sensor = SimpleNamespace(trig=trig, echo=SimpleNamespace(gpio=gpio))
        return UltrasonicReader(sensor, clock=clock, sleep=clock.sleep)

    def test_both_edges_produce_distance(self):
        reader = self.make_reader('pulse')
        self.assertAlmostEqual(reader.read(), 20.6, delta=0.1)
        self.assertIsNone(reader.last_error)

    def test_pin_with_only_public_value_method(self):
        original = self.make_reader('pulse')
        gpio = original.sensor.echo.gpio
        original.sensor.echo = SimpleNamespace(value=lambda: gpio.value)
        reader = UltrasonicReader(original.sensor, clock=original.clock, sleep=original.sleep)
        self.assertAlmostEqual(reader.read(), 20.6, delta=0.1)
        self.assertIsNone(reader.last_error)

    def test_missing_edges_remain_invalid(self):
        for mode, error in [('high', 'echo_stuck_high_before_trigger'),
                            ('silent', 'no_echo_rising_edge')]:
            reader = self.make_reader(mode)
            self.assertEqual(reader.read(), -1)
            self.assertEqual(reader.last_error, error)

    def test_retries_invalid_values(self):
        reader = self.make_reader('pulse')
        reader._read = Mock(side_effect=[-2, -1, 20])
        self.assertEqual(reader.read(), 20)
        self.assertEqual(reader._read.call_count, 3)


if __name__ == '__main__':
    unittest.main()
