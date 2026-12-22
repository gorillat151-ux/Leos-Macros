@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0BuildShortcut.ps1"
if errorlevel 1 (
    echo Shortcut build failed.
) else (
    echo Desktop shortcut ready.
)
pause
endlocal
