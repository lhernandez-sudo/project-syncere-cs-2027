# Build the first PiCar-X test track

Start with a shared classroom testing area and individual programs. This does
not turn student projects into teams. Each student proposes a sketch and keeps
their own predictions, controller, and presentation.

## First layout: move on clear, stop before a box

Suggested starting footprint: about **2 m long and 0.6 m wide**, adjusted to the
room, measured speed, and available USB cable slack. Keep extra space beyond the
lane and keep the laptop outside it. These dimensions are a proposed classroom
layout, not a guarantee of stopping performance.

```text
                straight test lane
      START                                  BOX
        |                                      |
        |   car facing forward                 |
        |        >>>                           |
        |                                      |
      repeatable start             measure sensor-to-box gap
```

1. Mark the sides of a straight lane with removable tape.
2. Mark a repeatable starting position and direction.
3. Place one stable cardboard box in the sensor's path.
4. Measure the starting distance from the ultrasonic sensor's front to the box.
5. With the car stopped, check the measured reading against a ruler/tape measure.
6. Run sensor preview, then a brief supervised drive only when hardware is ready.
7. Record the stopped gap, requested action, permitted action, and any mismatch.

Tape is a reference for people. The car will not automatically stop at a tape
mark or follow a curve. Grayscale readings require calibrated thresholds and
steering logic before they can control line following.

## Materials and individual contributions

Use removable tape, a measuring tape/ruler, paper labels, a marker, and a
cardboard box already available in class. Test tape on the floor with staff
permission. Keep loose objects and cables out of the lane.

Students can choose a contribution: sketch, measure, tape, label, place the box,
or record the agreed dimensions. Limit the number of students working at the
physical lane at once. Others begin their individual showcase slides.

## Keep comparisons fair

Record the start position, box position, speed cap, lighting, and controller
version. Reset those positions between runs. Compare the student's baseline
with their own revision rather than rewarding speed or inventing physical scores.
The 25 cm condition is a program threshold, not a promise that a moving car will
stop at exactly 25 cm. Measure actual behavior.

## Extensions, only after the first test works

| Feature | What must work first |
| --- | --- |
| Printed stop sign | Real camera detection and a validated stop rule; test separately |
| Person detection | Stationary car with wheels raised, person outside any driving lane |
| Dark tape line or curve | Calibrated grayscale readings and tested steering logic |
| Personal object or fork | Recognition and physical navigation; naming an object is insufficient |

Keep a real box stationary until a person deliberately moves it after the car
has stopped. In the beginner sign demonstration, remove the sign to resume;
the submitted rule does not automatically implement timed departure. No student
should act as a moving obstacle in a driving path.

## If the car cannot connect

Build and measure the lane, photograph or sketch it, and prepare a test protocol.
Use the completed Colab model for simulation evidence. Label results accordingly
and leave the physical rows as **Not tested yet**. Use the
[USB setup guide](../../picarx-simulator/classroom-setup/README.md) to recover
the physical connection separately. Do not claim a hardware run from a replay.

## My track proposal

- The behavior I want to test:
- My sketch, including start and box positions:
- The input my controller will use:
- What I predict:
- What I will keep the same between runs:
- The actual result and measured gap:
- What I would change next:
