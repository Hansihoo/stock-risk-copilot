$ErrorActionPreference = "Continue"
$env:PYTHONIOENCODING = "utf-8"
$env:PYTHONUTF8 = "1"
$env:PIP_DISABLE_PIP_VERSION_CHECK = "1"
$OutputEncoding = New-Object System.Text.UTF8Encoding $false
[Console]::OutputEncoding = New-Object System.Text.UTF8Encoding $false

$Root = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ReportsDir = Join-Path $Root "reports"
$LogsDir = Join-Path $Root "logs"
$RunId = (Get-Date).ToUniversalTime().ToString("yyyyMMddTHHmmssZ")
$ReportPath = Join-Path $ReportsDir "verification_report.md"
$VenvDir = Join-Path $Root ".venv"
$Python = Join-Path $VenvDir "Scripts\python.exe"

New-Item -ItemType Directory -Force -Path $ReportsDir | Out-Null
New-Item -ItemType Directory -Force -Path $LogsDir | Out-Null
$Utf8NoBom = New-Object System.Text.UTF8Encoding $false
[System.IO.File]::WriteAllText((Join-Path $LogsDir "stockrisk.log"), "", $Utf8NoBom)
[System.IO.File]::WriteAllText((Join-Path $LogsDir "stockrisk-events.jsonl"), "", $Utf8NoBom)

$Results = New-Object System.Collections.Generic.List[object]

function Add-Result {
    param(
        [string]$Name,
        [int]$ExitCode,
        [string]$Output
    )
    $Results.Add([PSCustomObject]@{
        Name = $Name
        ExitCode = $ExitCode
        Output = $Output
    })
}

function Run-External {
    param(
        [string]$Name,
        [string]$FilePath,
        [string[]]$Arguments
    )
    Push-Location $Root
    try {
        $Output = & $FilePath @Arguments 2>&1 | Out-String
        $Code = $LASTEXITCODE
        if ($null -eq $Code) {
            $Code = 0
        }
        Add-Result -Name $Name -ExitCode $Code -Output $Output
        Write-Host "[$Code] $Name"
        if ($Output.Trim().Length -gt 0) {
            Write-Host $Output.Trim()
        }
    }
    finally {
        Pop-Location
    }
}

function Write-VerificationReport {
    param([string]$Overall)
    $Lines = New-Object System.Collections.Generic.List[string]
    $Lines.Add("# Verification Report")
    $Lines.Add("")
    $Lines.Add("- Run ID: " + $RunId)
    $Lines.Add("- Timestamp: " + (Get-Date -Format o))
    $Lines.Add("- Overall Result: **$Overall**")
    $Lines.Add("")
    $Lines.Add("## Commands")
    $Lines.Add("")
    foreach ($Result in $Results) {
        $Status = if ($Result.ExitCode -eq 0) { "PASS" } else { "FAIL" }
        $Lines.Add("- " + $Status + " " + $Result.Name + " exit_code=" + $Result.ExitCode)
    }
    $Lines.Add("")
    $Lines.Add("## Generated Artifacts")
    $Lines.Add("")
    $Lines.Add("- reports/daily_report.md")
    $Lines.Add("- reports/dashboard.html")
    $Lines.Add("- reports/alerts.md")
    $Lines.Add("- reports/verification_report.md")
    $Lines.Add("- logs/stockrisk.log")
    $Lines.Add("- logs/stockrisk-events.jsonl")
    $Lines.Add("- data/cache/stockrisk.sqlite3")
    $Lines.Add("")
    $Lines.Add("## Failures")
    $Lines.Add("")
    $Failures = @($Results | Where-Object { $_.ExitCode -ne 0 })
    if ($Failures.Count -eq 0) {
        $Lines.Add("- None")
    } else {
        foreach ($Failure in $Failures) {
            $Lines.Add("### $($Failure.Name)")
            $Lines.Add("")
            $Lines.Add("Failure output:")
            $Lines.Add("")
            $Lines.Add($Failure.Output.Trim())
            $Lines.Add("")
        }
    }
    $Lines.Add("## Next Fix")
    $Lines.Add("")
    if ($Failures.Count -eq 0) {
        $Lines.Add("- No fix required.")
    } else {
        $Lines.Add("- Fix the first failing command, then rerun scripts/verify.ps1.")
    }
    Set-Content -LiteralPath $ReportPath -Value ($Lines -join [Environment]::NewLine) -Encoding UTF8
}

if (!(Test-Path $Python)) {
    Run-External -Name "create virtualenv" -FilePath "python" -Arguments @("-m", "venv", $VenvDir)
}

Run-External -Name "upgrade packaging tools" -FilePath $Python -Arguments @("-m", "pip", "install", "--no-cache-dir", "--upgrade", "pip", "setuptools", "wheel")
Run-External -Name "install package and dev dependencies" -FilePath $Python -Arguments @("-m", "pip", "install", "--no-cache-dir", "-e", ".[dev]")
Run-External -Name "ruff format check" -FilePath $Python -Arguments @("-m", "ruff", "format", "--check", ".")
Run-External -Name "ruff lint" -FilePath $Python -Arguments @("-m", "ruff", "check", ".")
Run-External -Name "mypy" -FilePath $Python -Arguments @("-m", "mypy", "src")
Run-External -Name "pytest coverage run" -FilePath $Python -Arguments @("-m", "coverage", "run", "-m", "pytest", "tests", "-q")
Run-External -Name "coverage report" -FilePath $Python -Arguments @("-m", "coverage", "report", "--fail-under=80")
Run-External -Name "cli portfolio summary" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "portfolio", "summary")
Run-External -Name "cli events week" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "events", "week")
Run-External -Name "cli events official fixture" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "events", "official", "--fixture", "--today", "2026-06-13")
Run-External -Name "cli macro snapshot" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "macro", "snapshot")
Run-External -Name "cli macro fred fixture" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "macro", "fred", "--fixture")
Run-External -Name "cli prices snapshot fixture" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "prices", "snapshot", "--fixture", "--budget-krw", "1000000")
Run-External -Name "cli report daily" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "report", "daily")
Run-External -Name "cli context today" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "context", "today")
Run-External -Name "cli data health" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "data", "health")
Run-External -Name "cli dashboard build" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "dashboard", "build")
Run-External -Name "cli alerts daily" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "alerts", "daily")
Run-External -Name "cli sources status" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "sources", "status")
Run-External -Name "cli etf exposure" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "etf", "exposure")
Run-External -Name "cli filings sec fixture" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "filings", "sec", "--fixture")
Run-External -Name "cli filings dart fixture" -FilePath $Python -Arguments @("-m", "stockrisk.cli", "--root", $Root, "filings", "dart", "--fixture")
Run-External -Name "report policy checks" -FilePath $Python -Arguments @("-m", "stockrisk.verify.report_checks", (Join-Path $ReportsDir "daily_report.md"))
Write-VerificationReport -Overall "PENDING_DIAGNOSTICS"
Run-External -Name "diagnostics smoke checks" -FilePath $Python -Arguments @("-m", "stockrisk.verify.smoke_checks", "--root", $Root)

$Failures = @($Results | Where-Object { $_.ExitCode -ne 0 })
if ($Failures.Count -eq 0) {
    Write-VerificationReport -Overall "PASS"
    exit 0
}

Write-VerificationReport -Overall "FAIL"
exit 1
