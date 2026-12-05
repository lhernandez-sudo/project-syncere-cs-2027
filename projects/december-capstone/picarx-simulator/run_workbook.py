"""Run a downloaded student workbook against the real PiCar-X, preview first."""

import argparse
import ast
import json
import math
from pathlib import Path
import time


def read_student_source(path: Path) -> str:
    """Extract the student's cell without running any notebook code."""
    if path.suffix.lower() == ".ipynb":
        notebook = json.loads(path.read_text(encoding="utf-8"))
        sources = ["".join(cell["source"]) for cell in notebook["cells"]
                   if cell.get("cell_type") == "code"]
        sources = [source for source in sources if any(
            isinstance(node, ast.FunctionDef) and node.name == "control_step"
            for node in ast.parse(source).body)]
        if len(sources) != 1:
            raise ValueError("Keep exactly one code cell defining control_step(car, memory).")
        source = sources[0]
    elif path.suffix.lower() == ".py":
        source = path.read_text(encoding="utf-8")
    else:
        raise ValueError("Choose a downloaded .ipynb workbook or a .py controller.")
    return source


def load_workbook(path: Path):
    """Execute the trusted student cell, preserving its helpers and settings."""
    source = read_student_source(path)
    namespace = {"__name__": "student_workbook", "__file__": str(path)}
    exec(compile(source, str(path), "exec"), namespace)
    controller = namespace.get("control_step")
    if not callable(controller):
        raise ValueError("Define control_step(car, memory) in your student cell.")
    return controller


def check_controller(controller) -> list[str]:
    """Check requested behavior using fake inputs before allowing real driving."""
    class Probe:
        def __init__(self, label, distance):
            self.label, self.distance = label, distance
            self.ultrasonic = self
            self.speed, self.angle = 0, 0
            self.forward_issued = False

        def scan(self):
            return self.label

        def read(self):
            return self.distance

        def stop(self):
            self.speed = 0

        def forward(self, speed):
            self.speed = speed
            self.forward_issued |= speed > 0

        def set_dir_servo_angle(self, angle):
            self.angle = angle

    failures = []
    for label, distance, should_move in (
        ("clear", 80, True), ("human", 80, False), ("stop sign", 80, False),
        ("clear", 24, False), ("clear", 25, True), ("clear", -1, False),
        ("unknown", 80, False),
    ):
        car = Probe(label, distance)
        try:
            controller(car, {})
            ok = (car.speed > 0 and car.angle == 0) if should_move else not car.forward_issued
        except Exception as error:
            ok = False
            print(f"Controller error: {type(error).__name__}: {error}", flush=True)
        print(f"{'PASS' if ok else 'FIX'}: camera={label!r}, distance={distance}", flush=True)
        if not ok:
            failures.append(f"camera={label!r}, distance={distance}")
    memory = {}
    try:
        for label in ("human", "clear"):
            car = Probe(label, 80)
            controller(car, memory)
            if (label == "human" and car.forward_issued) or (label == "clear" and car.speed <= 0):
                failures.append("yield, then resume on clear")
                break
    except Exception as error:
        failures.append(f"resume check: {type(error).__name__}")
    return failures


