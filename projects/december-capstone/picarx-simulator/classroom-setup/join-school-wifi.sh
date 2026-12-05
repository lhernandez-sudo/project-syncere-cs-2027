#!/usr/bin/env bash
# Run ON THE PI from the USB SSH session, not in Windows PowerShell.
set -euo pipefail
if ! command -v nmcli >/dev/null; then
    echo 'NetworkManager (nmcli) is required. Use Raspberry Pi OS Trixie.' >&2
    exit 1
fi
echo 'Nearby Wi-Fi networks:'
nmcli device wifi list --rescan yes
echo
echo 'Use the school-approved device/guest SSID with a shared password.'
echo 'For school username/certificate login or a captive portal, ask IT for setup details.'
echo 'The password will be requested by NetworkManager; do not put it into Git.'
read -r -p 'School Wi-Fi name (SSID), or Enter to cancel: ' school_ssid
if [[ -z "$school_ssid" ]]; then
    echo 'Cancelled. USB access is unchanged.'
    exit 0
fi
sudo nmcli --ask device wifi connect "$school_ssid"
echo
nmcli device status
echo 'Keep using the USB address 10.12.194.1 while configuring Wi-Fi.'
echo 'A successful Wi-Fi connection does not guarantee internet or peer access.'
echo 'The saved Wi-Fi profile will normally reconnect when that network is available.'
