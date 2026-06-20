$ErrorActionPreference = "Stop"

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (!(Test-Path $Python)) {
    throw "Python virtualenv not found: $Python. Run .\scripts\verify.ps1 first."
}

$SecureKey = Read-Host "Paste FRED API key" -AsSecureString
$PlainKey = [Runtime.InteropServices.Marshal]::PtrToStringAuto(
    [Runtime.InteropServices.Marshal]::SecureStringToBSTR($SecureKey)
)

if ([string]::IsNullOrWhiteSpace($PlainKey)) {
    throw "FRED API key was empty."
}

[Environment]::SetEnvironmentVariable("FRED_API_KEY", $PlainKey, "User")
$env:FRED_API_KEY = $PlainKey

Write-Host "FRED_API_KEY saved to the current Windows user environment."
Write-Host ""
Write-Host "Checking source status..."
& $Python -m stockrisk.cli --root $Root sources status

Write-Host ""
Write-Host "Checking FRED live collection..."
& $Python -m stockrisk.cli --root $Root macro fred --live
