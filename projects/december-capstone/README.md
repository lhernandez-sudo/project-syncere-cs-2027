# December Capstone

Build a useful Python program that addresses a clearly defined problem for a real or realistic user.

## Physical PiCar-X classroom setup

Use the [classroom connection kit](picarx-simulator/classroom-setup/README.md)
for the tested USB SSH connection, joining school Wi-Fi, camera preview, and
transferring a student workbook. USB access works independently of school Wi-Fi.

## Current lesson: guided PiCar-X driving lab

**December 5 continuation:** [From simulation to the real car](lessons/2026-12-05-from-simulation-to-car/README.md)
runs 9:00 AM–1:00 PM with individual notebook work, beginner review, and 18
supervised hardware appointments. It reuses the existing Colab workbook and
includes a test record and showcase rehearsal.

The three-hour lab uses a beginner notebook with one student code cell,
nine comment checkpoints, and a debug cell with an animated replay. Students
write sensor decisions, personalize an obstacle, and practice both loop types.
The lesson assumes 10:00 AM–1:00 PM, with 15 minutes for arrival and two breaks.

- [Teaching slides](slides/picarx-guided-driving-lab-student.pptx)
- [Student notebook in Colab](https://colab.research.google.com/github/lhernandez-sudo/project-syncere-cs-2027/blob/main/projects/december-capstone/picarx-simulator/picarx-camera-decisions.ipynb)

The student link opens the comment-checkpoint starter, with unfinished functions
and no saved solution outputs. Choose **File > Save a copy in Drive**. Run Setup,
then edit and run the student code cell before running the debug cell below it.

Use the guided lesson for the current class. The advanced full-course project
below remains available for future extension.

## Current capstone option: Virtual PiCar-X

The recommended three-class capstone is the [Virtual PiCar-X Navigation
Capstone](picarx-simulator/README.md). Students build a self-navigation
controller against a simulated version of the PiCar-X Python interface, test it
on visible and unseen courses, and present evidence of reliability at the
showcase. This replaces the physical-car requirement while preserving hardware-
relevant Python, sensors, testing, and engineering decision-making.

## Schedule

### Saturday 1 - Plan

- Identify the user and problem.
- Research requirements and existing approaches.
- Define inputs, processing, and outputs.
- Write pseudocode or create a flowchart.
- Break the project into GitHub issues.

### Saturday 2 - Build and test

- Implement the smallest working version.
- Validate user input and handle common errors.
- Test important behavior.
- Ask a classmate to use the program and record feedback.

### Saturday 3 - Improve and present

- Resolve important bugs and usability problems.
- Improve the README and code comments.
- Rehearse a short demonstration.
- Present the program and reflect on the process.

## Required evidence

- A working Python program
- A README explaining the user, problem, setup, and usage
- Pseudocode or a flowchart
- Meaningful tests
- A Git history showing progress over time
- A short live demonstration
- An individual reflection

## Suggested projects

- Personal budget assistant
- Study planner
- Volunteer-hours tracker
- Community-resource directory
- Text-based educational game
- Survey or school-data analyzer

## Rubric

| Category | Weight | Evidence |
| --- | ---: | --- |
| Problem and user | 15% | The need and intended user are specific and credible. |
| Program behavior | 25% | The required features work and errors are handled appropriately. |
| Code quality | 15% | The code is readable, organized, and uses functions effectively. |
| Testing and improvement | 15% | Tests and peer feedback lead to documented revisions. |
| GitHub and documentation | 15% | Commits show progress and the README supports a new user. |
| Demonstration and reflection | 15% | The student explains the product, decisions, challenges, and next steps. |
