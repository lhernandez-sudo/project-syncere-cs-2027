"""Automatic, no-prompt free-course trials. Separate from the boot listener.

Stop sparky.service first. Use --drive for physical motion on a supervised
flat course with right-side clearance. Ctrl+C stops; HAT switch is the backup.
No voice commands are processed by this separate diagnostic runner.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import queue
import signal
import threading
import time

from sparky import create_car, CameraWorker, FreeCourse, person_in_path
from traffic_driver import TrafficRules, Observation
from ultrasonic_reader import navigation_distance
from continuous_drive import ContinuousDrive


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--drive', action='store_true')
    parser.add_argument('--runs', type=int, default=3)
    parser.add_argument('--seconds', type=float, default=15)
    args = parser.parse_args()
    if not 1 <= args.runs <= 5 or not 1 <= args.seconds <= 30:
        parser.error('Use 1–5 runs of 1–30 seconds each.')
    from picarx import Picarx
    from camera_scanner import CameraScanner
    import torch
    car = create_car(Picarx)
    car.stop()
    shutdown, halted = threading.Event(), threading.Event()
    events = queue.Queue()
    scanner = worker = None
    motors = ContinuousDrive(car, halted, shutdown)
    report = {'physical_motion_enabled': args.drive, 'absolute_distance_calibrated': False,
              'stationary': [], 'runs': [], 'status': 'INCOMPLETE'}
    path = Path.home() / 'picarx-checks' / ('free-trials-' +
        datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    def stop(*_):
        halted.set()
        shutdown.set()
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    try:
        motors.start()
        print('Stationary check: 15 ultrasonic measurements. No prompts.', flush=True)
        for _ in range(15):
            if shutdown.is_set():
                return
            started = time.monotonic()
            value = car.ultrasonic.read(times=1)
            report['stationary'].append({'distance_cm': value, 'error': car.ultrasonic.last_error,
                                         'navigation_distance_cm': navigation_distance(
                                             value, car.ultrasonic.last_error, car.ultrasonic.last_pulse_us),
                                         'latency_ms': (time.monotonic() - started) * 1000})
            print('Stationary:', value, car.ultrasonic.last_error or 'OK', flush=True)
            shutdown.wait(0.1)
        if sum(s['navigation_distance_cm'] > 0 for s in report['stationary']) < 12:
            raise RuntimeError('Fewer than 12/15 usable echoes/no-return signals; driving trials aborted.')
        torch.set_num_threads(2)
        scanner = CameraScanner(str(Path(__file__).with_name('yolo11n.pt')), image_size=480)
        scanner.open_camera('picamera2')
        worker = CameraWorker(scanner, shutdown, halted, events)
        worker.start()
        for run in range(args.runs):
            if shutdown.is_set():
                break
            print(f'Trial {run + 1}/{args.runs}: {args.seconds}s; '
                  f'{"DRIVING" if args.drive else "PREVIEW"}. Ctrl+C stops.', flush=True)
            rules, detour = TrafficRules(speed=12, stop_cm=20), FreeCourse()
            records = []
            report['runs'].append(records)
            deadline = time.monotonic() + args.seconds
            while time.monotonic() < deadline and not shutdown.is_set():
                moved = motors.take_movement()
                rules.record_motion(moved)
                if not events.empty():
                    raise RuntimeError(str(events.get_nowait()))
                snapshot = worker.snapshot(time.monotonic())
                if snapshot is None:
                    motors.stop()
                    shutdown.wait(0.05)
                    continue
                captured, label, detections = snapshot
                measured = car.ultrasonic.read(times=1)
                distance = navigation_distance(measured, car.ultrasonic.last_error,
                                               car.ultrasonic.last_pulse_us)
                human = person_in_path(detections)
                sign = label == 'stop sign' or any(
                    d.label == 'stop sign' and max(0, d.box[2] - d.box[0])
                    * max(0, d.box[3] - d.box[1]) >= scanner.minimum_sign_area for d in detections)
                if human or (sign and not rules.sign_served):
                    motors.stop()
                decision = detour.decide(rules.decide(
                    Observation(human, sign, distance, None), time.monotonic()), distance)
                records.append({'distance_cm': measured, 'navigation_distance_cm': distance,
                                'echo_error': car.ultrasonic.last_error,
                                'pulse_us': car.ultrasonic.last_pulse_us,
                                'camera_age_ms': (time.monotonic() - captured) * 1000,
                                'reason': decision.reason, 'commanded_motion_seconds': moved})
                print(f'Trial {run + 1}: measured={measured}cm; '
                      f'sonar={"OPEN SPACE (no return)" if car.ultrasonic.last_error == "no_return" else distance}; '
                      f'echo={car.ultrasonic.last_error or "OK"}; '
                      f'pulse={car.ultrasonic.last_pulse_us}us; {decision.reason}', flush=True)
                if (args.drive and decision.speed and time.monotonic() - captured <= 0.75
                        and not halted.is_set() and not shutdown.is_set()
                        and time.monotonic() < deadline):
                    motors.update(decision, captured, deadline, enabled=True)
                else:
                    motors.stop()
                shutdown.wait(0.02)
            motors.stop()
            if records:
                records[-1]['commanded_motion_seconds'] += motors.take_movement()
            if args.drive and not any(r['commanded_motion_seconds'] > 0 for r in records):
                raise RuntimeError('No movement authorized in trial; remaining trials aborted.')
            shutdown.wait(3)
        report['status'] = 'INTERRUPTED' if shutdown.is_set() else 'COMPLETE'
    except Exception as error:
        report.update(status='FAILED', error=str(error))
        raise
    finally:
        shutdown.set()
        halted.set()
        motors.close()
        car.stop()
        if worker is not None:
            worker.join(timeout=4)
        if scanner is not None:
            scanner.close()
        car.ultrasonic.close()
        path.write_text(json.dumps(report, indent=2))
        print(f'Report saved: {path}', flush=True)


if __name__ == '__main__':
    main()
