"""Repeatable PiCar-X bench checks. Motion requires --wheels-raised.

Command completion is not proof of physical motion. Observe each device and
record its result separately. Reports stay in ~/picarx-checks, outside Git.
"""

import argparse
from datetime import datetime, timezone
import importlib.metadata
import json
import math
from pathlib import Path
import subprocess
import time


def motor_check(car):
    """Pulse each rear motor independently, then check paired directions."""
    try:
        car.stop()
        car.set_dir_servo_angle(0)
        for motor, name in ((1, 'LEFT rear'), (2, 'RIGHT rear')):
            for speed in (25, -25):
                print(f'WATCH: {name} motor, direction {speed:+}, 0.5 seconds', flush=True)
                try:
                    car.set_motor_speed(motor, speed)
                    time.sleep(0.5)
                finally:
                    car.stop()
                time.sleep(1)
        for name in ('forward', 'backward'):
            print(f'WATCH: both wheels {name}, 0.5 seconds', flush=True)
            try:
                getattr(car, name)(20)
                time.sleep(0.5)
            finally:
                car.stop()
            time.sleep(1)
        return {'status': 'OBSERVATION_REQUIRED',
                'check': 'Both rear motors rotated both ways, paired directions correct, both stop.'}
    finally:
        car.stop()


def servo_check(car):
    car.stop()
    for method, title, angles in (
        ('set_dir_servo_angle', 'STEERING', (-15, 15, 0)),
        ('set_cam_pan_angle', 'CAMERA PAN', (-15, 15, 0)),
        ('set_cam_tilt_angle', 'CAMERA TILT', (-10, 10, 0)),
    ):
        try:
            for angle in angles:
                print(f'WATCH: {title} -> {angle} degrees', flush=True)
                getattr(car, method)(angle)
                time.sleep(0.8)
        finally:
            getattr(car, method)(0)
            car.stop()
    return {'status': 'OBSERVATION_REQUIRED',
            'check': 'Steering, pan and tilt each move both ways and center without binding.'}


def sensor_check(car, seconds):
    car.stop()
    readings = []
    print('Place a flat target in front of the ultrasonic eyes; move it nearer/farther.', flush=True)
    print('Move dark/light paper beneath the three floor sensors without touching wheels.', flush=True)
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        distance = car.ultrasonic.read()
        gray = list(car.get_grayscale_data())
        error = getattr(car.ultrasonic, 'last_error', None)
        readings.append({'distance_cm': distance, 'grayscale': gray, 'ultrasonic_error': error})
        print(f'Distance: {distance!r} cm | grayscale L/C/R: {gray} | echo: {error or "OK"}', flush=True)
        time.sleep(0.3)
    valid = [r['distance_cm'] for r in readings if isinstance(r['distance_cm'], (int, float))
             and math.isfinite(r['distance_cm']) and r['distance_cm'] > 0]
    gray_valid = all(len(r['grayscale']) == 3 and all(
        isinstance(x, (int, float)) and math.isfinite(x) and 0 <= x <= 4095
        for x in r['grayscale']) for r in readings)
    return {'status': 'READINGS_VALID' if len(valid) == len(readings) and gray_valid else 'FAIL',
            'valid_distance_samples': len(valid), 'samples': len(readings),
            'grayscale_values_valid': gray_valid, 'readings': readings,
            'check': 'Compare distances with a ruler and verify EACH grayscale channel responds to dark/light.'}


def power_check():
    result = {}
    for command in ('get_throttled', 'measure_temp'):
        run = subprocess.run(['vcgencmd', command], capture_output=True, text=True, timeout=5, check=True)
        result[command] = run.stdout.strip()
        print(run.stdout.strip(), flush=True)
    flags = int(result['get_throttled'].split('=')[1], 16)
    result['status'] = 'FAIL' if flags & 0xF else ('HISTORY_WARNING' if flags else 'PI_FLAGS_CLEAR')
    result['check'] = 'Pi flags do not measure HAT battery charge. Check HAT battery LEDs and repeat under motor load.'
    for package in ('picar-x', 'robot-hat', 'picamera2', 'opencv-python', 'torch', 'ultralytics'):
        try:
            result[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            result[package] = 'not registered in this interpreter'
    return result


def camera_check(folder):
    from picamera2 import Picamera2
    import cv2
    camera = Picamera2()
    try:
        camera.configure(camera.create_video_configuration(main={'size': (640, 480), 'format': 'RGB888'}))
        camera.start()
        time.sleep(1)
        frame = camera.capture_array('main')
        if frame is None or frame.shape != (480, 640, 3):
            raise RuntimeError('Invalid camera frame.')
        photo = folder / 'camera.jpg'
        if not cv2.imwrite(str(photo), frame):
            raise RuntimeError('Could not save camera test image.')
        return {'status': 'CAPTURE_OK', 'photo': str(photo),
                'check': 'Inspect the image for orientation, focus and obstruction; recognition is a separate test.'}
    finally:
        try:
            camera.stop()
        finally:
            camera.close()


def speaker_check():
    from robot_hat import Music
    music = Music()
    music.play_tone_for(440, 0.25)
    music.play_tone_for(660, 0.25)
    return {'status': 'OBSERVATION_REQUIRED', 'check': 'Two distinct tones audible from the car speaker.'}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('section', choices=['power', 'sensors', 'motors', 'servos', 'camera', 'speaker'])
    parser.add_argument('--wheels-raised', action='store_true')
    parser.add_argument('--seconds', type=float, default=12)
    parser.add_argument('--output', type=Path, default=Path.home() / 'picarx-checks')
    args = parser.parse_args()
    if not math.isfinite(args.seconds) or not 1 <= args.seconds <= 30:
        parser.error('--seconds must be between 1 and 30')
    if args.section in ('motors', 'servos') and not args.wheels_raised:
        parser.error('Support the car with wheels clear, then pass --wheels-raised.')
    folder = args.output / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    folder.mkdir(parents=True)
    car = None
    report = {'section': args.section, 'status': 'NOT_COMPLETED'}
    try:
        if args.section in ('sensors', 'motors', 'servos'):
            from picarx import Picarx
            print('Ultrasonic mapping: trigger=D2, echo=D3', flush=True)
            if args.section == 'sensors':
                from sparky import create_car
                car = create_car(Picarx)
            else:
                car = Picarx(ultrasonic_pins=['D2', 'D3'])
            car.stop()
        if args.section == 'power':
            report.update(power_check())
        elif args.section == 'sensors':
            report.update(sensor_check(car, args.seconds))
        elif args.section == 'motors':
            report.update(motor_check(car))
        elif args.section == 'servos':
            report.update(servo_check(car))
        elif args.section == 'camera':
            report.update(camera_check(folder))
        else:
            report.update(speaker_check())
    except KeyboardInterrupt:
        report.update(status='INTERRUPTED')
    except Exception as error:
        report.update(status='FAIL', error=f'{type(error).__name__}: {error}')
    finally:
        try:
            if car is not None:
                car.stop()
        finally:
            path = folder / 'report.json'
            path.write_text(json.dumps(report, indent=2), encoding='utf-8')
            print(json.dumps(report, indent=2), flush=True)
            print(f'Report saved: {path}', flush=True)
    if report['status'] in ('FAIL', 'INTERRUPTED', 'NOT_COMPLETED'):
        raise SystemExit(1)


if __name__ == '__main__':
    main()
