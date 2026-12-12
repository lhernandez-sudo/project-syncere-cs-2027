# PiCar-X classroom connection kit

## Stopped roadside-sign sweep

Sparky retains 25-degree upward tilt and centers physical left/right at startup.
When an unserved sign is clipped at a frame edge or lost during approach,
it stops motors and searches the calibrated side first (default +20), the opposite
side, then forward using `set_cam_tilt_angle()`.
Settling is 0.2 seconds; only scans begun after settling count. Each unsuccessful
pose requires two fresh frames when side calibration is installed (one without it). Any qualifying detected sign box can count,
including a partial sign; there is no full-face requirement during a sweep.
Without side calibration, a reacquired sign starts/completes the existing
three-second stopped interval. With side calibration, the matching side view
must reach the calibrated image area. A farther sign returns the camera forward,
waits for a fresh settled view, then allows 0.45-1.4 seconds of commanded
motion at speed <=14, with longer intervals for smaller/distant sign boxes
and shorter intervals as the stopping threshold approaches before another stopped sweep (three-second wall-time cap
if movement is blocked). Person, sonar, road and fresh-camera checks still apply
on every forward update. Finding a sign at another, uncalibrated angle leaves the vehicle stopped and
requests side-calibration review; it never claims a completed sign stop.
Forward-view size thresholds are not used while looking sideways.
The head returns forward during the mandatory three-second stop, absorbing
its settling time into that hold. A fresh settled forward view is still required
before movement. A failed sweep remains stopped; reposition and issue a new
course command. Person/sonar rules and voice stop still apply. No timed blind
driving is used. For a closer side-view stop, run the one-time side calibration below; no exact
live stopping distance is inferred. Validate head direction and
recognition on the physical car during a supervised run.

### Side-view reference for closer stopping

From the simulator folder, stop Sparky and all previews. Keep the car on the floor,
sign beside the road at normal height, and front bumper 30 cm before the signpost
along the road. Run:

```bash
sudo systemctl stop sparky
sudo ./.camera-venv/bin/python sign_proximity.py --distance-cm 30 --side-angle 20
```

This stops motors, sets upward tilt 25 and horizontal +20, waits five seconds,
and samples ten seconds. Partial detections count in this side mode. It preserves
the previous forward threshold and adds the side threshold to the same JSON.
The head returns forward on exit. If +20 looks away from the sign, use -20;
the sweep then prioritizes that calibrated side. Near signs must still actually
be detected; accepting partial boxes cannot recognize an invisible sign.
Restart Sparky only after a Saved message; test under supervision.

## Calibrate a closer stop-sign approach

Stop Sparky and any separate preview. Keep the car stationary at 25-degree
camera elevation; place this same sign beside the road at its normal height,
with its face 30 cm ahead of the front bumper. Run from the simulator folder:

```bash
sudo systemctl stop sparky
sudo ./.camera-venv/bin/python sign_proximity.py --distance-cm 30
```

The entire face must fit in view. If clipped, use a farther reference and change
`--distance-cm` to match. No motors or servos are initialized. The script waits
five seconds and samples for ten, saving only after eight full-sign detections.
Sparky loads `/home/louie/picarx-sign-calibration.json` on restart. With that
file, distant signs cap approach speed at 14; the three-second stop starts at
85% of the calibrated apparent area, allowing some margin for processing.
Losing the sign during approach stops motion until reacquisition. A completed
stop still uses the existing served-sign latch. Without the file, detection
still triggers the original immediate stop. This is not a live cm measurement;
validate actual stopping position in a supervised run. The sonar obstacle stop
is independent and may stop the car sooner if something is in its path.

## Calibrate person proximity

Stop Sparky and any separate preview, keep the car stationary with its camera
at the selected 25-degree tilt, and place one person 25 cm ahead of the car.
From this folder run:

```bash
sudo systemctl stop sparky
sudo ./.camera-venv/bin/python person_proximity.py --distance-cm 25
```

The script initializes no motors or servos, waits five seconds, and collects
ten seconds of camera samples. At least eight unambiguous person detections
are required; failure preserves any previous calibration. Sparky loads the
result from `/home/louie/picarx-person-calibration.json` on restart.
With no file it retains the previous person thresholds. The result tunes
apparent bounding-box size, not actual distance; pose, clothing, lighting and
cropped legs affect detection. Test near, far and crossing people stationary
first. Validate stopping distance separately during a supervised floor run.
The independent ultrasonic obstacle stop remains active. This is not a 5 cm rule.

