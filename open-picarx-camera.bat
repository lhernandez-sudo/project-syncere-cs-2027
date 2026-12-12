@echo off
setlocal
title PiCar-X Live Camera
echo PiCar-X live detection feed
echo.
echo Connect your laptop to the same Wi-Fi as the Pi.
echo The feed starts automatically with the Sparky service on the Pi.
echo.
set "PICAR_CAMERA_HOST=louie.local"
set /p "PICAR_CAMERA_HOST=Pi IP address or hostname [louie.local]: "
powershell.exe -NoProfile -Command "$target = $env:PICAR_CAMERA_HOST.Trim(); if ($target -notmatch '^[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$') { Write-Host 'Enter only the IP address or hostname, without http:// or a port.'; exit 1 }; $url = 'http://' + $target + ':9001/'; Write-Host ('Opening ' + $url); Start-Process -FilePath $url"
if errorlevel 1 (
    echo Could not open the feed. Run this file again and check the Pi address.
    pause
    exit /b 1
)
echo.
echo If the page cannot connect, check the Pi address with your instructor.
echo School Wi-Fi may block connections between devices.
echo This opens the viewer only. It does not move the car. Sparky may already be driving.
pause
