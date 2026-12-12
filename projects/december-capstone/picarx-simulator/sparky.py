"""Project SYNCERE: offline voice control. Boots stopped; --drive enables motion."""
import argparse
import json
import math
import os
from pathlib import Path
import queue
import re
import select
import signal
import subprocess
import sys
import threading
import time

from traffic_driver import (TrafficRules, Observation, Decision, read_distance,
                            road_status, validate_calibration)
from ultrasonic_reader import navigation_distance
from continuous_drive import ContinuousDrive
from voice_audio import amplify_pcm16
from voice_commands import match_command, VoiceSession, COMMANDS
from roadside_sweep import RoadsideSweep, partial_sign_at_edge
from sign_proximity import sign_area


VOICE_PHRASES = (
    'sparky', 'hey sparky',
    *(f'sparky {phrase}' for phrase in COMMANDS),
    *COMMANDS,
    '[unk]',
)


def make_voice_recognizer(model, factory):
    """Bias decoding toward the actual commands; retain unknown-speech output."""
    return factory(model, 16000, json.dumps(VOICE_PHRASES))


def command_from_text(text: str) -> str | None:
    return match_command(text)


def create_car(factory):
    """Support SunFounder's os.getlogin() call in a terminal-less systemd service.

    Fall back to the effective OS account, not an untrusted environment value.
    Restore the standard function immediately after construction.
    """
    original = os.getlogin
    module = sys.modules[factory.__module__]
    original_servo = getattr(module, 'Servo', None)
    initializing = True

    class CameraServo:
        """Ignore constructor centering; forward later explicit camera commands."""
        def __init__(self, servo):
            self.servo = servo

        def angle(self, *args, **kwargs):
            if not initializing:
                return self.servo.angle(*args, **kwargs)

        def __getattr__(self, name):
            return getattr(self.servo, name)

    def servo_factory(pin, *args, **kwargs):
        servo = original_servo(pin, *args, **kwargs)
        return CameraServo(servo) if pin in ('P0', 'P1') else servo
    try:
        original()
    except OSError:
        import pwd
        account = pwd.getpwuid(os.geteuid()).pw_name
        os.getlogin = lambda: account
    try:
        if original_servo is not None:
            module.Servo = servo_factory
        car = factory(ultrasonic_pins=['D2', 'D3'])
        if hasattr(car, 'ultrasonic'):
            from ultrasonic_reader import UltrasonicReader
            car.ultrasonic = UltrasonicReader(car.ultrasonic)
        return car
    finally:
        initializing = False
        if original_servo is not None:
            module.Servo = original_servo
        os.getlogin = original


def prepare_startup_camera(car, elevation: int = 25):
    """Stop first, then aim upward using this car's swapped pan/tilt wiring."""
    car.stop()
    car.set_cam_pan_angle(elevation)
    car.set_cam_tilt_angle(0)


def person_in_path(detections, minimum_height: float = 0.55, minimum_width: float = 0.35) -> bool:
    """Image-space proximity heuristic, not a measured distance to a person.

    Use fresh boxes, not the scanner's broad person label/hold. A nearby cropped
    person may be wide rather than tall. Ultrasonic protection remains separate.
    Thresholds must be checked at the actual 25-degree startup camera pose.
    """
    for detection in detections:
        left, top, right, bottom = detection.box
        if (detection.label == 'human' and right >= 0.30 and left <= 0.70
                and bottom >= 0.65
                and (bottom - top >= minimum_height or right - left >= minimum_width)):
            return True
    return False


def load_course_calibration(path: Path, mode: str):
    """Free course requires no printed road; guided course must have calibration."""
    if mode == 'free':
        return None
    return validate_calibration(json.loads(path.read_text()))


class FreeCourse:
    """Reactive distance bands inspired by SunFounder's official example.

    Reference: https://github.com/sunfounder/picar-x/blob/2.1.x/example/4.avoiding_obstacles.py
    Original algorithm: straight >=40 cm, turn 20-40 cm, reverse below 20 cm.
    Adaptation: stop below 20 cm (no rear sensor), keep traffic/voice protections,
    and require three clear readings to straighten after a turn. Never assume
    invalid sonar means clear. Existing hardware pin configuration is unchanged.
    """
    def __init__(self):
        self.phase = 'cruise'
        self.clear_samples = 0

    def record_motion(self, seconds: float):
        # Retain the shared controller interface; no timed detour assumptions.
        pass

    def decide(self, base: Decision, distance: float) -> Decision:
        if not math.isfinite(distance) or distance <= 0:
            self.clear_samples = 0
            return Decision(0, 0, 'Free course: ultrasonic reading invalid')
        if base.speed == 0:
            self.clear_samples = 0
            return base  # Person, stop sign and near-obstacle stops take priority.
        if distance < 20:
            self.clear_samples = 0
            return Decision(0, 0, 'Free course: obstacle inside 20 cm; stopped')
        if distance < 40:
            self.phase = 'turn'
            self.clear_samples = 0
        elif self.phase == 'turn':
            self.clear_samples = self.clear_samples + 1 if distance >= 45 else 0
            if self.clear_samples >= 3:
                self.phase = 'cruise'
                self.clear_samples = 0
        if self.phase == 'turn':
            return Decision(min(base.speed, 14), 30,
                            'Free course: steer right around obstacle; wait for 3 clear readings')
        return Decision(base.speed, 0, 'Free course: clear ahead; drive straight')


