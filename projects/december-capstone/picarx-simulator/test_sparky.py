import unittest
import os
import sys
import threading
import queue
import json
from unittest.mock import patch, Mock, call
from types import SimpleNamespace
from pathlib import Path
from sparky import command_from_text, person_in_path, load_course_calibration, FreeCourse, create_car, CameraWorker, prepare_startup_camera
from traffic_driver import Decision
from sparky import make_voice_recognizer, VOICE_PHRASES


class VoiceCommands(unittest.TestCase):
    def test_decoder_uses_command_grammar_and_unknown_option(self):
        factory = Mock()
        model = object()
        make_voice_recognizer(model, factory)
        args = factory.call_args.args
        self.assertIs(args[0], model)
        self.assertEqual(args[1], 16000)
        self.assertEqual(json.loads(args[2]), list(VOICE_PHRASES))
        self.assertIn('[unk]', VOICE_PHRASES)
        for phrase in VOICE_PHRASES[:-1]:
            if phrase.startswith('sparky '):
                self.assertIsNotNone(command_from_text(phrase))
        self.assertIn('sparky', VOICE_PHRASES)
        self.assertIn('free course', VOICE_PHRASES)
        self.assertIsNone(command_from_text('free course'))
        self.assertEqual(command_from_text('a sparky free course'), 'free')
        for phrase in ("he's working free course", "he's forty three course"):
            self.assertIsNone(command_from_text(phrase))

    def test_startup_stops_before_setting_camera_to_25(self):
        car = Mock()
        prepare_startup_camera(car)
        self.assertEqual(car.mock_calls, [call.stop(), call.set_cam_pan_angle(25), call.set_cam_tilt_angle(0)])

    def test_camera_freshness_and_fault_stop(self):
        shutdown, halted = threading.Event(), threading.Event()
        events = queue.Queue()
        scanner = SimpleNamespace(scan=lambda: (_ for _ in ()).throw(RuntimeError('camera failed')))
        worker = CameraWorker(scanner, shutdown, halted, events)
        self.assertIsNone(worker.snapshot(10))
        worker.latest = (10, 'clear', ())
        self.assertIsNotNone(worker.snapshot(10.5))
        self.assertIsNone(worker.snapshot(10.8))
        worker.run()
        self.assertTrue(halted.is_set())
        self.assertIn('camera failed', events.get_nowait()[1])

    def test_camera_worker_shares_existing_frame_with_livestream(self):
        shutdown = threading.Event()
        def scan():
            shutdown.set()
            return 'stop sign'
        frame = object()
        scanner = SimpleNamespace(scan=scan, last_frame=frame,
                                  last_detections=(), last_seconds=0.43)
        stream = Mock()
        worker = CameraWorker(scanner, shutdown, threading.Event(), queue.Queue(), stream)
        worker.run()
        stream.submit.assert_called_once_with(frame, (), 'stop sign', 0.43)
        self.assertEqual(worker.latest[1], 'stop sign')

    def test_constructor_does_not_center_camera_but_keeps_steering(self):
        calls = []
        class Servo:
            def __init__(self, pin):
                self.pin = pin
            def angle(self, value):
                calls.append((self.pin, value))
        module = SimpleNamespace(Servo=Servo)
        def factory(**kwargs):
            servos = [module.Servo(pin) for pin in ('P0', 'P1', 'P2')]
            for servo in servos:
                servo.angle(0)
            return servos
        factory.__module__ = 'fake_picarx'
        with patch.dict(sys.modules, {'fake_picarx': module}), patch('os.getlogin', return_value='louie'):
            servos = create_car(factory)
            self.assertEqual(calls, [('P2', 0)])
            self.assertIs(module.Servo, Servo)
            servos[0].angle(15)
            self.assertEqual(calls[-1], ('P0', 15))

    def test_headless_constructor_fallback_and_restore(self):
        fake_pwd = SimpleNamespace(getpwuid=lambda uid: SimpleNamespace(pw_name='root'))
        with patch('os.getlogin', side_effect=OSError('no terminal')) as original:
            with patch.dict(sys.modules, {'pwd': fake_pwd}), patch('os.geteuid', return_value=0, create=True):
                self.assertEqual(create_car(lambda **kwargs: (os.getlogin(), kwargs)),
                                 ('root', {'ultrasonic_pins': ['D2', 'D3']}))
                self.assertIs(os.getlogin, original)
                with self.assertRaises(RuntimeError):
                    create_car(lambda **kwargs: (_ for _ in ()).throw(RuntimeError('hardware error')))
                self.assertIs(os.getlogin, original)

    def test_interactive_constructor_unchanged(self):
        with patch('os.getlogin', return_value='louie') as original:
            self.assertEqual(create_car(lambda **kwargs: os.getlogin()), 'louie')
            self.assertIs(os.getlogin, original)

    def test_wake_phrase_required_for_motion(self):
        self.assertIsNone(command_from_text('start driving'))
        self.assertIsNone(command_from_text('hey sparky do not start driving'))
        self.assertIsNone(command_from_text('someone said hey sparky start driving'))
        self.assertEqual(command_from_text('Hey Sparky, start driving!'), 'guided')
        self.assertEqual(command_from_text('Hey Sparky, guided course'), 'guided')
        self.assertEqual(command_from_text('Hey Sparky, free course'), 'free')
        self.assertEqual(command_from_text('Hey Sparky stop'), 'stop')
        self.assertIsNone(command_from_text('free course'))

    def test_stop_overrides_motion_without_wake_phrase(self):
        self.assertEqual(command_from_text('stop'), 'stop')
        self.assertEqual(command_from_text('hey sparky start driving stop'), 'stop')
        self.assertIsNone(command_from_text('stopping'))

    def test_camera_and_scan(self):
        self.assertEqual(command_from_text('hey sparky look up'), 'up')
        self.assertEqual(command_from_text('hey sparky look ahead'), 'ahead')
        self.assertEqual(command_from_text('hey sparky what do you see'), 'scan')

    def test_distant_and_side_people_do_not_block(self):
        def person(box):
            return SimpleNamespace(label='human', box=box)
        self.assertFalse(person_in_path([person((0.45, 0.4, 0.55, 0.7))]))
        self.assertFalse(person_in_path([person((0, 0.1, 0.2, 1))]))
        self.assertTrue(person_in_path([person((0.35, 0.1, 0.65, 0.95))]))
        self.assertTrue(person_in_path([person((0.2, 0.6, 0.8, 1))]))
        self.assertFalse(person_in_path([]))

    def test_person_calibration_uses_sample_size_and_rejects_missing_samples(self):
        from person_proximity import build, validate
        with self.assertRaises(ValueError):
            build([], 25)
        data = build([(0.9, 0.8)] * 8, 25)
        distant = SimpleNamespace(label='human', box=(0.3, 0.4, 0.7, 0.9))
        nearby = SimpleNamespace(label='human', box=(0.1, 0.1, 0.9, 1))
        self.assertFalse(person_in_path([distant], data['minimum_height'], data['minimum_width']))
        self.assertTrue(person_in_path([nearby], data['minimum_height'], data['minimum_width']))
        with self.assertRaises(ValueError):
            validate(dict(minimum_height=float('nan'), minimum_width=0.5))

    def test_free_course_does_not_need_road_file(self):
        missing = Path('nonexistent-sparky-calibration.json')
        self.assertIsNone(load_course_calibration(missing, 'free'))
        with self.assertRaises(FileNotFoundError):
            load_course_calibration(missing, 'guided')

    def test_free_distance_bands_and_clear_confirmation(self):
        course = FreeCourse()
        forward = Decision(12, 0, 'clear')
        self.assertEqual(course.decide(forward, 60).angle, 0)
        self.assertEqual(course.decide(forward, 39).angle, 30)
        self.assertEqual(course.decide(forward, 20).angle, 30)
        for _ in range(4):
            self.assertEqual(course.decide(forward, 42).angle, 30)
        self.assertEqual(course.decide(forward, 60).angle, 30)
        self.assertEqual(course.decide(forward, 60).angle, 30)
        self.assertEqual(course.decide(forward, 60).angle, 0)
        self.assertEqual(course.phase, 'cruise')
        self.assertEqual(course.decide(forward, 19).speed, 0)

    def test_stop_rules_override_detour_and_do_not_advance(self):
        course = FreeCourse()
        forward = Decision(12, 0, 'clear')
        course.decide(forward, 35)
        for reason in ('human', 'stop sign', 'invalid sonar', 'too close'):
            stop = Decision(0, 0, reason)
            self.assertEqual(course.decide(stop, 40), stop)
        self.assertEqual(course.clear_samples, 0)

    def test_actual_trial_recovers_without_false_second_obstacle(self):
        course = FreeCourse()
        forward = Decision(12, 0, 'clear')
        for distance in (39, 37, 32, -1, 30.51, -1, 73.83, -1, 20.61):
            decision = course.decide(forward, distance)
            self.assertEqual(decision.speed > 0, distance > 0)
        self.assertEqual(course.phase, 'turn')
        for distance in (72.7, 73, 74):
            decision = course.decide(forward, distance)
        self.assertEqual(decision.angle, 0)
        self.assertEqual(course.phase, 'cruise')
        self.assertEqual(course.decide(forward, float('nan')).speed, 0)


if __name__ == '__main__':
    unittest.main()
