"""Supervised paper-road traffic demonstration for a physical PiCar-X.

Default: print decisions with motors stopped. --drive enables short, low-speed
pulses. This is a classroom controller, not a public-road autonomous system.
"""

import argparse
from dataclasses import dataclass
import json
import math
from pathlib import Path
import statistics
import time


@dataclass(frozen=True)
class Observation:
    human: bool
    stop_sign: bool
    distance_cm: float | None
    road: tuple[bool, bool, bool] | None  # None: explicit straight-only test.


@dataclass(frozen=True)
class Decision:
    speed: int
    angle: int
    reason: str


class TrafficRules:
    """Separate traffic decisions from cameras, electrical signals and motors."""

    def __init__(self, *, speed: int = 15, stop_cm: float = 30,
                 stop_seconds: float = 3, clear_seconds: float = 1, camera_only: bool = False):
        if not 1 <= speed <= 25 or not 20 <= stop_cm <= 100:
            raise ValueError('Use speed 1–25 and obstacle gap 20–100 cm.')
        if not math.isfinite(stop_seconds) or stop_seconds < 3:
            raise ValueError('The classroom stop interval must be at least 3 seconds.')
        if not math.isfinite(clear_seconds) or clear_seconds < 0.5:
            raise ValueError('Use at least half a second of clear camera observations.')
        self.speed, self.stop_cm = speed, stop_cm
        self.stop_seconds, self.clear_seconds = stop_seconds, clear_seconds
        self.camera_only = camera_only
        self.last_human = float('-inf')
        self.sign_started = None
        self.sign_served = False
        self.sign_absent_since = None
        self.motion_after_sign = 0.0

    def record_motion(self, seconds: float):
        if self.sign_served:
            self.motion_after_sign += seconds

    def decide(self, observation: Observation, now: float) -> Decision:
        if observation.human:
            self.last_human = now
        if self.sign_served:
            if observation.stop_sign:
                self.sign_absent_since = None
            elif self.sign_absent_since is None:
                self.sign_absent_since = now
            elif now - self.sign_absent_since >= 2 and self.motion_after_sign >= 1:
                self.sign_served = False
                self.sign_started = None
                self.motion_after_sign = 0
        if observation.stop_sign and not self.sign_served and self.sign_started is None:
            self.sign_started = now

        # Human protection always overrides proceeding after a completed stop.
        if now - self.last_human < self.clear_seconds:
            return Decision(0, 0, 'Yield: person visible or clear-view hold active')
        if not self.camera_only and (observation.distance_cm is None
                or not math.isfinite(observation.distance_cm) or observation.distance_cm <= 0):
            return Decision(0, 0, 'Stop: ultrasonic reading invalid')
        if not self.camera_only and observation.distance_cm < self.stop_cm:
            return Decision(0, 0, 'Stop: obstacle too close; do not steer around blindly')
        if self.sign_started is not None and not self.sign_served:
            if now - self.sign_started < self.stop_seconds:
                return Decision(0, 0, 'Stop sign: remain stopped for 3 seconds or longer')
            self.sign_served = True
            self.motion_after_sign = 0

        if observation.road is None:
            return Decision(self.speed, 0, 'Straight-only test: road guidance disabled')
        left, center, right = observation.road
        if not any(observation.road):
            return Decision(0, 0, 'Stop: printed road lost')
        if left and right and not center:
            return Decision(0, 0, 'Stop: ambiguous road pattern; reposition or check print')
        if left and center and right:
            return Decision(self.speed, 0, 'Follow road: all sensors on road')
        if center and not left and not right:
            return Decision(self.speed, 0, 'Follow road: centered')
        if left and not right:
            return Decision(min(self.speed, 12), -20, 'Correct left toward road')
        if right and not left:
            return Decision(min(self.speed, 12), 20, 'Correct right toward road')
        return Decision(0, 0, 'Stop: unrecognized road pattern')


def road_status(readings, calibration) -> tuple[bool, bool, bool]:
    """Compare each floor sensor with measured road and background references."""
    if len(readings) != 3 or any(not isinstance(x, (int, float)) or
                               not math.isfinite(x) or not 0 <= x <= 4095 for x in readings):
        raise ValueError('Invalid grayscale sensor readings.')
    road, background = calibration['road'], calibration['background']
    return tuple(abs(value - on_road) < abs(value - off_road)
                 for value, on_road, off_road in zip(readings, road, background))


def validate_calibration(data):
    for key in ('road', 'background'):
        values = data.get(key)
        if not isinstance(values, list) or len(values) != 3 or any(
            not isinstance(x, (int, float)) or not math.isfinite(x) or not 0 <= x <= 4095
            for x in values
        ):
            raise ValueError('Calibration needs three valid values for road and background.')
    if any(abs(a - b) < 150 for a, b in zip(data['road'], data['background'])):
        raise ValueError('Road/background contrast is too low. Use a stronger contrasting print.')
    return data


def read_distance(car) -> float:
    """Use the nearest of three valid echoes; an invalid echo blocks movement."""
    values = []
    for _ in range(3):
        value = car.ultrasonic.read()
        if not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
            return -1.0
        values.append(value)
        time.sleep(0.04)
    return min(values)


def execute(car, decision: Decision, *, drive: bool, pulse: float, invert: bool = False):
    """Always end a motor pulse stopped, including interrupts and exceptions."""
    car.stop()
    try:
        if drive and decision.speed > 0:
            car.set_dir_servo_angle(-decision.angle if invert else decision.angle)
            car.forward(decision.speed)
            time.sleep(pulse)
    finally:
        car.stop()


