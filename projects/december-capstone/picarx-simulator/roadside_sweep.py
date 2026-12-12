"""Stopped camera search; partial detected signs count, unseen signs do not."""
from sign_proximity import sign_area


class RoadsideSweep:
    def __init__(self, car, side_stop_area=None, side_angle=20):
        self.car = car
        self.side_stop_area = side_stop_area
        self.angles = (side_angle, -side_angle, 0)
        self.creep_limit = 0.8
        self.motion = 0.0
        self.creep_started = 0.0
        self.phase = 'idle'
        self.moved = 0.0
        self.index = 0
        self.last_capture = None
        self.samples = 0

    def record_motion(self, seconds):
        if self.phase == 'creep':
            self.motion += max(0, seconds)

    def move(self, angle, now):
        self.car.stop()
        # Physical left/right uses tilt on this swapped-servo assembly.
        self.car.set_cam_tilt_angle(angle)
        self.moved = now
        self.last_capture = None
        self.samples = 0

    def update(self, *, now, captured, detections, trigger, served):
        """Return (block_motion, force_sign_stop, reason). Never drives motors."""
        if self.phase == 'creep':
            if served:
                self.phase = 'idle'
                return False, False, ''
            if self.motion < self.creep_limit and now - self.creep_started < 3:
                return False, False, 'Roadside approach: camera forward; slow creep before next check'
            self.phase, self.index = 'search', 0
            self.move(self.angles[0], now)
        if self.phase == 'idle':
            if not trigger or served:
                return False, False, ''
            self.phase, self.index = 'search', 0
            self.move(self.angles[0], now)
        if self.phase in ('search', 'hold', 'failed') and served:
            self.phase = 'return'
            self.move(0, now)
        # Ignore inference begun before the servo settled; never reuse side
        # detections as permission to move forward.
        if captured < self.moved + 0.2:
            return True, self.phase in ('hold', 'hold_return'), 'Camera sweep: stopped; waiting for settled view'
        if self.phase == 'hold_return':
            self.phase = 'hold_forward'
        if self.phase == 'hold_forward':
            if served:
                self.phase = 'idle'
                return False, False, 'Three-second stop complete; camera already forward'
            return True, True, 'Stop sign: camera forward; completing 3-second stop'
        if self.phase == 'return_far':
            self.phase = 'creep'
            self.motion, self.creep_started = 0.0, now
            return False, False, 'Roadside approach: fresh forward view; creep slowly'
        if self.phase == 'return':
            self.phase = 'idle'
            return False, False, 'Camera forward; fresh forward view acquired'
        if self.phase == 'search':
            if sign_area(detections) >= 0.005:
                if (self.side_stop_area is not None and self.angles[self.index] == self.angles[0]
                        and sign_area(detections) < self.side_stop_area):
                    ratio = sign_area(detections) / self.side_stop_area
                    # Longer forward intervals while far away, shorter near
                    # the calibrated stopping size. All forward guards remain.
                    self.creep_limit = max(0.45, min(1.4, 0.4 + 1.2 * (1-ratio)))
                    self.phase = 'return_far'
                    self.move(0, now)
                    return True, False, 'Roadside sign still distant: returning camera forward before creep'
                if self.side_stop_area is not None and self.index != 0:
                    # A box in an uncalibrated view cannot establish arrival.
                    # Re-check the calibrated pose instead of stopping early.
                    self.phase = 'failed'
                    self.move(0, now)
                    return True, False, 'Stop: sign found outside calibrated side; check side calibration'
                self.phase = 'hold_return'
                self.move(0, now)
                return True, True, 'Roadside sign reached: stop 3 seconds; returning head during hold'
            if captured != self.last_capture:
                self.samples += 1
                self.last_capture = captured
            if self.samples >= (2 if self.side_stop_area is not None else 1):
                self.index += 1
                if self.index < 3:
                    self.move(self.angles[self.index], now)
                else:
                    self.phase = 'failed'
            return True, False, 'Camera sweep: stopped; searching left/right for roadside sign'
        return True, False, 'Stop: roadside sign not reacquired; reposition and restart course'


def partial_sign_at_edge(detections):
    return any(d.label == 'stop sign' and sign_area([d]) >= 0.005
               and (d.box[0] <= 0.02 or d.box[2] >= 0.98 or d.box[1] <= 0.02 or d.box[3] >= 0.98)
               for d in detections)