def workbook_car_type(picarx_base):
    """Subclass the INSTALLED SunFounder class; defer movement until commit.

    The simulator's mock helpers are not imported on the hardware path.
    """
    class WorkbookPicarx(picarx_base):
        is_simulation = False

        def __init__(self):
            self.requested_speed = 0.0
            self.requested_angle = 0.0
            self.label = "unknown"
            self.distance = -1.0
            super().__init__()
            self.halt()
            self._physical_ultrasonic = self.ultrasonic
            # Supply one consistent snapshot to every rule in this step.
            self.ultrasonic = self

        def scan(self) -> str:
            return self.label

        def read(self) -> float:
            return self.distance

        def sample(self, scanner) -> None:
            self.halt()
            self.requested_speed = 0.0
            self.requested_angle = 0.0
            self.label = scanner.scan()
            self.distance = self._physical_ultrasonic.read()

        def forward(self, speed: float) -> None:
            if not isinstance(speed, (int, float)) or not math.isfinite(speed) or not 0 <= speed <= 100:
                raise ValueError("Use forward speed from 0 to 100.")
            self.requested_speed = speed

        def backward(self, speed: float) -> None:
            raise ValueError("This first hardware workbook supports forward and stop only.")

        def set_dir_servo_angle(self, angle: float) -> None:
            if not isinstance(angle, (int, float)) or not math.isfinite(angle) or not -30 <= angle <= 30:
                raise ValueError("Steering must be between -30 and 30 degrees.")
            self.requested_angle = angle

        def stop(self) -> None:
            self.requested_speed = 0.0
            self.halt()

        def halt(self) -> None:
            super().stop()

        def commit(self, *, drive: bool, max_speed: float, pulse: float) -> str:
            # Independent interlock: a mistaken student rule cannot bypass these
            # measured hazards through the supported forward/steering methods.
            blocked = (self.label != "clear" or not isinstance(self.distance, (int, float))
                       or not math.isfinite(self.distance) or self.distance < 25)
            speed = 0 if blocked else min(self.requested_speed, max_speed)
            message = (f"camera={self.label!r} distance={self.distance!r} cm | "
                       f"student speed={self.requested_speed} angle={self.requested_angle} | "
                       f"{'DRIVE' if drive else 'PREVIEW'} speed={speed}"
                       + (" [hazard interlock]" if blocked else ""))
            print(message, flush=True)
            try:
                if drive and speed > 0:
                    super().set_dir_servo_angle(self.requested_angle)
                    super().forward(speed)
                    time.sleep(pulse)
            finally:
                self.halt()
            return message

    return WorkbookPicarx


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path, help="Your downloaded .ipynb or student .py file")
    parser.add_argument("--drive", action="store_true", help="Enable short motor pulses; default previews only")
    parser.add_argument("--seconds", type=float, default=15)
    parser.add_argument("--max-speed", type=float, default=20)
    parser.add_argument("--pulse", type=float, default=0.1)
    parser.add_argument("--model", default=str(Path(__file__).with_name("yolo11n.pt")))
    args = parser.parse_args()
    for value, limit, name in ((args.seconds, 60, "seconds"), (args.max_speed, 30, "max-speed"),
                               (args.pulse, 0.15, "pulse")):
        if not math.isfinite(value) or not 0 < value <= limit:
            parser.error(f"--{name} must be positive and at most {limit}.")
    # Loading a student file executes Python: use only your own trusted work.
    controller = load_workbook(args.workbook.resolve())
    failures = check_controller(controller)
    if args.drive and failures:
        parser.error("Driving blocked. Fix controller checks first: " + "; ".join(failures))
    from picarx import Picarx
    from camera_scanner import CameraScanner

    car = None
    scanner = None
    memory = {}
    try:
        car = workbook_car_type(Picarx)()
        scanner = CameraScanner(args.model)
        scanner.open_camera("picamera2")
        # Warm up while wheels are stopped. Subsequent scans enforce latency.
        scanner.detect_frame(scanner.read_frame())
        print("Preview only." if not args.drive else "Motor pulses enabled. Ctrl+C stops the run.", flush=True)
        deadline = time.monotonic() + args.seconds
        while time.monotonic() < deadline:
            car.sample(scanner)
            controller(car, memory)
            if time.monotonic() >= deadline:
                break
            car.commit(drive=args.drive, max_speed=args.max_speed, pulse=args.pulse)
            time.sleep(0.1)
    except KeyboardInterrupt:
        print("Stopped by operator.")
    finally:
        try:
            if car is not None:
                car.halt()
        finally:
            if scanner is not None:
                scanner.close()


if __name__ == "__main__":
    main()