def calibrate(car, path: Path):
    measurements = {}
    for name in ('road', 'background'):
        input(f'Place ALL THREE sensors over a uniform {name} patch at normal driving height. Press Enter: ')
        samples = []
        for _ in range(12):
            samples.append(car.get_grayscale_data())
            time.sleep(0.05)
        measurements[name] = [statistics.median(sample[i] for sample in samples) for i in range(3)]
        print(name, measurements[name])
    validate_calibration(measurements)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(measurements, indent=2), encoding='utf-8')
    print(f'Saved floor calibration: {path}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--drive', action='store_true')
    parser.add_argument('--calibrate', action='store_true')
    parser.add_argument('--straight-only', action='store_true',
                        help='Skip floor calibration and steering; camera/ultrasonic stops remain active')
    parser.add_argument('--camera-only', action='store_true',
                        help='Explicit short straight-ahead test without ultrasonic or floor sensing')
    parser.add_argument('--calibration', type=Path, default=Path.home() / 'picarx-traffic-calibration.json')
    parser.add_argument('--seconds', type=float, default=30)
    parser.add_argument('--speed', type=int, default=15)
    parser.add_argument('--stop-cm', type=float, default=30)
    parser.add_argument('--stop-seconds', type=float, default=3)
    parser.add_argument('--pulse', type=float, default=0.08)
    parser.add_argument('--invert-steering', action='store_true')
    parser.add_argument('--model', default=str(Path(__file__).with_name('yolo11n.pt')))
    parser.add_argument('--image-size', type=int, default=480)
    args = parser.parse_args()
    if not math.isfinite(args.seconds) or not 0 < args.seconds <= 120:
        parser.error('Use a run duration greater than zero and at most 120 seconds.')
    if not math.isfinite(args.pulse) or not 0 < args.pulse <= 0.1:
        parser.error('Motor pulses must be greater than zero and at most 0.1 seconds.')
    if args.calibrate and args.drive:
        parser.error('Calibrate with the car stopped; omit --drive.')
    if args.calibrate and args.camera_only:
        parser.error('Camera-only mode does not calibrate floor sensors.')
    if args.camera_only:
        args.straight_only = True
        args.speed = min(args.speed, 10)
        args.seconds = min(args.seconds, 15)
        args.pulse = min(args.pulse, 0.05)
    rules = TrafficRules(speed=args.speed, stop_cm=args.stop_cm, stop_seconds=args.stop_seconds,
                         camera_only=args.camera_only)
    calibration = None
    if not args.calibrate and not args.straight_only:
        if not args.calibration.exists():
            parser.error('Calibrate this printed road first with --calibrate.')
        calibration = validate_calibration(json.loads(args.calibration.read_text(encoding='utf-8')))
    car = scanner = None
    try:
        # Import the installed SunFounder class, not the simulator's vendored class.
        from picarx import Picarx
        car = Picarx(ultrasonic_pins=['D2', 'D3'])
        car.stop()
        from ultrasonic_reader import UltrasonicReader
        car.ultrasonic = UltrasonicReader(car.ultrasonic)
        if args.calibrate:
            calibrate(car, args.calibration)
            return
        import torch
        from camera_scanner import CameraScanner
        torch.set_num_threads(2)
        scanner = CameraScanner(args.model, image_size=args.image_size)
        scanner.open_camera('picamera2')
        print('DRIVE: short supervised pulses' if args.drive else 'PREVIEW: motors stay stopped', flush=True)
        if args.straight_only:
            print('STRAIGHT ONLY: no road tracking or floor-edge detection.', flush=True)
        if args.camera_only:
            print('CAMERA ONLY: ultrasonic disabled; only people and stop signs are recognized. '
                  'Clear floor lane and direct supervision required. Maximum 15 seconds, speed 10.', flush=True)
        deadline = time.monotonic() + args.seconds
        while time.monotonic() < deadline:
            car.stop()  # No movement while capture or inference could block.
            label = scanner.scan()
            distance = None if args.camera_only else read_distance(car)
            road = (road_status(car.get_grayscale_data(), calibration)
                    if calibration is not None else None)
            # Preserve simultaneous sign detection even when a human has priority.
            sign_seen = label == 'stop sign' or any(
                d.label == 'stop sign' and (d.box[2] - d.box[0]) * (d.box[3] - d.box[1])
                >= scanner.minimum_sign_area for d in scanner.last_detections
            )
            human_seen = label == 'human' or any(d.label == 'human' for d in scanner.last_detections)
            observation = Observation(human_seen, sign_seen, distance, road)
            decision = rules.decide(observation, time.monotonic())
            print(f'camera={label!r} sign={sign_seen} distance={distance!r}cm '
                  f'road={road} -> speed={decision.speed}, steer={decision.angle}: {decision.reason}', flush=True)
            # Refresh non-camera inputs before every movement pulse.
            if decision.speed and args.drive:
                if (not args.camera_only and read_distance(car) < rules.stop_cm) or (calibration is not None
                        and road_status(car.get_grayscale_data(), calibration) != road):
                    car.stop()
                    continue
            if time.monotonic() + args.pulse >= deadline:
                break
            execute(car, decision, drive=args.drive, pulse=args.pulse, invert=args.invert_steering)
            if args.drive and decision.speed:
                rules.record_motion(args.pulse)
            time.sleep(0.02)
    except KeyboardInterrupt:
        print('Stopped by instructor.')
    finally:
        try:
            if car is not None:
                car.stop()
        finally:
            if scanner is not None:
                scanner.close()


if __name__ == '__main__':
    main()