class VoiceInput(threading.Thread):
    """No audio files are retained. A stalled/disconnected microphone stops driving."""
    def __init__(self, model, device, events, halted, shutdown, *, gain=3.0, debug=False):
        super().__init__(daemon=True)
        self.model, self.device, self.events = model, device, events
        self.halted, self.shutdown = halted, shutdown
        self.process = None
        self.gain = gain
        self.debug = debug

    def run(self):
        try:
            from vosk import Model, KaldiRecognizer
            recognizer = make_voice_recognizer(Model(str(self.model)), KaldiRecognizer)
            self.process = subprocess.Popen(
                ['arecord', '-q', '-D', self.device, '-t', 'raw', '-f',
                 'S16_LE', '-r', '16000', '-c', '1'], stdout=subprocess.PIPE)
            self.events.put('ready')
            last_audio = time.monotonic()
            next_meter = last_audio + 5
            pending = b''
            loudest_dbfs, max_clipped = -90.0, 0.0
            last_partial = ''
            session = VoiceSession()
            print(f'Microphone gain: {self.gain}x; wake word is Sparky.', flush=True)
            print('Voice recognition: focused Sparky command vocabulary with unknown-speech option.', flush=True)
            while not self.shutdown.is_set():
                if not select.select([self.process.stdout], [], [], 0.2)[0]:
                    if time.monotonic() - last_audio > 3:
                        raise RuntimeError('Microphone stalled')
                    continue
                data = os.read(self.process.stdout.fileno(), 4000)
                if not data:
                    raise RuntimeError('Microphone disconnected or capture failed')
                last_audio = time.monotonic()
                pending += data
                complete = len(pending) - len(pending) % 2
                if not complete:
                    continue
                data, levels = amplify_pcm16(pending[:complete], self.gain)
                pending = pending[complete:]
                loudest_dbfs = max(loudest_dbfs, levels['raw_rms_dbfs'])
                max_clipped = max(max_clipped, levels['clipped_percent'])
                if last_audio >= next_meter:
                    print(f'MIC LEVEL: strongest raw RMS={loudest_dbfs:.1f} dBFS; '
                          f'gain={self.gain}x; max clipping={max_clipped:.1f}% '
                          '(last 5 seconds)', flush=True)
                    next_meter = last_audio + 5
                    loudest_dbfs, max_clipped = -90.0, 0.0
                final = recognizer.AcceptWaveform(data)
                result = json.loads(recognizer.Result() if final else recognizer.PartialResult())
                text = result.get('text' if final else 'partial', '')
                command = session.final(text, last_audio) if final else command_from_text(text)
                if final and session.woke:
                    print('SPARKY READY: say a command within four seconds.', flush=True)
                if self.debug and text and (final or text != last_partial):
                    print(f'VOICE {"FINAL" if final else "PARTIAL"}: {text!r}; '
                          f'match={command or "none"}', flush=True)
                last_partial = '' if final else text
                if command == 'stop':
                    self.halted.set()  # Partial recognition can stop immediately.
                if final and command:
                    print(f'VOICE COMMAND: {command}', flush=True)
                    self.events.put(command)
                elif final and text and not session.woke:
                    print('Speech heard, but wake phrase/command did not match. '
                          'Use speech_diagnostic.py to inspect recognition.', flush=True)
        except Exception as error:
            self.halted.set()
            self.events.put(('error', str(error)))
        finally:
            if self.process is not None:
                self.process.terminate()
                self.process.wait(timeout=3)


