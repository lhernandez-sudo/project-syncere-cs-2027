# PiCar-X paper-road traffic demonstration

This instructor program combines the actual Pi camera, three grayscale sensors,
ultrasonic sensor and installed SunFounder motor/steering library. Students can
relate its decisions to their own conditions, functions and loops. The perception
backend is the already-tested OpenCV/Picamera2 and YOLO environment; TensorFlow
is not needed or replaced.

## Prepare the printed road

Tape the paper flat to a level floor. Use a continuous, solid road area with
strong contrast against the surrounding paper. The three downward-facing
sensors must be able to distinguish road from background. Narrow center stripes,
text, dashed markings, shiny tape and paper seams can confuse this simple
controller. It follows reflectance, not the meaning of a printed road picture.
Start with one straight section and gentle curves. An ambiguous pattern or lost
road produces a stop; this version does not choose branches or turn at intersections.

Keep a person at the power switch and start with wheels raised. Do not use an
elevated track: road/background calibration is not independent cliff detection.
The grayscale module is being used for course position, not a separate cliff
sensor. The ultrasonic sensor measures distance, not object identity. Boxes
cause a stop, not an unobserved maneuver around people or off the paper.

## Rules

- A detected person always stops the car, including after a completed sign stop.
  Wait for a clear camera view for at least one second before considering movement.
- A qualifying stop sign starts a minimum three-second stopped interval, even
  if the detection briefly disappears. This is the chosen classroom rule.
- Proceed only if the camera is clear of people, the road is detected and the
  ultrasonic readings are valid and at least 30 cm. A still-visible served sign
  is remembered so the car can pass it rather than stop forever.
- Re-arm sign stopping only after the sign has been absent for two seconds and
  at least one second of actual commanded movement has occurred. Signs must be
  spaced apart; this is not sign identity tracking and can miss a second sign
  that appears before re-arming. Stop and reset the run for closely spaced signs.
- Invalid sensor readings, missing calibration, camera errors or a lost course
  block driving. Obstacles take priority over steering corrections.
- Motors remain stopped during synchronous camera scanning. Driving consists of
  low-speed pulses of at most 0.1 seconds, followed by a stop. This will look
  deliberate and intermittent rather than like a continuously moving road car.

This is a supervised classroom demonstration. Camera misses and blind spots,
stopping distance, cross traffic and road-right-of-way are not fully modeled;
it does not establish compliance with public-road traffic laws.

## On the Pi

### Temporary camera-only test

If the ultrasonic sensor is unavailable, this explicitly requested demonstration
mode skips both distance and floor sensing:

```bash
.camera-venv/bin/python traffic_driver.py --camera-only --drive --seconds 10 --speed 10
```

It moves straight in pulses, yields for people and waits at stop signs. It does
not avoid generic boxes or track the paper road. Runs are capped at 15 seconds,
speed 10 and 0.05-second motor pulses. Clear a level floor lane and remain at the
power switch; camera misses are still possible. Omit `--drive` for a stopped
preview. Normal mode still stops on missing/invalid ultrasonic readings.

Stop any camera preview first with **Ctrl+C**; only one process can own the CSI
camera. From the repository root:

```bash
git pull --ff-only
cd projects/december-capstone/picarx-simulator
```

The `.camera-venv` prepared for the live scanner must exist. If needed run
`python3 setup_camera.py` once. The Pi also needs the installed `picarx` and
`robot_hat` packages and hardware access. Use the environment interpreter below
so the camera model packages remain available.

### 1. Calibrate, with motors stopped

For a short straight-ahead demonstration without calibration, use
`.camera-venv/bin/python traffic_driver.py --straight-only --drive --seconds 15 --speed 12`.
People, stop-sign waits and ultrasonic stops remain active. This mode has no
road steering, floor sensing or edge detection. Use only on an open, level floor
under direct supervision, with a clear lane and someone at the power switch.
Omit `--drive` to preview it stopped first. Calibration is still required for
the printed-road following mode below.

```bash
.camera-venv/bin/python traffic_driver.py --calibrate
```

The two prompts sample all three sensors over a uniform **road-colored patch**,
then a uniform **background-colored patch**, at normal driving height. Use the
actual printer colors and paper. The file is saved to
`~/picarx-traffic-calibration.json`, outside the shared repository. Insufficient
contrast is rejected. Recalibrate after changing the print, floor or sensor height.

### 2. Preview decisions without driving

```bash
.camera-venv/bin/python traffic_driver.py --seconds 30
```

Check the printed `road=(left, center, right)` values while moving the STOPPED
car by hand across the print. Verify that a left correction really corresponds
to road on the left. Check a person entering/leaving view, a sign, and a box.
This command does not start the browser feed; it prints decisions in the terminal.
The program still initializes the real car; its servos may center on initialization.

### 3. Supervised short driving test

```bash
.camera-venv/bin/python traffic_driver.py --drive --seconds 15 --speed 12
```

Use **Ctrl+C** or the physical power switch to stop. If steering is physically
reversed, stop the run and use `--invert-steering` after checking wheel direction
with the wheels raised. Do not make the first drive a pedestrian collision test.
Use a person detection test while stationary, then a sign and empty course.

The camera and controller stop before each scan. A blocked operating system or
motor driver is not covered by a hardware watchdog here; retain physical supervision.

## Validation

Run without hardware from this directory:

```bash
python -m unittest test_traffic_driver test_camera_scanner test_camera_detection_preview test_latest_camera_frame
```

Local tests cover pedestrian priority, the full sign wait, passing a served sign,
re-arming, invalid distance, road loss, steering decisions, calibration, stopped
preview and motor cleanup. Actual calibration, steering direction, reliable sign
detection and stopping distances still require the printed-course bench tests.
