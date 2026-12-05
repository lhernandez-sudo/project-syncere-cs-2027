@echo off
setlocal
set "PICAR_TARGET=10.12.194.1"
if not "%~1"=="" set "PICAR_TARGET=%~1"
echo Connecting to louie@%PICAR_TARGET% ...
echo Enter the Pi password when prompted. It will not appear while typing.
ssh "louie@%PICAR_TARGET%"
if errorlevel 1 (
    echo.
    echo Connection failed. Check the USB cable and Raspberry Pi USB network adapter.
    echo See README.md in this folder for recovery steps.
    pause
)
