"""Local image-size calibration; not a depth sensor or metric distance estimator."""
import argparse
import json
import math
from pathlib import Path
import statistics
import time

DEFAULT_PATH = Path('/home/louie/picarx-person-calibration.json')


def validate(data):
    for key in ('minimum_height', 'minimum_width'):
        value = data[key]
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0.2 <= value <= 0.95:
            raise ValueError(f'Invalid person calibration: {key}')
    return data


def build(samples, distance_cm):
    if len(samples) < 8:
        raise ValueError('Need at least eight fresh person detections. No calibration saved.')
    # Trigger slightly before reaching the reference apparent size.
    return validate(dict(minimum_height=max(0.2, min(0.95, statistics.median(h for h, w in samples)*0.85)),
                         minimum_width=max(0.2, min(0.95, statistics.median(w for h, w in samples)*0.85)),
                         reference_distance_cm=distance_cm, camera_elevation=25,
                         note='Image-size heuristic; distance was manually placed, not measured by camera.'))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=DEFAULT_PATH)
    parser.add_argument('--distance-cm', type=int, default=25)
    args = parser.parse_args()
    if not 20 <= args.distance_cm <= 50:
        parser.error('Place the person at a reference distance of 20-50 cm.')
    from camera_scanner import CameraScanner
    import torch
    torch.set_num_threads(2)
    scanner = CameraScanner(str(Path(__file__).with_name('yolo11n.pt')), image_size=320)
    print(f'Stop Sparky first. Keep car stationary at 25-degree camera tilt. '
          f'Place ONE person {args.distance_cm} cm ahead, centered; clear other people from view.', flush=True)
    samples = []
    try:
        scanner.open_camera('picamera2')
        torch.set_num_threads(2)
        print('Sampling starts in 5 seconds. No motors are initialized or commanded.', flush=True)
        time.sleep(5)
        until = time.monotonic() + 10
        while time.monotonic() < until:
            scanner.scan()
            boxes = [d.box for d in scanner.last_detections if d.label == 'human'
                     and d.box[2] >= 0.3 and d.box[0] <= 0.7 and d.box[3] >= 0.65]
            if len(boxes) == 1:
                l, t, r, b = boxes[0]
                samples.append((b-t, r-l))
            print(f'Accepted person samples: {len(samples)}', flush=True)
        data = build(samples, args.distance_cm)
        temporary = args.output.with_suffix('.pending.json')
        temporary.write_text(json.dumps(data, indent=2), encoding='utf-8')
        temporary.replace(args.output)
        print(f'Saved {args.output}: {data}', flush=True)
        print('Validate stationary near/far/side positions before any driving.')
    finally:
        scanner.close()


if __name__ == '__main__':
    main()
