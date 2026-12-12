"""Continuous forward commands with a renewable short watchdog deadline."""
import math
import threading
import time


class ContinuousDrive(threading.Thread):
    def __init__(self, car, halted, shutdown, *, clock=time.monotonic):
        super().__init__(daemon=True)
        self.car, self.halted, self.shutdown = car, halted, shutdown
        self.clock = clock
        self.lock = threading.Lock()
        self.closed = threading.Event()
        self.active = False
        self.expires = 0.0
        self.last_time = clock()
        self.unreported = 0.0
        self.speed = self.angle = None
        self.error = None
        self.last_command_time = self.last_time
        self.ramped_speed = 0.0

    def _account(self, now):
        if self.active:
            self.unreported += max(0, now - self.last_time)
        self.last_time = now

    def _stop(self, now):
        self._account(now)
        if self.active:
            try:
                self.car.stop()
            finally:
                self.active = False
                self.speed = None
                self.ramped_speed = 0.0

    def stop(self):
        with self.lock:
            self._stop(self.clock())

    def take_movement(self):
        with self.lock:
            self._account(self.clock())
            value, self.unreported = self.unreported, 0.0
            return value

    def update(self, decision, captured, deadline, *, enabled):
        with self.lock:
            now = self.clock()
            self._account(now)
            if self.error is not None:
                raise RuntimeError('Motor watchdog failed') from self.error
            if (not enabled or decision.speed <= 0 or self.halted.is_set()
                    or self.shutdown.is_set() or not math.isfinite(captured)
                    or not 0 <= now - captured < 0.75 or now >= deadline):
                self._stop(now)
                return
            # Main loop must renew at least every 200 ms. Camera age and session
            # deadline can expire sooner. The watchdog runs independently of sonar.
            self.expires = min(now + 0.2, captured + 0.75, deadline)
            try:
                dt = max(0, now - self.last_command_time)
                if not self.active:
                    angle = decision.angle  # Position steering before starting.
                    self.ramped_speed = min(10, decision.speed)
                else:
                    # Limit steering change to 90 degrees/sec. Slowdowns are
                    # immediate; only acceleration is ramped (16 speed units/sec).
                    delta = decision.angle - self.angle
                    step = min(abs(delta), 90 * dt)
                    angle = self.angle + math.copysign(step, delta)
                    self.ramped_speed = min(decision.speed, self.ramped_speed + 16 * dt)
                speed = max(1, min(decision.speed, round(self.ramped_speed)))
                steering_changed = self.angle != angle
                if steering_changed:
                    self.car.set_dir_servo_angle(angle)
                    self.angle = angle
                if not self.active or self.speed != speed or steering_changed:
                    # SunFounder forward() computes rear-wheel differential
                    # speeds from the current steering angle. Refresh on turns.
                    self.car.forward(speed)
                self.speed = speed
                self.active = True
                self.last_command_time = now
            except Exception:
                self.car.stop()
                self.active = False
                raise

    def check(self):
        with self.lock:
            now = self.clock()
            if self.halted.is_set() or self.shutdown.is_set() or now >= self.expires:
                self._stop(now)

    def run(self):
        try:
            while not self.closed.is_set() and not self.shutdown.is_set():
                self.check()
                self.closed.wait(0.01)
        except Exception as error:
            self.error = error
            self.halted.set()
        finally:
            self.stop()

    def close(self):
        self.closed.set()
        if self.is_alive():
            self.join(timeout=1)
        self.stop()