## Camera processing and motion continuity

Sparky uses a 320-pixel general person/sign detector plus the unchanged
320-pixel custom sign model. `--image-size 480` restores the larger general
model input for comparison; smaller inputs can miss small/distant people.
The two-thread CPU budget is reapplied after both YOLO predictors warm up,
since their initialization can override Torch thread settings.
The 750 ms capture-age and 200 ms motor-renewal limits remain unchanged.
Logs report scan duration, capture age and whether a sign has already been served.
At a 430 ms scan interval, consecutive results can leave a gap in fresh coverage;
aim for scans consistently below about 300 ms under voice and livestream load.
Test people and the sign with motors disabled before the next supervised run.

## Camera dashboard and recent log

The livestream page shows course mode, the 30-second run countdown, commanded
motor state, scan timing and the current controller reason. The Recent controller
log retains the last 40 events in RAM: recognized command events, decision changes
and camera errors. Scroll upward to inspect; it follows new entries only when
you are already at the bottom. Refresh does not clear it; a service restart does.
These are motor commands, not wheel odometry. The viewer provides no drive controls.
Students on the same network can see these operational messages.
See [the showcase checklist](../SHOWCASE-CHECKLIST.md) for daily startup.

## Automatic live camera viewer

Sparky starts a read-only annotated camera feed on port 9001 at service startup,
even while waiting for voice commands. Run `open-picarx-camera.bat` at the repo
root on a laptop on the same network; press Enter for `louie.local` or enter
the Pi IP. The viewer does not control motors; the car may be driving.
Only the latest frame is retained in memory; no recording is saved.
The feed is visible to devices able to reach the Pi on that network.
Do not run the separate camera preview while Sparky owns the camera/port.
Use `--stream-host 127.0.0.1` with SSH forwarding for a local-only viewer,
or `--stream-port` to change the port. School client isolation can block LAN viewing.


## Recognizing the handmade classroom stop sign

A locally trained one-class detector can be installed at
`/home/louie/.local/share/sparky/stop-sign/handmade-stop-sign.pt` using
`sudo ./.camera-venv/bin/python install_sign_model.py /path/to/best.pt` with
Sparky stopped. The installer verifies the class name `handmade stop sign`.
The shared scanner automatically prefers that model over photo-feature matching
when it is installed, running at 320 pixels and a 0.55 detection threshold.
It supplements, rather than replaces, YOLO's normal person/stop-sign detector.
Both courses, trials and preview receive the same stop-sign detections.
`SPARKY_SIGN_MODEL` can override the local path. This optional model is not
downloaded or activated automatically by a code update.

`train_handmade_sign.py --data /path/to/dataset.yaml --output /private/training`
is an instructor tool for local CPU fine-tuning. Label real sign boxes and
sign-absent frames, reserve unseen images for validation, and review false
positives/negatives at the actual 0.55 threshold. Validation frames from one
capture sequence are not independent evidence across rooms or lighting.
Training callbacks for external tracking/upload integrations are disabled;
captured images and generated weights remain outside Git. On-Pi inference
latency must fit the existing freshness watchdog before motor operation.

The shared `CameraScanner` can supplement YOLO with denoised SIFT feature matching and
RANSAC geometry against a deliberately cropped reference photo. This feeds
the same stop-sign label into guided course, free course, the automatic trials
and camera preview. Normal three-second sign handling and person yielding
remain active. Device pins and the startup camera angle are unchanged.

First stop the service and capture 40 photos over about 20 seconds:

```bash
sudo systemctl stop sparky
sudo ./.camera-venv/bin/python capture_stop_sign.py
```

Keep the whole sign face in view, ideally varying distance and angle slightly.
This script does not initialize the car or change servo positions. Images and
a labeled contact sheet are saved under `/home/louie/picarx-sign-photos/` outside
Git. Capturing alone does NOT activate a reference. Inspect a clear image and
choose pixel bounds that include only the sign face, not its post/background.
Install that crop with:

```bash
sudo ./.camera-venv/bin/python capture_stop_sign.py \
  --install-reference /path/to/sign-00.jpg --roi LEFT TOP RIGHT BOTTOM
```

Replace the filename and four bounds with values from the actual image; they
are not example coordinates to copy blindly. The installer checks reference
features before replacing `/home/louie/.local/share/sparky/stop-sign/reference.jpg`.
Restart the camera preview and verify `stop sign custom reference` appears
from approach distances and several angles; also test scenes without the sign.
Then restart Sparky. Missing references leave YOLO active as before.

