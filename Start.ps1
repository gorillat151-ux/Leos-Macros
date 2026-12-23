$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
try {
    $pythonw = Join-Path $PSScriptRoot '.venv\Scripts\pythonw.exe'
    $python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $pythonw)) {
        $py = Get-Command py -ErrorAction SilentlyContinue
        if ($py) {
            & $py.Source -3 -m venv (Join-Path $PSScriptRoot '.venv')
        } else {
            $interpreter = (Get-Command python -ErrorAction Stop).Source
            & $interpreter -m venv (Join-Path $PSScriptRoot '.venv')
        }
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python environment.' }
    }
    & $python -c 'import PyQt6'
    if ($LASTEXITCODE -ne 0) {
        & $python -m pip install -r (Join-Path $PSScriptRoot 'app\requirements.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Could not install Python dependencies.' }
    }
    Start-Process -FilePath $pythonw -ArgumentList ('"' + (Join-Path $PSScriptRoot 'app\launcher.py') + '"') -WorkingDirectory $PSScriptRoot
} catch {
    $_ | Out-File -Append -Encoding utf8 startup.log
    (New-Object -ComObject WScript.Shell).Popup('Start failed. Install Python 3 and check startup.log.', 0, 'Leos Macros', 16) | Out-Null
    exit 1
}
