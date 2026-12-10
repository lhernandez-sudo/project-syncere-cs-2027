"""Isolate sonar failures under camera, steering and motor load; no prompts.

REQUIRES a stable support with all wheels raised and a fixed flat target
20–30 cm directly ahead throughout. This test does not drive across the floor.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import queue
import signal
import subprocess
import threading
import time

from sparky import create_car, CameraWorker


def classify(phases):
    if len(phases) != 5 or any(p['total'] != 15 for p in phases):
        return 'Isolation sequence incomplete; do not infer a cause from missing phases.'
    failed = [p['name'] for p in phases if p['valid'] < p['total'] * 0.8]
    if not failed:
        return 'Fixed-position tests passed. Investigate target geometry during floor movement next.'
    return 'Low-validity phases: ' + ', '.join(failed) + '. Correlation is not proof of cause.'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wheels-raised', action='store_true', required=True)
    parser.parse_args()
    from picarx import Picarx
    car = create_car(Picarx)
    car.stop()
    shutdown, halted, events = threading.Event(), threading.Event(), queue.Queue()
    scanner = worker = None
    report = {'phases': [], 'status': 'INCOMPLETE'}
    path = Path.home() / 'picarx-checks' / ('sensor-load-' +
        datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ') + '.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    def stop(*_):
        shutdown.set()
    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)

    def sample_phase(name, *, motors=False):
        records = []
        report['phases'].append({'name': name, 'samples': records, 'valid': 0, 'total': 0})
        phase = report['phases'][-1]
        print(f'PHASE: {name}', flush=True)
        for _ in range(15):
            if shutdown.is_set():
                raise InterruptedError('Test stopped')
            if not events.empty():
                raise RuntimeError(str(events.get_nowait()))
            if motors:
                try:
                    car.forward(10)
                    shutdown.wait(0.1)
                finally:
                    car.stop()
            started = time.monotonic()
            distance = car.ultrasonic.read(times=1)
            records.append({'distance_cm': distance, 'echo_error': car.ultrasonic.last_error,
                            'pulse_us': car.ultrasonic.last_pulse_us,
                            'latency_ms': (time.monotonic() - started) * 1000})
            phase['total'] += 1
            phase['valid'] += int(distance > 0)
            print(f'{name}: {distance}cm; pulse={car.ultrasonic.last_pulse_us}us; '
                  f'{car.ultrasonic.last_error or "OK"}', flush=True)
            shutdown.wait(0.1)
        try:
            phase['power_flags'] = subprocess.check_output(
                ['vcgencmd', 'get_throttled'], text=True, timeout=3).strip()
        except (OSError, subprocess.SubprocessError) as error:
            phase['power_flags'] = str(error)

    try:
        print('Keep the car supported and target FIXED; camera position is preserved.', flush=True)
        sample_phase('sonar_only')
        import torch
        from camera_scanner import CameraScanner
        torch.set_num_threads(2)
        scanner = CameraScanner(str(Path(__file__).with_name('yolo11n.pt')), image_size=480)
        scanner.open_camera('picamera2')
        worker = CameraWorker(scanner, shutdown, halted, events)
        worker.start()
        shutdown.wait(1)
        sample_phase('camera_running_no_motion')
        car.set_dir_servo_angle(30)
        sample_phase('steering_right_no_wheel_motion')
        car.set_dir_servo_angle(0)
        sample_phase('wheel_pulses_with_camera', motors=True)
        sample_phase('stopped_after_motor_test')
        report['status'] = 'COMPLETE'
    except InterruptedError:
        report['status'] = 'INTERRUPTED'
    except Exception as error:
        report.update(status='FAILED', error=str(error))
        raise
    finally:
        shutdown.set()
        car.stop()
        car.set_dir_servo_angle(0)
        if worker is not None:
            worker.join(timeout=4)
        if scanner is not None:
            scanner.close()
        car.ultrasonic.close()
        report['summary'] = classify(report['phases'])
        path.write_text(json.dumps(report, indent=2))
        for phase in report['phases']:
            print(f'{phase["name"]}: {phase["valid"]}/{phase["total"]} valid; '
                  f'power={phase.get("power_flags", "not collected")}', flush=True)
        print(report['summary'], flush=True)
        print(f'Report saved: {path}', flush=True)


if __name__ == '__main__':
    main()
