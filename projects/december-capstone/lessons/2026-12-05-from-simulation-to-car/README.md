# December 5: from simulation to the real car

Saturday, December 5, 2026, 9:00 AM–1:00 PM. This continues the existing
PiCar-X checkpoint workbook and prepares students to explain their capstone at
the showcase. Students work individually and take supervised turns with one car.
All students completed and submitted a controller last week. Use those submitted
models as the baseline. Do not assign the starter checkpoints again. The first
15 minutes are arrival time. Preserve both ten-minute breaks.

One supplied student notebook has been inspected and its decision cell extracted
unchanged outside Git. It passes six of seven single-step baseline cases but
needs an unknown-input stop rule. Both loop helpers in that particular copy
remain placeholders. Review each submission individually rather than assuming
that submission means all checks passed. Do not publish student code or names.

[Open the teaching slides](../../slides/picarx-from-simulation-to-car.pptx).

## Opening idea

> Tell me and I forget. Teach me and I remember. Involve me and I learn.

Often attributed to Benjamin Franklin; attribution unverified. The
[Franklin Institute](https://fi.edu/en/science-and-education/benjamin-franklin/7-things-benjamin-franklin-never-said)
reports no evidence that Franklin said this. Keep that qualification on the quote
slide rather than presenting the attribution as established.

Connect it to today's work: students predict an action, run their own decision
function, compare observations with predictions, then improve one rule.

## Learning objectives

By the end, each student can:

- Trace one call to `control_step(car, memory)` using real sensor inputs.
- Explain why a function runs repeatedly and why `return` ends the current call.
- Test both sides of the 25 cm threshold, including exactly 25 and invalid -1.
- Run and explain their own `for` and terminating `while` helper functions.
- Show a supervised hardware observation or sensor preview and record its result.
- Explain one difference between a guided simulation and a physical car.

## Agenda

| Time | Activity | Evidence |
| --- | --- | --- |
| 9:00–9:15 | Arrival, sign in, open saved Colab copy | Own notebook open |
| 9:15–9:23 | Quote and individual icebreaker: ridiculous robot requests | One prediction per student |
| 9:23–9:40 | Beginner review with a complete worked trace | Annotated sensor/action trace |
| 9:40–9:55 | Instructor sensor demo and guided practice before independent work | Prediction compared with measurement |
| 9:55–10:25 | Prepare submitted controller and predict hardware test results | Baseline saved and hardware test plan ready |
| 10:25–10:35 | Break 1 | Car powered down or stopped and secured |
| 10:35–11:20 | Hardware appointments 1–9; independent lab continues | Test record, five minutes each |
| 11:20–11:30 | Break 2 | Pause all hardware testing |
| 11:30–12:15 | Hardware appointments 10–18; independent lab continues | Test record, five minutes each |
| 12:15–12:30 | Recovery appointments or fix one issue from testing | Before/after evidence |
| 12:30–12:45 | Individual 60-second presentation rehearsal with a nearby reviewer | Specific feedback |
| 12:45–1:00 | Save, submit, exit ticket, safe shutdown | Notebook and test record |

Appointments are individual, not teams. A five-minute slot includes transfer,
prediction, preview, a brief supervised test if ready, and reset. The 15-minute
recovery block protects students from transfer or equipment delays. Publish a
numbered queue without putting student names in this repository.

## Icebreaker: ridiculous robot requests

No teams, score, or forced performance. Show each request, allow 20 seconds of
individual thinking, then invite a few voluntary explanations:

1. A car sees a giant sneaker 10 cm ahead. Its owner says “but the drip is worth it.”
   What should it do? Which input matters most?
2. A stop sign wears a tiny fake mustache. Does the sign become a new kind of object?
   Distinguish what the camera might report from what the car should do.
3. A distance sensor says -1. Has the car discovered negative space, or should we
   stop and investigate? Why does invalid input need a rule?

Use the humor to introduce a concrete engineering question. Do not expect a
beginner to know an unfamiliar function before explaining it.

## Vocabulary and concept review

| Term | Meaning in this project | Why engineers use it |
| --- | --- | --- |
| Variable | A name holding this moment's camera word or distance | Keep inputs readable and reusable |
| String | A word such as `"human"` | Describe a recognized category |
| Number | Distance in centimeters | Compare a measurement with a limit |
| Comparison | `distance < 25` produces True or False | Turn a requirement into a decision |
| `if` | Run a rule when its condition is True | Handle different situations |
| Function | A named piece of code with a job | Test and reuse decisions |
| `return` | End this function call now | Prevent later movement code from overriding a stop |
| List | Several test readings or hazard words | Keep related cases together |
| `for` | Visit each item in a list | Check all listed cases |
| `while` | Repeat while a condition stays True | Continue a task until its condition changes |

Do not add classes, dictionaries, waypoint mathematics, or new packages for
students to learn. `car` supplies methods, and `memory` may remain unused.

## Worked example and guided practice

Use a grayscale printout or projected text before running hardware. This small
example handles a battery reading, so it does not give away the full driver:

```python
def battery_message(percent):
    if percent < 20:
        return "charge"
    return "ready"
```

Trace `percent = 12` aloud: store input, compare, choose the branch, return a
result. Trace 20 next. Students then predict 19 and 21 and change the threshold
to 30. Explain that a boundary is an exact point where behavior changes.

Next show two separate moments in the car: `("human", 80)` then `("clear", 80)`.
Read the student's function from top to bottom each time. The runner calls it
again with fresh readings. `return` does not shut down the whole program.
The existing runner owns the repeat loop; students must not add an endless loop
inside `control_step`.

Before loop practice, walk through `for item in ["red", "blue"]: print(item)`
and a `while attempts_left > 0` countdown that subtracts one per iteration.
Have students predict the next value before executing. Relate the `for` loop
to all items in a list and the `while` loop to a changing condition.

## Test the completed model

Continue the [existing student workbook](../../picarx-simulator/picarx-camera-decisions.ipynb)
in [Colab](https://colab.research.google.com/github/lhernandez-sudo/project-syncere-cs-2027/blob/main/projects/december-capstone/picarx-simulator/picarx-camera-decisions.ipynb).
Use the completed submission or saved Drive copy. Preserve the submitted baseline
before making revisions. The GitHub notebook is only a recovery starter. A repository `git pull` refreshes local lesson files,
not a separate Drive copy. The existing notebook contains unfinished checkpoints,
not a committed answer key.

Keep the completed student function as the decision layer. The hardware adapter
supplies real sensor values and translates the same method calls into SunFounder
hardware actions. Students predict the following cases using their existing
code, then compare those predictions with observations. Do not redo completed
checkpoints. Run DEBUG again after an actual revision:

| Camera | Distance | Required behavior |
| --- | ---: | --- |
| clear | 80 | Forward with straight wheels |
| human | 80 | Stop |
| stop sign | 80 | Stop |
| clear | 24 | Stop |
| clear | 25 | Forward with straight wheels |
| clear | -1 | Stop and investigate invalid reading |
| unknown | 80 | Stop |

These are behavior requirements, not a solution implementation. The original
notebook's `distance < 25` rule already catches -1, but students should explain
why it represents a fault rather than a nearby object. The optional
[test record](test-record.md) supplies the extra invalid-reading case.

For checkpoint 8, check both stop-hazard words, clear, and a personal-object
word. A `return False` inside the first unsuccessful iteration skips later items.
For checkpoint 9, check starts 3, 1, and 0. Students must change the loop variable
so the loop ends. The countdown creates display values, not elapsed seconds.

## Extract the submitted decision layer

Use `export_workbook.py` from the simulator folder to extract only the student
cell, including its helpers and settings. It does not copy the mock setup or
HTML replay into the driving program. Keep the exported file and original
submission outside Git. Run `--check` before any real drive. The hardware
runner inherits the installed SunFounder class and supplies real observations
to the same `control_step` function. See the hardware workbook guide below.

## Supervised hardware turn

Prepare before arrival using the [classroom setup kit](../../picarx-simulator/classroom-setup/README.md)
and [hardware workbook guide](../../picarx-simulator/HARDWARE-WORKBOOK.md).
Use USB SSH at `louie@10.12.194.1`; school Wi-Fi only supplies internet.

1. Student shows the passed checks, names their next test, and predicts the result.
2. Instructor extracts the student cell from the submitted `.ipynb` using the
   hardware runner and transfers the completed file to the Pi over USB. Keep
   student files outside Git, using a local appointment number if necessary.
3. Instructor previews their function with real camera and distance inputs using
   `run_workbook.py`. Record both the student's requested action and the runner's
   permitted action. The independent interlock does not prove student correctness.
4. If preview is sound and the instructor has validated detection, begin with
   raised wheels, then allow one five-second floor trial in a clear marked area.
   Instructor controls launching and the power switch. Keep the cable clear and
   allow only short movement with slack; never let the tether pull the laptop.
5. Student records the observation, explains any difference, and identifies one fix.

Stop camera preview before the YOLO runner. They cannot share the camera.
The runner stops between short motor pulses, caps speed, and stops on ordinary
errors. A camera failure is an equipment problem to fix, not a reason to bypass
the input. There is no automatic driving program at boot.

### Equipment fallback

Before class, verify actual YOLO human/stop-sign detections and performance on
the Pi. The working Vilib video stream alone does not establish those detections.
If setup or detection is unreliable, use appointments for live ultrasonic and
grayscale observations plus software preview in the notebook. Do not claim the
student controller drove the physical car if it only ran in simulation. Everyone
still records a prediction, observation, and revision and gets a hardware turn.

In the real trial, a stop sign stays visible until removed for this beginner
demonstration. The workbook does not implement timed departure. A real box will
not move itself out of the way, and the animation's guided detour is not physical
navigation. Custom object labels remain simulation-only until a matching
detector and maneuver have been implemented and tested.

## While waiting for the car

- Preserve the submitted baseline and design one additional test.
- Trace the completed for/while helpers and explain termination.
- Put meaningful names and short comments in the existing function.
- Record an edge case in the test record and show what changed after a fix.
- Prepare a 60-second explanation using the presentation prompts below.

## Review, presentation, and submission

At 12:30, rehearse with a nearby student without changing into project teams.
Each listener asks what the input was and what evidence supports the claim.
Use this sequence: problem and user, one rule, one test result, one improvement,
one limitation. Do not announce a showcase date that has not been confirmed.

Submit the completed notebook, a [test record](test-record.md), and a short
reflection. Functionality and testing outweigh style. Use this lesson's feedback
checklist without silently changing the existing official capstone rubric:

- Behavior: stops for known hazards, handles boundary and invalid readings,
  resumes when the road clears, and passes appropriate notebook checks.
- Explanation: traces a real input through the function and explains a loop.
- Organization: readable names, appropriate helpers, and useful comments.
- Evidence: prediction, actual result, one revision, and an honest limitation.

Exit ticket: What does `return` stop? What keeps your `while` loop from running
forever? What did the physical input teach you that the animation did not?

Optional extension: tune one threshold using repeated measurements and explain
the trade-off. Keep a human supervisor and the hardware interlocks. Do not make
new object recognition or autonomous obstacle detours required for completion.
