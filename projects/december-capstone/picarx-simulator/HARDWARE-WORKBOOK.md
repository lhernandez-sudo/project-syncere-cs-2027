# Run your student workbook on the PiCar-X

Keep editing the same single `control_step(car, memory)` code cell in your
Colab notebook. Pass its debug checks, then choose **File > Download > Download
.ipynb**. Save the student's completed copy as `my-driver.ipynb`; the repository
copy is intentionally unfinished. Student solutions do not belong in Git.

`run_workbook.py` reads only the code cell defining `control_step`, including
its personalization variables and helper functions. It does not run the mock
setup, debug, or HTML replay cells. Run only trusted student files: this executes
Python code and is not a sandbox. The real car object subclasses the installed
SunFounder `picarx.Picarx`; it does not replace the hardware library with a mock.

## What transfers

| Workbook code | Physical behavior |
| --- | --- |
| `car.scan()` | Existing YOLO camera adapter returns `human`, `stop sign`, or `clear` |
| `car.ultrasonic.read()` | Measured centimeters from the real ultrasonic sensor |
| `car.stop()` | Stop the motors |
| `car.forward(30)` | Request forward motion; hardware runner caps it at 20 by default |
| `car.set_dir_servo_angle(-25)` | Request left steering; 25 right, 0 straight |
| `car.get_grayscale_data()` | Read the three real ground sensors through SunFounder's library |
| `control_step(car, memory)` | Make one decision; runner repeats it with fresh observations |
| `is_stop_signal()` | The student's for-loop helper transfers with the code cell |
| `launch_countdown()` | The student's while-loop helper transfers; it is not a timer |

Camera and ultrasonic values are captured once per step so every student rule
uses the same snapshot. Camera inference happens with the motors stopped.

## Prepare the Pi once

Stop any Vilib camera stream first with **Ctrl+C**: only one program can own the
camera. SunFounder's robot-hat and picar-x libraries must already be installed.
In the Pi's SSH terminal, obtain this project (or `git pull` an existing checkout):

```bash
cd ~
git clone https://github.com/lhernandez-sudo/project-syncere-cs-2027.git
cd ~/project-syncere-cs-2027/projects/december-capstone/picarx-simulator
sudo apt install -y python3-venv python3-picamera2
python3 setup_camera.py
```

This creates `.camera-venv` with access to Pi OS's system camera/hardware packages,
installs Ultralytics/PyTorch dependencies, and downloads `yolo11n.pt`. Streaming
video working in Vilib does not verify this separate object detector. Installation
and inference must be checked on the Pi, particularly with Python 3.13.

Test detection without motors first:

```bash
.camera-venv/bin/python camera_scanner.py --camera picamera2 --seconds 15
```

Show a person and a printed stop sign to the camera and check the reported labels.
The detector recognizes COCO people and stop signs, not arbitrary custom objects.
If inference exceeds the scanner's two-second limit, it raises an error rather
than allowing movement; investigate timing before driving.

## Copy a completed workbook

To extract a standalone controller, run this on the laptop from the repository
root. It preserves the student cell, helpers, and settings. Output must stay
outside this classroom repository and must not already exist:

```powershell
python projects/december-capstone/picarx-simulator/export_workbook.py "$HOME\Downloads\my-driver.ipynb" "$HOME\Documents\PiCar-private\student-driver.py" --check
```

`--check` executes trusted student code with fake inputs. Failed checks report
the problem without repairing the submission. The exported file remains available
for review. Transfer it with `scp` and pass the `.py` file to `run_workbook.py`
just as you would a notebook. `--drive` refuses to run when these checks fail.

On the laptop in **PowerShell**, adjust the downloaded filename if needed:

```powershell
scp "$HOME\Downloads\my-driver.ipynb" louie@louie.local:~/my-driver.ipynb
```

Enter the Pi password when prompted; do not put it into source files or chat.
Colab runs on Google's computers and does not directly control this local car.
Download and copy the notebook again after making changes.

## Preview before driving

On the Pi, from the simulator folder:

```bash
sudo .camera-venv/bin/python run_workbook.py ~/my-driver.ipynb --seconds 15
```

Preview reads real sensors and prints requested actions, but does not apply drive
or steering requests. Initializing SunFounder's class may center servos. Keep
wheels raised for the first checks. The unfinished repository starter requests
stop even when the view is clear: students must supply their own completed cell.

## Short supervised drive

After preview behaves correctly, place the car on a clear floor and keep the
power switch accessible. Start with five seconds:

```bash
sudo .camera-venv/bin/python run_workbook.py ~/my-driver.ipynb --drive --seconds 5
```

Each decision permits at most a 0.1-second motor pulse, then stops before the next
scan. Speed defaults to 20; the maximum selectable cap is 30. Press **Ctrl+C** to
stop. Normal exceptions and interrupts stop the motors in `finally`. This is a
supervised classroom prototype, not a safety-rated controller; software cannot
guarantee detection or stop a car after power/hardware faults.

An independent runner interlock blocks movement for a detected person, sign,
unknown camera word, invalid distance, or distance below 25 cm, even if a student
requests forward. The printed log distinguishes student requests from permitted
actions. It does not award the simulation score or prove the student's rules are
correct. Complete the notebook checks as well.

## Differences from the guided animation

- **Stop sign:** beginner code stops while the sign remains visible. For this
  first test, remove the demonstration sign to resume. A timed stop and departure
  state can be a later `memory` lesson; no automatic departure is hidden here.
- **Box:** a real box stays put. The workbook stops before it; a worker does not
  automatically move it as in the replay.
- **Personal object:** a string such as `giant sneaker` does not train YOLO.
  Checkpoint 7 remains simulation-only until a detector and a physical maneuver
  are implemented and tested. This runner does not manufacture custom detections.
- **Turning:** physical steering is real, not the replay's guided lane-change
  curve. Do not claim the notebook alone completes a physical obstacle course.
- **Grayscale:** the existing workbook does not follow a line. The real readings
  are available, but thresholds need calibration and student line-following logic.
- **No automatic boot launch:** run manually from SSH; the car should not start
  driving merely because it powers on.

## Troubleshooting

If preview always requests stop, confirm you copied the completed student copy.
If it reports a sensor error or invalid distance, fix that input before driving.
If the camera is busy, stop the previous stream. If pip cannot install PyTorch
for this Pi OS/Python version, retain the working system libraries and report
the install error; do not replace the OS or pretend the detector was validated.

Sources: [SunFounder installation](https://docs.sunfounder.com/projects/picar-x-v20/en/latest/python/install_all_modules.html)
and [Ultralytics Raspberry Pi deployment](https://docs.ultralytics.com/guides/raspberry-pi/).