The matcher requires geometrically consistent feature matches, spatial coverage and a valid
projected quadrilateral. It compares visual features rather than training a
new neural model or learning a generic octagon class. Poor lighting, a blurry
crop, severe angles or a featureless sign can still prevent recognition.
The displayed reference label is not a calibrated probability. Tests use
synthetic images; physical sign accuracy and added inference latency need
on-Pi verification. `SPARKY_SIGN_REFERENCE` can select another local reference.

The first captured set was severely underexposed and noisy. Tests on those
photos found poor cross-view matching, so a source-frame match alone must not
be treated as a working calibration. New CSI captures, preview and both courses
now share center-weighted autoexposure, +2 EV compensation and frame durations
of 33–100 ms to allow longer exposure. This uses Picamera2 controls rather than
only digitally brightening already noisy pictures. `SPARKY_CAMERA_EV=0` restores
neutral compensation for bright rooms; capture also accepts `--exposure-ev 0`.
The capture tool now records exposure/gain and center brightness metadata.
Physical exposure and motion-blur behavior still need on-Pi verification.
Light the sign face directly and avoid placing a bright light behind it.

Feature extraction now denoises and enhances local contrast. At least eight
geometrically consistent matches, a 65% inlier ratio and spatial coverage are
required. Up to five optional `reference-*.jpg` angle variants beside the main
reference can supplement it. These are not automatically learned from uncropped
room photos. Re-test absent-sign scenes and approach distances before activation.

## Smooth rear-wheel motion

Sparky defaults to `--speed 18`; use `--speed 12` for a slower cruise.
These are motor commands, not measured vehicle speeds. Guided road corrections
remain capped at 12; free-course turns are capped at 14. Validate stopping
distance on the physical course after changing speed.

Sparky and the automatic floor trials now use `continuous_drive.py` rather than
stopping after every 0.1-second pulse. Repeated clear decisions renew forward
motion. Startup uses speed 10, rising toward 18 straight/14 free-course turning at 16 command
units per second; these units are not measured cm/sec. Slowdowns and stops are
immediate. Steering while moving changes at up to 90 degrees/sec rather than
jumping directly from zero to 30 degrees. Steering is positioned before a
stopped start. Each angle change also refreshes SunFounder's `forward()` call,
which computes the rear-wheel differential from steering angle. Pin mappings
and camera position are unchanged.

A separate software watchdog checks about every 10 ms and stops motion when
the main loop has not renewed its 200 ms deadline, camera data reaches 750 ms
old, the run ends, or the stop/shutdown event is set. A new hazard decision
stops directly. People and unserved signs stop the motors before the sign timer
is evaluated. Motor-on time is accounted separately for sign rearming and logs;
it is not measured wheel travel. These timing bounds are software targets, not
hard real-time guarantees. HAT power remains the manual emergency stop.

## Open-space sonar policy

Sparky and `free_course_trials.py` distinguish the complete long pulse observed
on this car (about 70.7 ms) from GPIO/capture failures. Complete 60–85 ms pulses
are tagged `no_return` and allow open-space driving; they are not distance
measurements. The internal 400 cm navigation sentinel only means "do not stop
for this no-return signal" and is logged separately from measured distance.
The trial runner's stationary gate accepts these signals as usable input.

Missing rising/falling edges, stuck-high echo, and other out-of-range pulses
still stop driving. Positive distances retain the existing 20 cm free-course
stop, 40 cm steering threshold and 30 cm guided-course stop. Person yielding,
the three-second stop-sign wait, road tracking in guided mode, stale-camera
stops and voice stop remain active. Device mappings are unchanged.

This policy is based on observed pulse behavior, not automatic sensor-fault
diagnosis. A disconnected acoustic element or poorly reflecting object can
also yield no return, so it cannot guarantee obstacle absence. Use supervised
courses and verify nearby objects are detected before driving. The bench tests
continue reporting raw no-return values as non-measurements; standalone
`traffic_driver.py` retains its stricter invalid-distance policy.

## Automatic free-course trials (separate from startup)

`free_course_trials.py` runs with no prompts: 15 stationary ultrasonic readings,
then three 15-second free-course trials separated by three stopped seconds.
It aborts if the initial distance check fails or a physical trial cannot
authorize any movement. It does not run at boot or tune
parameters automatically. Absolute distance calibration needs ruler measurements;
the report records observed distances and latency, not invented ground truth.

On a supervised flat floor with room on the right, stop the voice service first:

```bash
sudo systemctl stop sparky
sudo ./.camera-venv/bin/python free_course_trials.py --drive
```

