"""Bounded echo polling across Robot HAT Pin implementations.

Wrap the existing D2/D3 sensor; do not change wiring, reset the HAT, or treat
missing echoes as clear space. Physical distance checks are still required.
"""
import time


class UltrasonicReader:
    def __init__(self, sensor, *, clock=time.monotonic, sleep=time.sleep):
        self.sensor = sensor
        self.clock, self.sleep = clock, sleep
        self.last_error = None
        self.timeout = 0.03
        self.last_trigger = float('-inf')
        gpio = getattr(sensor.echo, 'gpio', None)
        if gpio is not None:
            self.echo_level = lambda: gpio.value
        else:
            self.echo_level = sensor.echo.value

    def _wait(self, level):
        deadline = self.clock() + self.timeout
        while self.clock() < deadline:
            if int(self.echo_level()) == level:
                return self.clock()
        return None

    def _read(self):
        # Separate acoustic pings, including retries, to avoid stale echoes.
        self.sleep(max(0, 0.06 - (self.clock() - self.last_trigger)))
        self.sensor.trig.off()
        if self._wait(0) is None:
            self.last_error = 'echo_stuck_high_before_trigger'
            return -1.0
        self.sleep(0.001)
        self.last_trigger = self.clock()
        self.sensor.trig.on()
        try:
            self.sleep(0.00001)
        finally:
            self.sensor.trig.off()
        start = self._wait(1)
        if start is None:
            self.last_error = 'no_echo_rising_edge'
            return -1.0
        end = self._wait(0)
        if end is None:
            self.last_error = 'echo_did_not_fall'
            return -1.0
        distance = (end - start) * 34330 / 2
        if not 2 <= distance <= 400:
            self.last_error = 'pulse_outside_2_to_400_cm'
            return -1.0
        self.last_error = None
        return round(distance, 2)

    def read(self, times=3):
        for _ in range(max(1, min(times, 3))):
            value = self._read()
            if value > 0:
                return value
        return -1.0

    def close(self):
        self.sensor.close()
