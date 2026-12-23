$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
try {
    $localDotnet = Join-Path $PSScriptRoot '.dotnet\dotnet.exe'
    $dotnet = if (Test-Path -LiteralPath $localDotnet) { $localDotnet } else { (Get-Command dotnet -ErrorAction Stop).Source }
    if (Test-Path -LiteralPath $localDotnet) { $env:DOTNET_ROOT = Join-Path $PSScriptRoot '.dotnet' }
    $exe = Join-Path $PSScriptRoot 'native\bin\Release\net10.0-windows\LeosMacros.exe'
    $assembly = [IO.Path]::ChangeExtension($exe, '.dll')
    $sources = Get-ChildItem -LiteralPath (Join-Path $PSScriptRoot 'native') -File |
        Where-Object { $_.Extension -in '.cs', '.csproj' }
    $build = -not (Test-Path -LiteralPath $exe) -or -not (Test-Path -LiteralPath $assembly)
    if (-not $build) {
        $builtAt = (Get-Item -LiteralPath $assembly).LastWriteTimeUtc
        $build = @($sources | Where-Object LastWriteTimeUtc -GT $builtAt).Count -gt 0
    }
    if ($build) {
        & $dotnet build (Join-Path $PSScriptRoot 'native\LeosMacros.csproj') -c Release --nologo
        if ($LASTEXITCODE -ne 0) { throw 'Build failed. Install the .NET 10 SDK from https://dotnet.microsoft.com/download/dotnet/10.0.' }
    }
    $env:LEOS_MACROS_HOME = $PSScriptRoot
    Start-Process -FilePath $exe -WorkingDirectory $PSScriptRoot -WindowStyle Hidden
} catch {
    $_ | Out-File -Append -Encoding utf8 startup.log
    (New-Object -ComObject WScript.Shell).Popup('Start failed. Install the .NET 10 SDK and check startup.log.', 0, 'Leos Macros', 16) | Out-Null
    exit 1
}
