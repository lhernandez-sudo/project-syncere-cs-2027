"""Bounded echo polling across Robot HAT Pin implementations.

Wrap the existing D2/D3 sensor without wiring changes or HAT resets. Classify
complete no-return pulses separately from missing edges. Physical checks remain required.
"""
import time
import threading
import math


NO_RETURN_MIN_US = 60000
NO_RETURN_MAX_US = 85000


def navigation_distance(measured_cm, error, pulse_us):
    """Translate the observed long no-return pulse into an open-space decision.

    400 is a navigation sentinel, NOT a measured 400 cm clearance. Only a
    complete 60–85 ms pulse qualifies. Missing/stuck edges remain faults.
    A nonreflective object can also produce no return: this is not proof of
    obstacle absence. Camera/person/sign checks must remain active.
    """
    if math.isfinite(measured_cm) and measured_cm > 0:
        return measured_cm
    if (error == 'no_return' and pulse_us is not None and math.isfinite(pulse_us)
            and NO_RETURN_MIN_US <= pulse_us <= NO_RETURN_MAX_US):
        return 400.0
    return -1.0


class UltrasonicReader:
    def __init__(self, sensor, *, clock=time.monotonic, sleep=time.sleep):
        self.sensor = sensor
        self.clock, self.sleep = clock, sleep
        self.last_error = None
        self.timeout = 0.03
        self.last_trigger = float('-inf')
        self.last_pulse_us = None
        self.backend = 'polling'
        self.callback = None
        self.edge_lock = threading.Lock()
        self.edges_ready = threading.Event()
        self.armed = False
        self.rise = self.fall = None
        gpio = getattr(sensor.echo, 'gpio', None)
        if gpio is not None:
            self.echo_level = lambda: gpio.value
        else:
            self.echo_level = sensor.echo.value
        chip = getattr(type(sensor.echo), '_chip', None)
        if chip is not None and hasattr(sensor.echo, '_pin_num'):
            import lgpio
            pin = sensor.echo._pin_num
            lgpio.gpio_free(chip, pin)
            lgpio.gpio_claim_alert(chip, pin, lgpio.BOTH_EDGES, lgpio.SET_PULL_DOWN)
            self.callback = lgpio.callback(chip, pin, lgpio.BOTH_EDGES, self._edge)
            self.backend = 'lgpio edge timestamps'

    def _edge(self, chip, gpio, level, tick):
        with self.edge_lock:
            if not self.armed:
                return
            if level == 1 and self.rise is None:
                self.rise = tick
            elif level == 0 and self.rise is not None and self.fall is None:
                self.fall = tick
                self.edges_ready.set()

    def _edge_pulse(self):
        with self.edge_lock:
            self.rise = self.fall = None
            self.edges_ready.clear()
            self.armed = True
        try:
            self._trigger()
            # Allow delivery latency: pulse duration uses kernel nanosecond ticks,
            # not the time the Python callback happens to run.
            self.edges_ready.wait(0.1)
            with self.edge_lock:
                if self.rise is None:
                    self.last_error = 'no_echo_rising_edge'
                    return None
                if self.fall is None:
                    self.last_error = 'echo_did_not_fall'
                    return None
                return (self.fall - self.rise) / 1_000_000_000
        finally:
            with self.edge_lock:
                self.armed = False

    def _trigger(self):
        self.last_trigger = self.clock()
        self.sensor.trig.on()
        try:
            self.sleep(0.00001)
        finally:
            self.sensor.trig.off()

    def _wait(self, level):
        deadline = self.clock() + self.timeout
        while self.clock() < deadline:
            if int(self.echo_level()) == level:
                return self.clock()
        return None

    def _read(self):
        self.last_pulse_us = None
        # Separate acoustic pings, including retries, to avoid stale echoes.
        self.sleep(max(0, 0.06 - (self.clock() - self.last_trigger)))
        self.sensor.trig.off()
        if self._wait(0) is None:
            self.last_error = 'echo_stuck_high_before_trigger'
            return -1.0
        self.sleep(0.001)
        if self.callback is not None:
            duration = self._edge_pulse()
            if duration is None:
                return -1.0
        else:
            self._trigger()
            start = self._wait(1)
            if start is None:
                self.last_error = 'no_echo_rising_edge'
                return -1.0
            end = self._wait(0)
            if end is None:
                self.last_error = 'echo_did_not_fall'
                return -1.0
            duration = end - start
        self.last_pulse_us = round(duration * 1_000_000, 1)
        if NO_RETURN_MIN_US <= self.last_pulse_us <= NO_RETURN_MAX_US:
            self.last_error = 'no_return'
            return -1.0
        distance = duration * 34330 / 2
        if not 2 <= distance <= 400:
            self.last_error = 'pulse_outside_2_to_400_cm'
            return -1.0
        self.last_error = None
        return round(distance, 2)

    def read(self, times=3):
        for _ in range(max(1, min(times, 3))):
            value = self._read()
            if value > 0 or self.last_error == 'no_return':
                return value
        return -1.0

    def close(self):
        if self.callback is not None:
            self.callback.cancel()
        self.sensor.close()
