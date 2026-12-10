#!/usr/bin/env bash
# Run as louie, not sudo. Enables a stopped, preview-only listener at boot.
set -euo pipefail
cd "$(dirname "$0")/.."
project_dir="$(pwd)"
if [ "$(id -u)" = 0 ]; then echo 'Run as the normal Pi user, without sudo.'; exit 1; fi
sudo apt-get update
sudo apt-get install -y alsa-utils curl unzip
.camera-venv/bin/python -m pip install vosk==0.3.45
model_dir="$HOME/.local/share/sparky"
mkdir -p "$model_dir"
if [ ! -d "$model_dir/vosk-model-small-en-us-0.15" ]; then
    archive="$(mktemp)"
    trap 'rm -f "$archive"' EXIT
    curl --fail --location https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip -o "$archive"
    unzip -q "$archive" -d "$model_dir"
fi
sudo tee /etc/systemd/system/sparky.service >/dev/null <<EOF
[Unit]
Description=Project SYNCERE Sparky voice controller
After=sound.target
StartLimitIntervalSec=60
StartLimitBurst=3

[Service]
Type=simple
User=root
WorkingDirectory=$project_dir
Environment=PYTHONUNBUFFERED=1
ExecStart=$project_dir/.camera-venv/bin/python $project_dir/sparky.py --voice-model $model_dir/vosk-model-small-en-us-0.15 --calibration $HOME/picarx-traffic-calibration.json
Restart=on-failure
RestartSec=5
KillSignal=SIGTERM
KillMode=control-group
TimeoutStopSec=15

[Install]
WantedBy=multi-user.target
EOF
sudo systemctl daemon-reload
sudo systemctl enable --now sparky.service
echo 'Installed in PREVIEW mode: commands cannot drive motors.'
echo 'Read logs: sudo journalctl -u sparky -f'