class CameraWorker(threading.Thread):
    """Single camera owner; publish completed detections with their capture age."""
    def __init__(self, scanner, shutdown, halted, events, stream=None):
        super().__init__(daemon=True)
        self.scanner, self.shutdown = scanner, shutdown
        self.halted, self.events = halted, events
        self.lock = threading.Lock()
        self.latest = None
        self.stream = stream

    def run(self):
        try:
            while not self.shutdown.is_set():
                captured = time.monotonic()
                label = self.scanner.scan()
                result = (captured, label, tuple(self.scanner.last_detections))
                with self.lock:
                    self.latest = result
                if self.stream is not None:
                    self.stream.submit(self.scanner.last_frame, result[2], label,
                                       self.scanner.last_seconds)
                self.shutdown.wait(0.01)
        except Exception as error:
            self.halted.set()
            self.events.put(('error', f'Camera: {error}'))
            if self.stream is not None:
                self.stream.state.fail(f'Camera: {error}')

    def snapshot(self, now, max_age=0.75):
        with self.lock:
            result = self.latest
        return result if result is not None and 0 <= now - result[0] <= max_age else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image-size', type=int, default=320,
                        help='General detector resolution (multiple of 32, at least 160)')
    parser.add_argument('--inference-threads', type=int, default=2)
    parser.add_argument('--stream-host', default='0.0.0.0')
    parser.add_argument('--stream-port', type=int, default=9001)
    parser.add_argument('--drive', action='store_true', help='Enable supervised continuous driving')
    parser.add_argument('--device', default='plughw:CARD=Device,DEV=0')
    parser.add_argument('--mic-gain', type=float, default=float(os.environ.get('SPARKY_MIC_GAIN', '3')),
                        help='Digital microphone gain 1–8 (default 3; SPARKY_MIC_GAIN overrides default)')
    parser.add_argument('--voice-model', type=Path, required=True)
    parser.add_argument('--calibration', type=Path, default=Path.home() / 'picarx-traffic-calibration.json')
    parser.add_argument('--camera-elevation', type=int, default=25)
    parser.add_argument('--speed', type=int, default=18, help='Cruise motor command, 8-25; not cm/sec')
    from sign_proximity import DEFAULT_PATH as SIGN_PATH, SignApproach, validate as validate_sign
    parser.add_argument('--sign-calibration', type=Path, default=SIGN_PATH)
    from person_proximity import DEFAULT_PATH, validate as validate_person
    parser.add_argument('--person-calibration', type=Path, default=DEFAULT_PATH)
    parser.add_argument('--person-min-height', type=float, default=0.55,
                        help='Minimum normalized person height for camera yielding')
    args = parser.parse_args()
    if not 0 <= args.camera_elevation <= 45:
        parser.error('Use an elevation between 0 and 45 degrees on this assembly.')
    if not 0.2 <= args.person_min_height <= 0.9:
        parser.error('Use a person height fraction between 0.2 and 0.9.')
    if not math.isfinite(args.mic_gain) or not 1 <= args.mic_gain <= 8:
        parser.error('Use --mic-gain between 1 and 8.')
    if args.image_size < 160 or args.image_size % 32 or not 1 <= args.inference_threads <= 4:
        parser.error('Use image size >=160 in multiples of 32, and 1-4 inference threads.')
    if not 8 <= args.speed <= 25:
        parser.error('Use --speed between 8 and 25.')
    person_height, person_width = args.person_min_height, 0.35
    if args.person_calibration.is_file():
        proximity = validate_person(json.loads(args.person_calibration.read_text()))
        if proximity.get('camera_elevation') != args.camera_elevation:
            parser.error('Person calibration camera angle differs; recalibrate at this angle.')
        person_height, person_width = proximity['minimum_height'], proximity['minimum_width']
        print(f'Person proximity calibration: height={person_height:.3f}, width={person_width:.3f}', flush=True)
    stop_area = side_stop_area = None
    sign_side_angle = 20
    if args.sign_calibration.is_file():
        sign_config = validate_sign(json.loads(args.sign_calibration.read_text()))
        if sign_config.get('camera_elevation') != args.camera_elevation:
            parser.error('Stop-sign calibration camera angle differs; recalibrate.')
        stop_area = sign_config['stop_area']
        side_stop_area = sign_config.get('side_stop_area')
        sign_side_angle = sign_config.get('side_angle', 20)
        print(f'Stop-sign approach calibrated: stop_area={stop_area:.4f}', flush=True)
    from picarx import Picarx
    car = create_car(Picarx)
    car.stop()
    shutdown, halted = threading.Event(), threading.Event()
    halted.set()
    events = queue.Queue()
    scanner = voice = camera_worker = stream = None
    motors = ContinuousDrive(car, halted, shutdown)
    def stop_service(*_):
        halted.set()
        shutdown.set()
    signal.signal(signal.SIGTERM, stop_service)
    signal.signal(signal.SIGINT, stop_service)
    try:
        motors.start()
        prepare_startup_camera(car, args.camera_elevation)
        print(f'Startup camera elevation: {args.camera_elevation} degrees (physical tilt via pan API)', flush=True)
        calibration = None  # Guided calibration is loaded only when requested.
        if not args.voice_model.is_dir():
            raise ValueError('Install the Vosk voice model first.')
        import torch
        from camera_scanner import CameraScanner
        torch.set_num_threads(args.inference_threads)
        scanner = CameraScanner(str(Path(__file__).with_name('yolo11n.pt')), image_size=args.image_size)
        scanner.open_camera('picamera2')
        # YOLO initializes both predictors during warm-up and can reset CPU
        # thread counts. Apply our Pi budget AFTER that initialization.
        torch.set_num_threads(args.inference_threads)
        print(f'Camera inference: general={args.image_size}px; CPU threads={torch.get_num_threads()}; '
              'freshness limit remains 0.75s', flush=True)
        from sparky_stream import SparkyStream
        stream = SparkyStream(args.stream_host, args.stream_port)
        stream.start()
        print(f'Live camera viewer: http://PI-IP:{args.stream_port}/', flush=True)
        camera_worker = CameraWorker(scanner, shutdown, halted, events, stream)
        camera_worker.start()
        voice = VoiceInput(args.voice_model, args.device, events, halted, shutdown, gain=args.mic_gain)
        voice.start()
        ready, deadline = False, 0.0
        mode = 'guided'
        camera_forward_after = 0.0
        run_was_active = False
        rules = TrafficRules(speed=args.speed)
        free_course = FreeCourse()
        sign_approach = SignApproach(stop_area)
        roadside_sweep = RoadsideSweep(car, side_stop_area, sign_side_angle)
        last_logged_reason = None
        status_reason = 'Preparing microphone; motors stopped'
        print('Project SYNCERE / Sparky: STOPPED. Preparing microphone.', flush=True)
        while not shutdown.is_set():
            if status_reason != last_logged_reason:
                stream.state.log(status_reason)
                last_logged_reason = status_reason
            stream.state.set_context(
                mode=mode if not halted.is_set() and time.monotonic() < deadline else 'Idle',
                run_seconds_left=max(0, math.ceil(deadline-time.monotonic())) if not halted.is_set() else 0,
                motor_command_active=motors.active,
                motor_command=motors.speed if motors.active else 0,
                reason=status_reason, voice_ready=ready, camera_elevation=args.camera_elevation)
            motion = motors.take_movement()
            rules.record_motion(motion)
            roadside_sweep.record_motion(motion)
            while not events.empty():
                command = events.get_nowait()
                if isinstance(command, str):
                    stream.state.log(f'VOICE: {command}')
                motors.stop()
                if isinstance(command, tuple):
                    raise RuntimeError(command[1])
                if command == 'ready':
                    ready = True
                    status_reason = 'Ready: say Sparky, free or Sparky, guided'
                    print('LISTENING: Sparky, guided course / free course / stop', flush=True)
                elif command == 'stop':
                    halted.set()
                    status_reason = 'Voice STOP received'
                    print('STOPPED', flush=True)
                elif command in ('guided', 'free') and ready:
                    halted.set()
                    try:
                        calibration = load_course_calibration(args.calibration, command)
                    except (OSError, ValueError, TypeError) as error:
                        print(f'Cannot start guided course: {error}. Calibrate the printed road first.', flush=True)
                        continue
                    mode = command
                    halted.clear()
                    deadline = time.monotonic() + 30
                    run_was_active = True
                    status_reason = 'Starting course; waiting for fresh forward view'
                    rules = TrafficRules(speed=args.speed, stop_cm=20 if mode == 'free' else 30)
                    free_course = FreeCourse()
                    sign_approach = SignApproach(stop_area)
                    roadside_sweep = RoadsideSweep(car, side_stop_area, sign_side_angle)
                    car.set_cam_tilt_angle(0)
                    # Require a new forward frame after centering the head.
                    camera_forward_after = time.monotonic() + 0.3
                    print(f'RUN {mode}: maximum 30 seconds; say STOP to cancel.', flush=True)
                elif command in ('up', 'ahead'):
                    halted.set()
                    car.set_cam_pan_angle(args.camera_elevation if command == 'up' else 0)
                elif command == 'scan':
                    halted.set()
                    snapshot = camera_worker.snapshot(time.monotonic())
                    print('I see:', snapshot[1] if snapshot else 'camera data unavailable/stale', flush=True)
            if halted.is_set() or time.monotonic() >= deadline:
                if run_was_active and time.monotonic() >= deadline:
                    print('RUN ENDED: 30-second session limit reached; issue a new course command.', flush=True)
                    run_was_active = False
                    status_reason = 'Run complete: 30-second limit; say a course command to run again'
                motors.stop()
                halted.set()
                shutdown.wait(0.05)
                continue
            snapshot = camera_worker.snapshot(time.monotonic())
            if snapshot is None:
                motors.stop()
                status_reason = 'Waiting for fresh camera data; motors stopped'
                print('Stop: waiting for fresh camera data', flush=True)
                shutdown.wait(0.05)
                continue
            captured, label, detections = snapshot
            if captured < camera_forward_after:
                motors.stop()
                shutdown.wait(0.02)
                continue
            human = person_in_path(detections, person_height, person_width)
            sign, approaching_sign, lost_sign = sign_approach.observe(detections, label, rules.sign_served)
            if (roadside_sweep.phase not in ('idle', 'creep')
                    or (roadside_sweep.phase == 'idle' and not rules.sign_served
                        and (lost_sign or partial_sign_at_edge(detections)))):
                motors.stop()
            sweep_block, sweep_sign, sweep_reason = roadside_sweep.update(
                now=time.monotonic(), captured=captured, detections=detections,
                trigger=lost_sign or partial_sign_at_edge(detections), served=rules.sign_served)
            if roadside_sweep.phase in ('idle', 'creep'):
                sign = sign or sweep_sign
            else:
                # The forward threshold is invalid while the head looks sideways.
                sign = sweep_sign or (rules.sign_served and sign_area(detections) >= 0.005)
            # Motor watchdog expires independently if a measurement blocks.
            measured = car.ultrasonic.read(times=1)
            distance = navigation_distance(measured, car.ultrasonic.last_error,
                                           car.ultrasonic.last_pulse_us)
            road = road_status(car.get_grayscale_data(), calibration) if calibration is not None else None
            if human or (sign and not rules.sign_served):
                motors.stop()  # Start the three-second sign timer only once stopped.
            decision = rules.decide(Observation(human, sign, distance, road), time.monotonic())
            if mode == 'free':
                decision = free_course.decide(decision, distance)
            if decision.speed > 0 and not rules.sign_served:
                if lost_sign and roadside_sweep.phase != 'creep':
                    decision = Decision(0, 0, 'Stop: sign lost during approach; waiting to reacquire')
                elif approaching_sign or roadside_sweep.phase == 'creep':
                    decision = Decision(min(decision.speed, 14), decision.angle, 'Approach sign: forward camera; speed capped at 14')
            if sweep_block:
                decision = Decision(0, 0, sweep_reason)
            status_reason = decision.reason
            print(f'{mode}: camera={label}, nearby_person={human}, '
                  f'scan_seconds={scanner.last_seconds:.3f}, frame_age={time.monotonic()-captured:.3f}s; '
                  f'sign_served={rules.sign_served}, sign_area={sign_area(detections):.3f}, '
                  f'sweep={roadside_sweep.phase}, side_target={side_stop_area}; '
                  f'measured_distance={measured}cm; '
                  f'sonar={"OPEN SPACE (no return)" if car.ultrasonic.last_error == "no_return" else distance}; '
                  f'echo={car.ultrasonic.last_error or "OK"}, pulse={car.ultrasonic.last_pulse_us}us; '
                  f'{decision.reason}', '(preview)' if not args.drive else '', flush=True)
            if (args.drive and decision.speed and not halted.is_set() and not shutdown.is_set()
                    and time.monotonic() < deadline
                    and time.monotonic() - captured <= 0.75
                    and distance >= rules.stop_cm
                    and (calibration is None or road_status(car.get_grayscale_data(), calibration) == road)):
                motors.update(decision, captured, deadline, enabled=True)
            else:
                motors.stop()
            if args.drive and decision.speed > 0:
                print(f'MOTOR: active={motors.active}, command={motors.speed}, '
                      f'steering={motors.angle}, approach_motion={roadside_sweep.motion:.2f}s', flush=True)
            shutdown.wait(0.02)
    finally:
        shutdown.set()
        halted.set()
        motors.close()
        car.stop()
        if voice is not None:
            voice.join(timeout=4)
        if camera_worker is not None:
            camera_worker.join(timeout=4)
        if stream is not None:
            stream.close()
        if scanner is not None:
            scanner.close()


if __name__ == '__main__':
    main()