Omit `--drive` for stationary decision preview. Ctrl+C ends all trials and stops
the motors; keep the HAT switch reachable. This separate runner does not listen
for voice commands. Camera, stop-sign, person and ultrasonic protections remain
active. It cannot verify side clearance, detect floor edges, or measure wheel
travel. Reports are saved outside Git under `~/picarx-checks/free-trials-*.json`
(under `/root` when run with sudo). Each report includes sensor errors, camera
age, decisions and commanded movement duration; these are not observed travel.

Sparky and this runner now scan the camera in a separate thread. They reject
frames older than 0.75 seconds, take one bounded sonar measurement per decision,
and renew continuous driving through the watchdog described above. This reduces
serial waiting without raising speed. Physical response times and turning
accuracy still need trials.
Restart the voice service afterward with `sudo systemctl start sparky`.

## Sparky: Project SYNCERE voice controller

### Easier spoken commands

Say `Sparky, free course` in one phrase, or say `Sparky`, pause briefly, then
`free course` within four seconds. The terminal prints SPARKY READY after a
recognized wake-only utterance. Short forms `Sparky, free`, `Sparky, guided`,
`Sparky, scan`, and `Sparky, look forward` are accepted too.
Movement still requires final recognition. Bare movement commands outside the
wake window do nothing; stop works immediately without the wake word.
A wake window accepts only one utterance and expires after four seconds;
unrelated speech or negation consumes it without starting motion. No audio
recordings are saved. Test recognition in the speech-only diagnostic first.

### Quiet voices and microphone sensitivity

Command matching now tolerates small errors in all supported commands. It
requires the leading wake word **Sparky** (80% name similarity, with Sparkie
accepted as a spelling variant; the older greeting is optional),
then at least 85% command similarity and a 12-point lead over other actions.
Exact commands bypass the action similarity ranking after the wake check.
Examples: "sparky free course", "sparkie guided courses", and
"sparky look ahed". Unrelated "he's working" is still rejected. Explicit
negation is rejected. Close spellings of stop can cancel without the wake phrase.
Fuzzy matching is heuristic and can increase false matches; verify using the
speech-only diagnostic before physical operation. Voice stop is not a substitute
for the accessible HAT switch.

Recognition now uses Vosk's focused phrase vocabulary for the supported
"sparky ..." commands, plus `[unk]` for unknown speech. This helps avoid
open-dictation substitutions such as "he's working". The command parser still
requires a recognizable Sparky wake phrase; unrelated everyday phrases are not aliases for
driving. A constrained vocabulary can still misrecognize noise, so test first
in the speech-only runner. If Vosk prints an "Ignoring word missing in
vocabulary" warning for Sparky, retain that output for diagnosis.

If microphone levels respond but commands do not register, use the speech-only
diagnostic with the service stopped:

```bash
sudo systemctl stop sparky
sudo ./.camera-venv/bin/python speech_diagnostic.py
```

It prints partial/final recognized words and whether they match a command.
Speak one whole wake phrase plus command, then pause for two seconds. No car
or camera is initialized and recognized commands cause no action. Words are
displayed in the foreground terminal; no transcript/audio files are created.
Ctrl+C exits. Share only the relevant recognition lines for debugging.
If clipping is reported while speaking, test with
`sudo ./.camera-venv/bin/python speech_diagnostic.py --gain 1` before increasing
sensitivity again. This overrides diagnostic gain only; service gain is separate.

Sparky applies 3x digital gain to PCM16 audio before offline recognition. Use
`--mic-gain 1` for no boost, or up to 8 for testing; samples saturate rather than
wrapping. Every five seconds `MIC LEVEL` logs the strongest raw audio RMS
(dBFS, closer to zero is louder) and maximum clipping percentage. No audio or
recognized conversation transcript is saved by this diagnostic.

Watch `sudo journalctl -u sparky -f` while speaking normally. If clipping occurs,
reduce gain. If raw input is almost silent, raising software gain cannot fix
a muted capture channel or improve the signal-to-noise ratio. Inspect actual
hardware controls using `amixer -c Device scontrols` and `amixer -c Device`,
then adjust the supported capture control rather than guessing its name.
Avoid placing the microphone beside motor noise or obstructing its pickup.

To persist a different gain without replacing the existing driving command,
use `sudo systemctl edit sparky` and enter:

```ini
[Service]
Environment=SPARKY_MIC_GAIN=4
```

