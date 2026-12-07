<#
.SYNOPSIS
  PipeCut bootstrap for Windows (PowerShell 5.1 or 7+).

.DESCRIPTION
  Finds Python 3.11+ and runs bootstrap/pipecut_bootstrap.py with the same arguments.
  This script itself installs nothing, changes no setting, PATH or execution policy,
  needs no administrator rights and downloads nothing.

.EXAMPLE
  .\bootstrap.ps1 --dry-run
  .\bootstrap.ps1 doctor
  .\bootstrap.ps1                      # shows the plan and asks before installing
  .\bootstrap.ps1 --with motion --mode hyperframes-only --dry-run

  If PowerShell blocks local scripts, run it for this one process only:
  powershell -ExecutionPolicy Bypass -File .\bootstrap.ps1 --dry-run
#>
$ErrorActionPreference = 'Stop'
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$core = Join-Path $here 'bootstrap\pipecut_bootstrap.py'
$check = 'import sys; print(sys.version_info[:2] >= (3, 11))'

function Test-Python([string[]]$cmd) {
    # Runs "<cmd> -c <check>" and returns $true only for a real Python 3.11+.
    # The Microsoft Store alias prints a message instead of "True", so it is skipped.
    try {
        $exe = $cmd[0]
        $rest = @()
        if ($cmd.Length -gt 1) { $rest = $cmd[1..($cmd.Length - 1)] }
        $out = & $exe @rest -c $check 2>$null
        return ($LASTEXITCODE -eq 0 -and "$out".Trim() -eq 'True')
    } catch {
        return $false
    }
}

$candidates = @(
    @('py', '-3.13'), @('py', '-3.12'), @('py', '-3.11'),
    @('python3'), @('python')
)
$python = $null
foreach ($c in $candidates) {
    if (Get-Command $c[0] -ErrorAction SilentlyContinue) {
        if (Test-Python $c) { $python = $c; break }
    }
}

if (-not $python) {
    Write-Host 'Python 3.11 or newer was not found.'
    Write-Host 'Install it from https://www.python.org/downloads/ (official installer), then run this script again.'
    Write-Host 'Nothing was changed.'
    exit 2
}

$exe = $python[0]
$pre = @()
if ($python.Length -gt 1) { $pre = $python[1..($python.Length - 1)] }
& $exe @pre $core @args
exit $LASTEXITCODE
