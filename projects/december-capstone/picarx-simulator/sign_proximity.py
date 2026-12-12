"""Calibrate this particular sign's apparent size, not ultrasonic distance."""
import argparse
import json
import math
from pathlib import Path
import statistics
import time

DEFAULT_PATH = Path('/home/louie/picarx-sign-calibration.json')


def sign_area(detections):
    return max((max(0, d.box[2]-d.box[0]) * max(0, d.box[3]-d.box[1])
                for d in detections if d.label == 'stop sign'), default=0)


def validate(data):
    area = data['stop_area']
    if not isinstance(area, (int, float)) or not math.isfinite(area) or not 0.005 <= area <= 0.85:
        raise ValueError('Invalid stop-sign image-area calibration.')
    if 'side_stop_area' in data:
        value = data['side_stop_area']
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0.005 <= value <= 0.85:
            raise ValueError('Invalid side-view sign threshold.')
        if data.get('side_angle') not in (-20, 20):
            raise ValueError('Side calibration angle must be -20 or 20.')
    return data


class SignApproach:
    def __init__(self, stop_area=None):
        self.stop_area = stop_area
        self.approaching = False

    def observe(self, detections, label, served):
        """Return near-sign, slow-approach, lost-during-approach flags."""
        area = sign_area(detections)
        if self.stop_area is None:
            return label == 'stop sign' or area >= 0.005, False, False
        if served:
            self.approaching = False
            # Continue reporting visibility for the existing served-sign latch.
            return label == 'stop sign' or area >= 0.005, False, False
        near = area >= self.stop_area
        if area >= 0.005:
            self.approaching = True
        return near, self.approaching and not near, self.approaching and area < 0.005


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--side-angle', type=int, choices=(-20, 0, 20), default=0)
    parser.add_argument('--distance-cm', type=int, default=30)
    args = parser.parse_args()
    if not 20 <= args.distance_cm <= 100:
        parser.error('Use a measured reference of 20-100 cm.')
    from camera_scanner import CameraScanner
    import torch
    torch.set_num_threads(2)
    scanner = CameraScanner(str(Path(__file__).with_name('yolo11n.pt')), image_size=320)
    samples = []
    car = None
    print(f'Car stationary, Sparky stopped, camera at 25 degrees. Place sign face '
          f'{args.distance_cm} cm ahead of the front bumper, beside the road at its normal height. '
          'Partial detected signs are accepted for side calibration. Keep the car stationary on the floor; only the head will move.', flush=True)
    try:
        if args.side_angle:
            from picarx import Picarx
            from sparky import create_car
            car = create_car(Picarx)
            car.stop()
            car.set_cam_pan_angle(25)
            car.set_cam_tilt_angle(args.side_angle)
            print('Camera positioned for side calibration; motors stopped.', flush=True)
        scanner.open_camera('picamera2')
        torch.set_num_threads(2)
        print('Sampling starts in 5 seconds.', flush=True)
        time.sleep(5)
        until = time.monotonic() + 10
        while time.monotonic() < until:
            scanner.scan()
            signs = [d for d in scanner.last_detections if d.label == 'stop sign']
            if signs:
                sign = max(signs, key=lambda d: sign_area([d]))
                l, t, r, b = sign.box
                if args.side_angle or (l > 0.01 and t > 0.01 and r < 0.99 and b < 0.99):
                    samples.append(sign_area([sign]))
            print(f'Accepted sign samples: {len(samples)}', flush=True)
        if len(samples) < 8:
            raise ValueError('Need eight full-sign detections; move the reference farther away if clipped. No calibration saved.')
        data = validate(dict(stop_area=statistics.median(samples)*0.85,
                             reference_distance_cm=args.distance_cm, camera_elevation=25))
        if args.side_angle:
            previous = validate(json.loads(DEFAULT_PATH.read_text())) if DEFAULT_PATH.is_file() else data
            previous.update(side_stop_area=data['stop_area'], side_angle=args.side_angle,
                            side_reference_distance_cm=args.distance_cm, camera_elevation=25)
            data = validate(previous)
        pending = DEFAULT_PATH.with_suffix('.pending.json')
        pending.write_text(json.dumps(data, indent=2), encoding='utf-8')
        pending.replace(DEFAULT_PATH)
        print(f'Saved {DEFAULT_PATH}: {data}', flush=True)
        print('Validate on a supervised approach; this is image size, not measured live distance.')
    finally:
        scanner.close()
        if car is not None:
            car.stop()
            car.set_cam_tilt_angle(0)


if __name__ == '__main__':
    main()
