# December 5: build the track and prepare the showcase

Saturday, December 5, 2026, 9:00 AM–1:00 PM. This continues the existing
PiCar-X checkpoint workbook and prepares students to explain their capstone at
the showcase. Students work individually and take supervised turns with one car.
Open with a twenty-minute review of the simulation, functions and loops.
Protect forty-five uninterrupted minutes for every student's family showcase
slides. Track setup and individual testing follow the first break.
All students completed and submitted a controller last week. Use those submitted
models as the baseline. Do not assign the starter checkpoints again. The first
15 minutes are arrival time. Preserve both ten-minute breaks.

One supplied student notebook has been inspected and its decision cell extracted
unchanged outside Git. It passes six of seven single-step baseline cases but
needs an unknown-input stop rule. Both loop helpers in that particular copy
remain placeholders. Review each submission individually rather than assuming
that submission means all checks passed. Do not publish student code or names.

- [Updated teaching slides](../../slides/picarx-track-and-showcase-v5.pptx)
- [Family showcase starter](../../showcase/picarx-family-showcase-starter.pptx)
- [Showcase instructions](../../showcase/README.md)
- [Track-building brief](track-plan.md)
- [Individual test record](test-record.md)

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

- Propose a track feature that matches a working sensor and controller rule.
- Predict one action from their submitted `control_step(car, memory)` function.
- Record a test result and distinguish simulation from physical observations.
- Explain an improvement and a limitation using their own showcase slides.

## Agenda

| Time | Activity | Evidence |
| --- | --- | --- |
| 9:00–9:15 | Arrival, open submitted model and presentation starter | Own files open |
| 9:15–9:20 | Opening quote, goals and schedule | Today's purpose understood |
| 9:20–9:40 | Review from slide 5: inputs, conditions, functions, for/while loops and runner | Predicted outputs and a traced controller call |
| 9:40–10:25 | Protected 45-minute family slide-writing block for everyone | All eight slides have a personal first draft |
| 10:25–10:35 | Break 1 | Car powered down or stopped and secured |
| 10:35–10:45 | PiCar-X Pit Stop Quiz | Eight questions with explanations |
| 10:45–10:55 | Plan and set up the prepared straight lane and box | Shared layout and measured positions |
| 10:55–11:20 | Hardware appointments 1–5; improve slides while waiting | Test record and a learning/challenge story |
| 11:20–11:30 | Break 2 | Pause all hardware testing |
| 11:30–12:35 | Hardware appointments 6–18; update results after each student's turn | Slide 7 has a supported result and test type |
| 12:35–12:40 | Finish the family showcase draft and check claims | All eight slides personalized, no unsupported claims |
| 12:40–12:55 | Individual two-minute family-audience rehearsal with a nearby listener | Feedback about the project, learning and evidence |
| 12:55–1:00 | Save, submit, exit ticket, safe shutdown | Model, track/test record, presentation draft |

Appointments are individual, not teams. A five-minute slot includes transfer,
prediction, preview, a brief supervised test if ready, and reset. Five slots fit
the first 25-minute block and thirteen fit the second 65-minute block. Prepare
materials and files beforehand. There is no separate hardware recovery block;
use a static observation or simulation evidence if equipment is unavailable.
Publish a numbered queue without putting student names in this repository.

## Build the track and start the showcase slides

### 9:40–10:25: everyone drafts their family presentation

This is protected writing time, not an optional activity for students waiting
for the car. Pause track construction during this block. Every student opens
the [family showcase starter](../../showcase/picarx-family-showcase-starter.pptx)
and saves their own copy in PowerPoint or Google Slides.

Spend the first five minutes saving copies and modeling how to turn one experience into a plain
sentence for a parent. For example, “I used a distance reading to decide what
action the car should take.” Students should substitute what they actually did.
They are describing their learning, not teaching a Python lesson.

Use this 45-minute sequence:

