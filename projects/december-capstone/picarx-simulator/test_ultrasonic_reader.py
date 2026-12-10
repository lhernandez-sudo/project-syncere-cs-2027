import unittest
from types import SimpleNamespace
from unittest.mock import Mock
from ultrasonic_reader import UltrasonicReader


class EchoTiming(unittest.TestCase):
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