Then `sudo systemctl daemon-reload` and `sudo systemctl restart sparky`.
If `--mic-gain` is explicitly present in ExecStart it takes priority over the
environment value. Wake-phrase matching remains unchanged; only stop bypasses
the wake phrase. Physical quiet-speech recognition still needs testing on the Pi.

`../sparky.py` is the master controller. It owns the real car, camera and
offline Vosk microphone listener; do not run a second driving/preview program
at the same time. No audio recordings are saved or sent to a cloud service.
The initial model/package download needs internet. Python 3.13 on this Pi
still needs an actual install/recognition test; local tests cover command parsing.

For guided course, first calibrate the printed road with `traffic_driver.py --calibrate` as the
normal Pi user so `~/picarx-traffic-calibration.json` exists. If you calibrated
using sudo, pass that file's actual path instead; sudo may have saved it under
`/root`. From the simulator directory, install the boot listener:

```bash
bash classroom-setup/install-sparky.sh
sudo journalctl -u sparky -f
```

The installer enables `sparky.service` immediately and at future boots in
**preview mode**: motors stay stopped even after a start command. It requires
the USB capture device `plughw:CARD=Device,DEV=0`; use `arecord -l` to verify
the card name if the microphone changes. Initialization can center servos,
so support the car with wheels raised for the first startup test.

Commands (say the wake phrase and command together):

- **Sparky, guided course**: starts a maximum 30-second printed-road
  session with road tracking, person yielding, stop signs and ultrasonic stops.
  Refuses to start if road calibration is missing or invalid.