| Time | Slide-writing task |
| --- | --- |
| 9:40–9:45 | Open/save a personal copy and model a plain-language explanation |
| 9:45–10:00 | Draft slides 1–4: project, role, learning and one decision |
| 10:00–10:10 | Draft slides 5 and 7 using simulation evidence and a planned track sketch |
| 10:10–10:20 | Draft slides 6 and 8: challenge, growth, pride and next step |
| 10:20–10:25 | Check all eight slides, label planned tests and save |

By 10:25, each student should have:

- Slide 1: their name and project title.
- Slide 2: what the project asked them to do and their own role.
- Slide 3: something they could do before and something they learned through the capstone.
- Slide 4: one real rule described as what the car noticed, what their code checked, and what it requested.
- Slide 5: simulation evidence and an initial track sketch labeled planned where appropriate.
- Slide 6: a genuine challenge from this or last week's work.
- Slide 7: one existing result, with physical tests still marked **Not tested yet**.
- Slide 8: one thing they are proud of, a limitation and one next step.

Instructor check: ask to see slide 3 and hear one sentence from slide 4. Help
students replace terms a parent may not know. A short code excerpt is optional.
Keep completed student presentations in personal Drive/submission folders.

### 10:35–10:45: Pit Stop Quiz

Open the [offline quiz](../../activities/pit-stop-quiz/index.html). Use the projector or individual browser copies. Scores stay in each browser; there is no shared leaderboard or required team. Allow time to explain each answer.

### 10:45–10:55: plan and set up the track

Prepare tape lengths, labels, a box and measuring tools before class. The
first setup is deliberately small so it can fit in ten minutes after the break.

Use the [track brief](track-plan.md) to propose individual sketches and select a
shared first layout. Start with one straight lane and a box, with repeatable
start and box positions. About 2 m by 0.6 m is a suggested footprint, adjusted
to room size, measured speed, and USB cable slack. Keep the laptop out of the
lane. Tape marks reference positions for people; it does not automatically
trigger stopping or line following.

Guided practice: with the car stopped, measure the sensor-to-box gap manually
and compare it with the ultrasonic reading. Students predict how moving the box
changes that input and identify the existing rule that should respond.

Students can contribute individually by sketching, measuring, taping, labeling,
placing the box, or recording dimensions. Limit the number at the physical build
area. Others continue their own presentation. Keep the car stopped during building.
The shared track does not create project teams.
At this point everyone has already started their slides. Students away from the
build area continue slides 5–8; contributors capture the agreed track layout
for slide 5 when they finish their task.

Use the [parent-facing showcase starter](../../showcase/picarx-family-showcase-starter.pptx) in
PowerPoint or upload a personal copy to Google Slides. Replace prompts with the
project goal, one decision in plain language with an optional short code excerpt,
a track sketch, results, one improvement and one limitation. Leave results as
**Not tested yet** until a test has occurred. Keep simulation and hardware
results separate and keep completed student copies outside Git.
The eight-slide file helps students tell parents what they built, learned,
tested and improved. Connect beginner concepts to their actual experience in
plain language rather than teaching definitions or presenting coding exercises.
Keep the family presentation focused on students' learning, while the opening
twenty-minute review supports their technical understanding.

The first track tests clear movement and stopping before a box. Validate camera
detection before separate sign tests. Observe a person only while the car is
stationary with wheels raised and outside the driving lane. Curves, forks and
custom objects require detection/steering logic that is not supplied merely by
placing tape or naming an object. Measure actual stopping behavior: the 25 cm
condition is a code threshold, not a guaranteed physical stop gap.

## Twenty-minute simulation review, beginning on slide 5

Use a prediction, a slow trace, then a changed input. Let students think silently
before inviting an explanation. No teams or participation game is required.
Review their completed work without assigning the old notebook again.

