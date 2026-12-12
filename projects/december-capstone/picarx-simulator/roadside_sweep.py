"""Stopped camera search; partial detected signs count, unseen signs do not."""
from sign_proximity import sign_area


class RoadsideSweep:
    def __init__(self, car):
        self.car = car
        self.phase = 'idle'
        self.moved = 0.0
        self.index = 0
        self.last_capture = None
        self.samples = 0

    def move(self, angle, now):
        self.car.stop()
        # Physical left/right uses tilt on this swapped-servo assembly.
        self.car.set_cam_tilt_angle(angle)
        self.moved = now
        self.last_capture = None
        self.samples = 0

    def update(self, *, now, captured, detections, trigger, served):
        """Return (block_motion, force_sign_stop, reason). Never drives motors."""
        if self.phase == 'idle':
            if not trigger or served:
                return False, False, ''
            self.phase, self.index = 'search', 0
            self.move(-20, now)
        if self.phase in ('search', 'hold', 'failed') and served:
            self.phase = 'return'
            self.move(0, now)
        # Ignore inference begun before the servo settled; never reuse side
        # detections as permission to move forward.
        if captured < self.moved + 0.3:
            return True, self.phase == 'hold', 'Camera sweep: stopped; waiting for settled view'
        if self.phase == 'hold':
            return True, True, 'Roadside sign reacquired (partial allowed): completing 3-second stop'
        if self.phase == 'return':
            self.phase = 'idle'
            return False, False, 'Camera forward; fresh forward view acquired'
        if self.phase == 'search':
            if sign_area(detections) >= 0.005:
                self.phase = 'hold'
                return True, True, 'Roadside sign reacquired (partial allowed): stop for 3 seconds'
            if captured != self.last_capture:
                self.samples += 1
                self.last_capture = captured
            if self.samples >= 2:
                self.index += 1
                if self.index < 3:
                    self.move(( -20, 20, 0)[self.index], now)
                else:
                    self.phase = 'failed'
            return True, False, 'Camera sweep: stopped; searching left/right for roadside sign'
        return True, False, 'Stop: roadside sign not reacquired; reposition and restart course'


def partial_sign_at_edge(detections):
    return any(d.label == 'stop sign' and sign_area([d]) >= 0.005
               and (d.box[0] <= 0.02 or d.box[2] >= 0.98 or d.box[1] <= 0.02 or d.box[3] >= 0.98)
               for d in detections)
