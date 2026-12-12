# Sparky showcase quick start

## Before students present

1. Power on Sparky with a charged car battery; connect the laptop to the same network.
2. Put the car on the floor. Keep the roadside sign at the calibrated height and lateral position. Startup camera tilt is 25 degrees.
3. Open `open-picarx-camera.bat` at the repository root on the laptop. Press Enter for `louie.local`, or enter the Pi's IP address.
4. Check the camera page: fresh image, correct sign box, voice ready, and motors stopped. Stand beside the course, outside the forward view.
5. Run one supervised approach before visitors arrive. Confirm the physical stop position and three-second hold. Keep the power switch accessible.

## During the demonstration

- Say **Sparky, free** for obstacle navigation without printed-road calibration.
- Say **Stop** to halt immediately. Voice recognition can miss speech; the physical power switch remains the fallback.
- Each run ends after **30 seconds**. Issue a new course command for another run.
- You can say **Sparky**, pause briefly, then **free course** within four seconds.
- The head pauses the wheels for side checks; it faces forward during movement. Partial detected signs count.
- Show the live countdown and Recent controller log to explain what the program decided. Motor values are commands, not measured speed.
- Use **Sparky, guided** only with a successfully calibrated printed road.

## If something stops

Read the camera page's current reason first. A person hold, lost sign, invalid sonar, stale image or expired run are different conditions. Do not keep restarting the service to bypass an unresolved stop.

On the Pi, restart the idle listener and read its full logs:

```bash
sudo systemctl restart sparky
sudo journalctl -u sparky -n 30 --no-pager
```

If the service hit its restart limit:

```bash
sudo systemctl reset-failed sparky
sudo systemctl start sparky
```

Keep the verified camera angle and calibration files unchanged for the showcase. Moving the sign, camera or reference geometry can change the stopping position.

## Afterward

```bash
sudo systemctl stop sparky
sudo poweroff
```

Wait for shutdown before disconnecting power. Photos, models and calibration files stay private on the Pi; they are not student repository artifacts.
