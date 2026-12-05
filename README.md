# Project Syncere — Computer Science 2027

## Open the PiCar-X live camera

Double-click [open-picarx-camera.bat](open-picarx-camera.bat) in the project root.
Enter the Pi's current IP address (ask the instructor), or press Enter to use
`192.168.1.227`. It opens the live detection feed in your default browser.
Your laptop must be able to reach the Pi on the same network, and the instructor
must have started the camera preview. This viewer does not move the car.

## Current capstone lab: your Python driver

[Open the guided driving lesson](projects/december-capstone/README.md#current-lesson-guided-picar-x-driving-lab)
for the student Colab notebook and teaching slides. The lab uses comment
checkpoints and a short visual driving course.

Class-opening icebreaker: [Snack City Shootout](activities/snack-city-royale/README.md)
is a three-minute automatic four-screen first-person shootout for the snack
teams, with randomized winners, food-themed guns, and 18 printable tickets.
Run one Python file. The earlier
[Snackdown Derby](activities/snackdown-derby/README.md) remains available too.

## Students: start Week 6

### [OPEN THE WEEK 6 CODE AND CONSEQUENCES GUIDE](week-06-dictionaries-classes-review/README.md)

No local Python setup is required. Open the notebooks directly in Google Colab:

1. [Icebreaker: Secret Identity Generator](https://colab.research.google.com/github/lhernandez-sudo/project-syncere-cs-2027/blob/main/week-06-dictionaries-classes-review/exercises/00-icebreaker-secret-identity.ipynb)
2. [Beginner Programming: Dictionary Arcade](https://colab.research.google.com/github/lhernandez-sudo/project-syncere-cs-2027/blob/main/week-06-dictionaries-classes-review/exercises/01-dictionary-arcade.ipynb)
3. [Notebook 2: Friendly Character Classes](https://colab.research.google.com/github/lhernandez-sudo/project-syncere-cs-2027/blob/main/week-06-dictionaries-classes-review/exercises/02-friendly-character-classes.ipynb)
4. [Group Investigation: What Happens Behind the Screen?](https://colab.research.google.com/github/lhernandez-sudo/project-syncere-cs-2027/blob/main/week-06-dictionaries-classes-review/exercises/04-tech-controversy-investigation.ipynb)

In Colab, choose **File → Save a copy in Drive** before editing.

Python and computer science lessons, exercises, projects, and resources for the Project Syncere 2027 cohort.

## Course roadmap

The course meets on Saturdays for four hours, including two breaks. New lesson folders will be released as the course progresses. The year centers on three major projects, with smaller programs serving as practice rather than additional high-stakes assignments.

| Course arc | Focus | Major project |
| --- | --- | --- |
| Python foundations | Core Python, problem solving, debugging, testing, and Git | December capstone |
| Data applications | Modules, SQLite, APIs, JSON, collaboration, and code review | Team data application |
| AI applications | AI literacy, model APIs, evaluation, safeguards, and product development | Final AI capstone |

See the [complete curriculum roadmap](curriculum-roadmap.md), the [Saturday schedule](shared/saturday-schedule.md), and the current [Week 6 Code and Consequences guide](week-06-dictionaries-classes-review/README.md).

The roadmap intentionally leaves approximately one out of every four Saturdays flexible for review, cancellations, setup problems, and additional project time. The data-application arc includes a complete [database foundations lesson](lessons/database-foundations/README.md).

## Getting started

1. On a Windows computer, follow the [Day 1 PowerShell setup guide](setup/README.md).
2. Read the [syllabus](syllabus.md).
3. Open the folder for the current week.
4. Pull the latest changes before each class:

   ```bash
   git pull
   ```

## Repository layout

```text
setup/                      Installation and GitHub instructions
shared/                     Resources used throughout the course
projects/                   Capstone briefs and project expectations
week-01-python-basics/      Weekly lesson, examples, exercises, and assignment
week-02-input-ai-workflow/  AI-assisted app building and peer feedback
week-03-programming-foundations/  Data, decisions, loops, and functions
week-04-foundations-cloud/         Foundations review and cloud computing
week-05-halloween-loop-quest/      Interactive Halloween Python review game
week-06-dictionaries-classes-review/  Beginner programming and technology awareness
```

Course materials live in this repository. Student submissions should be completed in the repository provided for each assignment.
