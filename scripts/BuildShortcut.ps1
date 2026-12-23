param([string]$DestinationDirectory = [Environment]::GetFolderPath('DesktopDirectory'))

$projectRoot = Split-Path -Parent $PSScriptRoot

$ErrorActionPreference = 'Stop'
$startScript = Join-Path $PSScriptRoot 'Start.ps1'
if (-not (Test-Path -LiteralPath $startScript -PathType Leaf)) {
    throw 'Start.ps1 was not found.'
}
if (-not (Test-Path -LiteralPath $DestinationDirectory -PathType Container)) {
    throw 'Desktop directory was not found.'
}
$shortcutPath = Join-Path $DestinationDirectory "Start Leo's Macros.lnk"
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = Join-Path $env:SystemRoot 'System32\WindowsPowerShell\v1.0\powershell.exe'
$shortcut.Arguments = '-NoProfile -ExecutionPolicy Bypass -WindowStyle Hidden -File "' + $startScript + '"'
$shortcut.WorkingDirectory = $projectRoot
$shortcut.Save()
Write-Output "Shortcut created: $shortcutPath"