- **Sparky, free course**: starts a maximum 30-second obstacle-detour
  session without floor tracking/calibration; person yielding, stop signs and
  ultrasonic stops remain enabled. Navigation follows SunFounder's
  [official obstacle avoidance example](https://github.com/sunfounder/picar-x/blob/2.1.x/example/4.avoiding_obstacles.py):
  straight at 40 cm or more, steer right at 20–40 cm. After turning, three
  consecutive readings of at least 45 cm are required to straighten, reducing
  chatter around the 40 cm boundary. Invalid readings
  stop movement and reset clear confirmation without permanently blocking the
  course. Below 20 cm it stops; unlike the vendor example, it does not reverse
  without rear clearance sensing. Speeds are 18 straight/14 turning rather
  than the vendor's power 50. People and signs override navigation.
  Use a flat floor with verified space on the right: forward sonar cannot
  measure side clearance. This is reactive avoidance, not room mapping or
  guaranteed return to the original path after passing an object.
- **Sparky, start driving**: alias for guided course.
- **Stop**: cancels without a wake phrase, including partial recognition.
- **Sparky, what do you see**: stops, scans and prints the label in logs.
- **Sparky, look up**: stops and sets physical elevation to 45 degrees.
- **Sparky, look ahead**: stops and sets elevation to zero.

Unknown speech does nothing. Microphone capture failure stops the controller;
restarts boot stopped and never resume a previous driving command. Silence
does not authorize motion, but an already requested session can run until its
30-second limit. Human/sign/ultrasonic rules remain active in both modes;
road tracking applies only to guided course.
Speech recognition can miss commands: it is not an emergency-stop system.
Keep the HAT power switch accessible and supervise all physical driving.

After stopped recognition tests and road calibration pass, stop the service
and test a foreground run with wheels raised:

```bash
sudo systemctl stop sparky
sudo ./.camera-venv/bin/python sparky.py --drive \
  --voice-model "$HOME/.local/share/sparky/vosk-model-small-en-us-0.15" \
  --calibration "$HOME/picarx-traffic-calibration.json"
```

Ctrl+C stops this foreground controller. To enable motion-capable listening
at boot after supervised tests, use `sudo systemctl edit --full sparky` and
append `--drive` to its existing `ExecStart` line. Then run
`sudo systemctl daemon-reload` and `sudo systemctl restart sparky`.
It still boots stopped and waits for the wake command. To disable all startup
listening: `sudo systemctl disable --now sparky`.

## Camera orientation on Louie's current car

### Person proximity for this small car

The car is approximately 5 inches wide and 12 inches long. Guided course uses a
30 cm ultrasonic gap (about one car length); free course steers below
40 cm and stops below 20 cm. A person elsewhere in the frame
no longer automatically stops Sparky: a fresh person box must overlap the
central 40% of the image, reach the lower 35%, and occupy at least 55% of image
height or 35% of image width (to account for a nearby cropped person).
Relevant person detections retain the traffic controller's one-second clear
hold. The scanner's broad person label is printed but does not override this
filter. This change applies to `sparky.py`; the standalone `traffic_driver.py`
retains its original person behavior.

These are uncalibrated image thresholds, NOT metric person distances or a
guarantee that someone ten feet away is ignored. Camera tilt, person height,
occlusion and lens field of view affect them. Test near/far and crossing people
at the actual 25-degree startup pose with motors disabled before floor driving.
`--person-min-height` adjusts the height threshold; the width condition remains.
The ultrasonic sensor cannot identify which object returned an echo and
does not cover the whole car width. Do not rely on it alone for pedestrians.

Verified December 9, 2026: the camera pan and tilt servo connections are
swapped relative to the SunFounder API names. Keep this mapping when preparing
the autonomous driving script unless the physical wiring is changed:

| Intended physical motion | Method on this car |
| --- | --- |
| Tilt up/down | `car.set_cam_pan_angle(angle)` |
| Look left/right | `car.set_cam_tilt_angle(angle)` |

Louie confirmed that `car.set_cam_pan_angle(15)` tilts the camera upward;
the Sparky startup elevation is **25 degrees**, selected to retain both road and sign visibility.
The explicit `look up` command still uses **45 degrees**.
The stop sign is approximately **12 inches (30.5 cm) above the ground**.
If using the requested +45-degree look command, verify the sign is visible at
the intended approach distance while retaining a useful view of the road.
Sign height alone does not determine the required angle.

Sparky and `hardware_check.py sensors` suppress SunFounder's constructor
centering writes to camera servos P0/P1. Sparky then explicitly stops the motors
and sets physical camera elevation through `set_cam_pan_angle(25)` before
opening the camera or starting voice recognition. This happens at every service
start, restart and boot; `--camera-elevation` can override the default.
The sensor-only bench test still leaves camera position alone. Starting a course
does not reset the angle. Explicit look commands still move it. Initialization
still resets the HAT MCU and centers steering, so it cannot guarantee the camera
holds torque through the reset. Other bench sections and the standalone traffic
driver still use normal initialization. Recheck the mapping if plugs are moved.

## Hardware checks before the road demo

If stationary sonar passes but floor driving quickly produces invalid echoes,
use the no-prompt fixed-position isolation sequence. Put the car on a stable
support with all wheels raised and hold a flat target fixed 20–30 cm directly
ahead through the entire test:

```bash
sudo systemctl stop sparky
sudo ./.camera-venv/bin/python sensor_load_test.py --wheels-raised
```

It records 15 samples in each phase: sonar alone, camera inference running,
steering right with wheels stopped, short wheel pulses with camera running,
and stopped after the motor test. Camera position and D2/D3 mapping remain
unchanged. It centers steering at the end; no floor driving is performed.
It prints phase summaries and Pi throttling flags, and saves raw pulse data
under `~/picarx-checks/sensor-load-*.json`. Flags do not measure HAT motor-supply
voltage. A failing phase identifies a correlation, not a confirmed electrical
or software cause. If all phases pass, investigate target angle/range as the
whole car turns. Keep invalid measurements stopped while diagnosing.

For isolated ultrasonic debugging, stop Sparky and run:

```bash
sudo ./.camera-venv/bin/python sonar_diagnostic.py
```

This initializes only the D2/D3 ultrasonic pins, not `Picarx`, so it does not
reset the MCU or move servos. On the installed lgpio driver the reader claims
echo alerts and measures kernel-timestamped rising/falling edges rather than
polling Python Pin methods. Output includes backend and raw pulse microseconds.
The edge path has simulated tests but still requires physical validation.

Sparky, the sensor bench check and the traffic driver wrap the installed sensor
with `ultrasonic_reader.py`. It reads the existing echo GPIO directly when
exposed, otherwise uses the installed Pin's public `value()` method. It waits
for idle/rising/falling states with monotonic deadlines, spaces triggers by
60 ms and retries invalid measurements up to three times. It does not modify
site-packages or change the pins. Missing echoes still block driving.
The bench output reports `echo_stuck_high_before_trigger`,
`no_echo_rising_edge`, `echo_did_not_fall`, or an out-of-range pulse instead
of the vendor driver's ambiguous -2. Simulated timing tests pass; the change
still needs actual Pi distance validation, including under camera/voice load.

Ultrasonic configuration is explicit in Sparky, the bench check and the traffic
driver: **trigger D2, echo D3** (Robot HAT logical names, not physical header
pin numbers). This matches the SunFounder defaults used by the earlier
successful bench checks. No alternate pin pair was recorded in those tests.
Passing the pair explicitly removes reliance on installed library defaults;
it does not establish the cause of intermittent -2 readings. Stop the Sparky
service before independent GPIO tests so two programs do not share the sensor.

From `~/project-syncere-cs-2027/projects/december-capstone/picarx-simulator`
on the Pi, use the camera environment interpreter:

```bash
.camera-venv/bin/python hardware_check.py power
.camera-venv/bin/python hardware_check.py sensors --seconds 15
.camera-venv/bin/python hardware_check.py motors --wheels-raised
.camera-venv/bin/python hardware_check.py servos --wheels-raised
.camera-venv/bin/python hardware_check.py camera
.camera-venv/bin/python hardware_check.py speaker
```

Run sections one at a time with the car supported and all wheels clear. The
motor section pulses each rear motor both ways, then both together. The servo
section moves steering, camera pan and tilt through small angles and back to
center. Stop immediately if anything binds. Commands stop the drive motors on
exit, including interruptions. Initialization itself can center servos.

Observe and report actual motion, direction, centering and sound; a successful
Python call alone does not establish that a physical device works. During the
sensor test, compare ultrasonic readings against a flat target at measured
distances and move contrasting paper under EACH grayscale channel. Invalid
ultrasonic values such as -1/-2 fail the check. Pi power flags do not measure
the HAT battery charge; inspect its battery indicators and repeat power checks
after motor tests. The camera test saves a still image; use the live detection
viewer separately to test recognition. Stop other camera processes first.

Reports and the camera image are saved under `~/picarx-checks/` outside Git.
Road following still requires actual printed-road calibration and a slow
supervised floor test after the hardware checks.

Use this folder to reconnect the car at school without depending on the home
Wi-Fi network. This is instructor setup material, not a student answer key.

**Verified on this setup:** Raspberry Pi 4, Raspberry Pi OS Trixie, Windows,
official Raspberry Pi USB RNDIS driver. USB adapter appeared in Windows and the
Pi's SSH server responded at **10.12.194.1**. Motors, ultrasonic, grayscale,
and the Vilib camera preview were tested separately. The workbook's YOLO camera
detector and physical driving bridge still need on-Pi validation.

## Before leaving for class

- Bring the PiCar-X, charged battery, and the tested USB **data** cable.
- Keep a copy of this repository and these instructions on the laptop.
- Complete any package/model downloads beforehand; school internet may be restricted.
- Obtain the school's approved Wi-Fi SSID and login method from staff. Keep
  passwords, certificates, and student files outside Git.
- No driving programs should start automatically at boot. Keep wheels raised
  during setup, particularly after the earlier unexpected wheel movement.

## 1. Connect at school using USB

1. Power the car using its normal tested power arrangement.
2. Plug the data cable into the **USB-C port on the green Raspberry Pi board**,
   beside its micro-HDMI ports. The white Robot HAT's USB-C port charges the
   battery; it is not the USB data connection.
3. Connect the other end to the laptop and allow about a minute for networking.
4. Double-click **[connect-pi.cmd](connect-pi.cmd)** on Windows, or run in PowerShell:

```powershell
ssh louie@10.12.194.1
```

Enter the Pi password directly at the prompt. Typing it displays no characters.
On first use, SSH may ask you to verify the host key. An unexpected changed-key
warning needs investigation; do not delete known keys merely to hide it.

**No school Wi-Fi is required for this USB login.** The laptop should have a
`Raspberry Pi USB Remote NDIS Network Device` Ethernet adapter. In the default
USB shared mode the Pi is `10.12.194.1` and the laptop gets `10.12.194.2–14`.
Host Internet Connection Sharing can change the addressing; leave ICS unchanged
for this tested setup. We have not configured an automatic Pi Wi-Fi hotspot.

## 2. Join school Wi-Fi while keeping USB connected

The following commands run **inside the Pi SSH terminal**. First find networks:

```bash
nmcli device wifi list
```

For an approved network with a shared Wi-Fi password, replace the example SSID:

```bash
sudo nmcli --ask device wifi connect "SCHOOL-WIFI-NAME"
```

The password is requested interactively, rather than being written in a command
or this repository. NetworkManager saves the profile on the Pi and normally
reconnects when the network is available. The Pi cannot automatically copy the
laptop's Wi-Fi credentials.

Or, if this folder is already on the Pi, run its guided prompt:

```bash
cd ~/project-syncere-cs-2027/projects/december-capstone/picarx-simulator/classroom-setup
bash join-school-wifi.sh
```

Check connection and internet separately:

```bash
nmcli device status
ip -4 address show wlan0
curl -I --connect-timeout 10 --max-time 15 https://github.com
```

The Wi-Fi device should report `connected` and show an address. A successful
HTTPS response confirms access to that site; a redirect to a login page may be
a captive portal. School enterprise networks may require an account, certificate,
and IT-provided settings. Do not guess certificate settings or disable validation.
Ask for a robot/device network or an approved hotspot if needed.

**Keep SSH on USB at `10.12.194.1`.** School Wi-Fi can provide internet while USB
provides your local control connection. School client isolation may prevent
wireless SSH or camera viewing even when the Pi and laptop share the same SSID.
USB avoids that restriction without changing the school's network settings.

## 3. Get or refresh the project on the Pi

Do this after the Pi has internet. In its SSH terminal, if not cloned yet:

```bash
cd ~
git clone https://github.com/lhernandez-sudo/project-syncere-cs-2027.git
```

If already cloned:

```bash
cd ~/project-syncere-cs-2027
git pull --ff-only
```

`git pull` downloads updates from GitHub into this local project. It does not
refresh students' separate Google Drive notebook copies. If Git reports local
changes, preserve student work before resolving the conflict; do not reset it.

For an offline transfer of this connection kit, open PowerShell **at the laptop
repository root** and run:

```powershell
scp -r .\projects\december-capstone\picarx-simulator\classroom-setup louie@10.12.194.1:~/
```

Then the Pi can run `bash ~/classroom-setup/join-school-wifi.sh` and
`sudo python3 ~/classroom-setup/camera_preview.py` without downloading this repo.
The existing Vilib installation is still required for preview.

## 4. Show the camera

Run on the Pi from the repository root:

```bash
sudo python3 projects/december-capstone/picarx-simulator/classroom-setup/camera_preview.py
```

Open **http://10.12.194.1:9000/mjpg** in the laptop browser. Keep the SSH terminal
open; Ctrl+C stops the stream. Use `--flip` if the image is upside down.
This script does not initialize the car or command motors. Stop it before running
another camera program: two processes cannot own the camera simultaneously.

## 5. Transfer a student workbook

Use the [hardware workbook guide](../HARDWARE-WORKBOOK.md) for environment setup,
sensor-only preview, and a short supervised drive. Replace `louie.local` in its
copy command with the verified USB address:

```powershell
scp "$HOME\Downloads\my-driver.ipynb" louie@10.12.194.1:~/my-driver.ipynb
```

Keep completed notebooks out of Git. Colab runs on Google's computers; download
the student's completed copy and transfer it to the Pi after each edit.
Simulation scores are not physical-car scores. Custom-object detection and the
guided animation's detour do not automatically transfer to real hardware.

## Quick recovery

| Symptom | Check |
| --- | --- |
| No USB device | Correct Pi USB-C port; reconnect the tested data cable; check Pi power |
| Device appears as COM3 | Official Raspberry Pi RNDIS network driver must be installed; reconnect USB afterward |
| Network adapter exists, SSH fails | Wait one minute; inspect `Get-NetIPConfiguration` in PowerShell; default Pi USB address is `10.12.194.1` |
| Wi-Fi joins but wireless SSH fails | Keep using USB; school client isolation may block peer connections |
| Camera busy | Ctrl+C the existing camera stream before starting another |
| No cameras found | Shut down and disconnect power before checking both ribbon connectors |
| Wheel moves unexpectedly | Power off immediately; raise wheels and inspect connections before restarting |

For a new laptop only, install the driver from the official source below. For an
existing Pi not yet configured for USB, run over an already-working SSH/local
terminal connection:

```bash
sudo apt update
sudo apt install -y rpi-usb-gadget
sudo rpi-usb-gadget on
sudo reboot
```

Our Pi already has this enabled; repeating it is not a daily startup step.
After class, stop the running program with Ctrl+C and run `sudo poweroff` before
disconnecting power or removing the SD card.

## Official references

- [USB setup and Windows driver](https://www.raspberrypi.com/news/usb-gadget-mode-in-raspberry-pi-os-ssh-over-usb/)
- [USB gadget addressing and shared/client behavior](https://github.com/raspberrypi/rpi-usb-gadget)
- [Raspberry Pi Wi-Fi configuration](https://www.raspberrypi.com/documentation/computers/configuration.html)
- [SunFounder Robot HAT power FAQ](https://docs.sunfounder.com/projects/robot-hat/en/latest/faq.html)
