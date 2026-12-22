$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
try {
    if (-not (Test-Path '.venv\Scripts\python.exe')) {
        py -3 -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw 'Python-Umgebung konnte nicht erstellt werden.' }
    }
    & '.\.venv\Scripts\python.exe' -c 'import PyQt6' 2>$null
    if ($LASTEXITCODE -ne 0) {
        & '.\.venv\Scripts\python.exe' -m pip install -r app\requirements.txt
        if ($LASTEXITCODE -ne 0) { throw 'PyQt6 konnte nicht installiert werden.' }
    }
    Start-Process -FilePath "$PSScriptRoot\.venv\Scripts\pythonw.exe" -ArgumentList ('"' + (Join-Path $PSScriptRoot 'app\launcher.py') + '"') -WorkingDirectory $PSScriptRoot -WindowStyle Hidden
} catch {
    $_ | Out-File -Append -Encoding utf8 startup.log
    (New-Object -ComObject WScript.Shell).Popup("Start fehlgeschlagen. Siehe startup.log im Projektordner.", 0, "Fortnite Drag", 16) | Out-Null
    exit 1
}
