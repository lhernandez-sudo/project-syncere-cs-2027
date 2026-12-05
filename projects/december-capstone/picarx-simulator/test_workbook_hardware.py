"""Hardware bridge checks with fake motors: no Raspberry Pi required."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from run_workbook import check_controller, load_workbook, workbook_car_type


class FakePicarx:
    def __init__(self):
        self.events = []
        self.ultrasonic = Mock()

    def stop(self):
        self.events.append(("stop",))

    def forward(self, speed):
        self.events.append(("forward", speed))

    def set_dir_servo_angle(self, angle):
        self.events.append(("steer", angle))


class WorkbookTests(unittest.TestCase):
    def test_preflight_catches_forward_after_hazard_stop(self):
        def broken(car, memory):
            car.stop()
            car.forward(30)
        failures = check_controller(broken)
        self.assertTrue(any("unknown" in item for item in failures))
        self.assertTrue(any("human" in item for item in failures))

    def test_preflight_catches_unconditional_stop(self):
        failures = check_controller(lambda car, memory: car.stop())
        self.assertTrue(any("clear" in item for item in failures))

    def test_loads_only_student_cell_with_personalization_and_helpers(self):
        cells = [
            {"cell_type": "code", "source": ["raise RuntimeError('setup must not run')"]},
            {"cell_type": "code", "source": [
                "custom_object = 'sneaker'\ndef helper(): return custom_object\n"
                "def control_step(car, memory): memory['object'] = helper()\n"]},
            {"cell_type": "code", "source": ["raise RuntimeError('debug must not run')"]},
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "student.ipynb"
            path.write_text(json.dumps({"cells": cells}), encoding="utf-8")
            controller = load_workbook(path)
        memory = {}
        controller(None, memory)
        self.assertEqual(memory, {"object": "sneaker"})

    def test_actual_distributed_starter_remains_stopped(self):
        controller = load_workbook(Path(__file__).with_name("picarx-camera-decisions.ipynb"))
        car = workbook_car_type(FakePicarx)()
        car.label, car.distance = "clear", 100
        controller(car, {})
        self.assertEqual(car.requested_speed, 0)

    def test_commands_are_deferred_and_preview_never_drives(self):
        car = workbook_car_type(FakePicarx)()
        car.label, car.distance = "clear", 100
        car.forward(30)
        car.set_dir_servo_angle(-25)
        car.commit(drive=False, max_speed=20, pulse=0.01)
        self.assertFalse(any(e[0] in ("forward", "steer") for e in car.events))

    def test_motor_pulse_is_capped_and_always_stopped(self):
        car = workbook_car_type(FakePicarx)()
        car.label, car.distance = "clear", 100
        car.forward(30)
        with patch("run_workbook.time.sleep", side_effect=KeyboardInterrupt):
            with self.assertRaises(KeyboardInterrupt):
                car.commit(drive=True, max_speed=20, pulse=0.1)
        self.assertIn(("forward", 20), car.events)
        self.assertEqual(car.events[-1], ("stop",))

    def test_hazards_and_invalid_distance_block_even_wrong_student_code(self):
        for label, distance in (("human", 100), ("stop sign", 100), ("clear", 24),
                                ("clear", -1), ("clear", float("nan")), ("unknown", 100)):
            with self.subTest(label=label, distance=distance):
                car = workbook_car_type(FakePicarx)()
                car.label, car.distance = label, distance
                car.forward(100)
                car.commit(drive=True, max_speed=20, pulse=0.01)
                self.assertFalse(any(e[0] == "forward" for e in car.events))

    def test_sampling_stops_and_resets_previous_request(self):
        car = workbook_car_type(FakePicarx)()
        car.forward(30)
        car._physical_ultrasonic.read.return_value = 45
        scanner = Mock()
        scanner.scan.return_value = "clear"
        car.sample(scanner)
        self.assertEqual((car.scan(), car.ultrasonic.read()), ("clear", 45))
        self.assertEqual(car.requested_speed, 0)
        self.assertEqual(car.events[-1], ("stop",))


if __name__ == "__main__":
    unittest.main()