| Time | Topic | Check for understanding |
| --- | --- | --- |
| 9:20–9:23 | Variables and sensor inputs | Identify the camera text and numeric distance; predict print output |
| 9:23–9:26 | Conditions and boundaries | Trace 24, exactly 25, and the invalid reading -1 |
| 9:26–9:30 | Functions, parameters, arguments and return | Identify definition/call and explain what return ends |
| 9:30–9:33 | Lists and for loops | Trace the ordered readings 80, 24, 25 |
| 9:33–9:37 | While loops and termination | Trace 3, 2, 1 and name the update that makes the loop finish |
| 9:37–9:40 | The runner and repeated controller calls | Trace clear, human, clear with fresh inputs on each call |

Slide 10 introduces abstraction: `car.stop()` uses a library interface to control the physical motors while hiding low-level details. Include it within the twenty-minute review.

The slides contain the short examples and questions. Speaker notes contain the
expected output and common mistakes. The optional runnable companion is
[review_examples.py](review_examples.py). From the repository root:

```bash
python projects/december-capstone/lessons/2026-12-05-from-simulation-to-car/review_examples.py
```

It only prints examples and initializes no hardware. A returned word such as
`"stop"` is a value, not a motor command. `return` ends one function call; the
runner can call `control_step` again. Do not add an endless loop inside that
function. Discuss a while loop with no update but do not run that broken version.
The existing countdown displays numbers, not elapsed seconds. No `range()` or
`None` knowledge is needed for this review.

## Optional reference: vocabulary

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

## Optional reference: worked example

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
The USB connection most recently failed to appear in Windows. Confirm recovery
before attempting movement. Track construction and the presentation can proceed
while connection troubleshooting remains separate.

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

The default task is the student's own family showcase presentation:

- Slide 5: add a simulation screenshot and a track sketch/photo; label what was tested versus planned.
- Slide 6: describe one genuine challenge, what they tried, and what they learned. Last week's debugging is valid evidence.
- Slide 7: record an existing simulation result while a physical test remains **Not tested yet**.
- Slide 8: explain growth, pride, a limitation and a realistic next step.

Immediately after each car appointment, spend about five minutes updating slides
5 and 7 with the actual observation. If a test prompted a change, update slide 6.
Read the result aloud in everyday language. Distinguish simulation, sensor
preview and physical driving, and keep the original submitted controller.
Students who finish early may design one additional test or improve wording and
visuals. Hardware preparation should not consume the whole class's writing time.

## Review, presentation, and submission

### 12:35–12:40: finish the presentation draft

Everyone checks that all eight slides use their own words, prompts have been
replaced, and at least one useful image/diagram and one specific result appear.
Leave unfinished tests explicitly labeled. Put longer speaking reminders in the
notes. The final student adds their observation during this block.
Use **planned** or **not tested yet** when hardware was unavailable.

### 12:40–12:55: rehearse for parents

Rehearse individually with a nearby listener without creating project teams.
Allow about two minutes per presentation, then switch. The listener acts as a
family member with no programming background and answers:

1. What did this student build or work on?
2. What new skill or understanding did they gain?
3. What did their test actually show?

If an answer is unclear, the presenter changes one sentence or visual. Keep
technical definitions out of the presentation unless needed to explain a real
experience. Do not announce an unconfirmed showcase date or final speaking time.

### 12:55–1:00: save and submit

Submit the presentation draft, completed model, a [test record](test-record.md), and a short
reflection. Functionality and testing outweigh style. Use this lesson's feedback
checklist without silently changing the existing official capstone rubric:

- Behavior: stops for known hazards, handles boundary and invalid readings,
  resumes when the road clears, and passes appropriate notebook checks.
- Explanation: traces a real input through the function and explains a loop.
- Organization: readable names, appropriate helpers, and useful comments.
- Evidence: prediction, actual result, one revision, and an honest limitation.
- Communication: a parent can understand the student's role, learning and evidence without reading the whole program.

Exit ticket: What does `return` stop? What keeps your `while` loop from running
forever? What did the physical input teach you that the animation did not?

Optional extension: tune one threshold using repeated measurements and explain
the trade-off. Keep a human supervisor and the hardware interlocks. Do not make
new object recognition or autonomous obstacle detours required for completion.
