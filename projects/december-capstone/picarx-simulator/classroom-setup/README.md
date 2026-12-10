# PiCar-X classroom connection kit

## Hardware checks before the road demo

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
