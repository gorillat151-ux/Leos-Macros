$projectRoot = Split-Path -Parent $PSScriptRoot
$ErrorActionPreference = 'Stop'
Set-Location $projectRoot
New-Item -ItemType Directory -Path (Join-Path $projectRoot 'logs') -Force | Out-Null
try {
    $pythonw = Join-Path $projectRoot '.venv\Scripts\pythonw.exe'
    $python = Join-Path $projectRoot '.venv\Scripts\python.exe'
    if (-not (Test-Path -LiteralPath $pythonw)) {
        $py = Get-Command py -ErrorAction SilentlyContinue
        if ($py) {
            & $py.Source -3 -m venv (Join-Path $projectRoot '.venv')
        } else {
            $interpreter = (Get-Command python -ErrorAction Stop).Source
            & $interpreter -m venv (Join-Path $projectRoot '.venv')
        }
        if ($LASTEXITCODE -ne 0) { throw 'Could not create the Python environment.' }
    }
    & $python -c "import importlib.util,sys; sys.exit(0 if all(importlib.util.find_spec(m) for m in ('PyQt6','rapidocr_onnxruntime')) else 1)"
    if ($LASTEXITCODE -ne 0) {
        & $python -m pip install -r (Join-Path $projectRoot 'app\requirements.txt')
        if ($LASTEXITCODE -ne 0) { throw 'Could not install Python dependencies.' }
    }
    Start-Process -FilePath $pythonw -ArgumentList ('"' + (Join-Path $projectRoot 'app\launcher.py') + '"') -WorkingDirectory $projectRoot
} catch {
    $_ | Out-File -Append -Encoding utf8 (Join-Path $projectRoot 'logs\startup.log')
    (New-Object -ComObject WScript.Shell).Popup('Start failed. Install Python 3 and check startup.log.', 0, 'Leos Macros', 16) | Out-Null
    exit 1
}
