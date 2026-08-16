# Copyright (c) 2026 Rithul Basil and Inkpress Contributors
# SPDX-License-Identifier: Apache-2.0
<#
.SYNOPSIS
    Installs Inkpress CLI and Web Server globally in an isolated environment on Windows.
.DESCRIPTION
    Creates an isolated virtualenv in $env:LOCALAPPDATA\inkpress\venv, installs Inkpress with
    all dependencies, downloads Playwright Chromium, and adds command launcher shims to user PATH.
#>
[CmdletBinding()]
param(
    [string]$InstallDir = (Join-Path $env:LOCALAPPDATA "inkpress"),
    [switch]$Uninstall,
    [switch]$Force
)

Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$VenvDir = Join-Path $InstallDir "venv"
$BinDir = Join-Path $InstallDir "bin"

if ($Uninstall) {
    Write-Host "--> Uninstalling Inkpress..." -ForegroundColor Yellow
    if (Test-Path -LiteralPath $InstallDir) {
        Remove-Item -LiteralPath $InstallDir -Recurse -Force
        Write-Host "Removed $InstallDir" -ForegroundColor Green
    }
    Write-Host "Inkpress uninstalled successfully." -ForegroundColor Green
    return
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "       Inkpress Windows Installer       " -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# 1. Detect Python 3.9+
$pythonCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pythonCmd) {
    $pythonCmd = Get-Command py -ErrorAction SilentlyContinue
}
if (-not $pythonCmd) {
    throw "Python was not found on PATH. Please install Python 3.9+ from python.org or via winget install Python.Python.3.11"
}

Write-Host "[1/5] Checking Python runtime..." -ForegroundColor Gray
$pyVersion = & $pythonCmd.Source -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')"
Write-Host "      Found Python $pyVersion ($($pythonCmd.Source))" -ForegroundColor Green

# 2. Prepare Directories
Write-Host "[2/5] Setting up isolated environment in $VenvDir..." -ForegroundColor Gray
New-Item -ItemType Directory -Path $BinDir -Force | Out-Null

if (-not (Test-Path -LiteralPath (Join-Path $VenvDir "Scripts\python.exe")) -or $Force) {
    & $pythonCmd.Source -m venv $VenvDir
}

$VenvPython = Join-Path $VenvDir "Scripts\python.exe"
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"

# 3. Install Package
Write-Host "[3/5] Installing Inkpress and dependencies..." -ForegroundColor Gray
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
& $VenvPython -m pip install --upgrade pip setuptools wheel --quiet
& $VenvPip install -e $repoRoot --quiet

# 4. Install Playwright Chromium
Write-Host "[4/5] Installing Playwright Chromium browser binary..." -ForegroundColor Gray
& $VenvPython -m playwright install chromium

# 5. Create Standalone CMD Shims
Write-Host "[5/5] Creating command shims in $BinDir..." -ForegroundColor Gray

$commands = @(
    @{ Name = "inkpress"; Script = "inkpress" },
    @{ Name = "mdpdf"; Script = "mdpdf" },
    @{ Name = "inkpress-server"; Script = "inkpress-server" },
    @{ Name = "images-to-pdf"; Script = "images-to-pdf" },
    @{ Name = "imgpdf"; Script = "imgpdf" }
)

foreach ($cmd in $commands) {
    $cmdPath = Join-Path $BinDir "$($cmd.Name).cmd"
    $scriptExe = Join-Path $VenvDir "Scripts\$($cmd.Script).exe"
    $batchContent = "@echo off`r`n`"$scriptExe`" %*"
    Set-Content -LiteralPath $cmdPath -Value $batchContent -Encoding ASCII
}

# Ensure $BinDir is in User PATH
$userPath = [Environment]::GetEnvironmentVariable("Path", [EnvironmentVariableTarget]::User)
if ($userPath -notlike "*$BinDir*") {
    $newPath = "$userPath;$BinDir"
    [Environment]::SetEnvironmentVariable("Path", $newPath, [EnvironmentVariableTarget]::User)
    $env:Path = "$env:Path;$BinDir"
    Write-Host "      Added $BinDir to User PATH." -ForegroundColor Green
}

Write-Host ""
Write-Host "========================================" -ForegroundColor Green
Write-Host " Inkpress successfully installed!       " -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Green
Write-Host "Commands available:"
Write-Host "  inkpress <file.md> -o <file.pdf>   (or: mdpdf <file.md>)"
Write-Host "  inkpress-server                     (launches Web UI on port 5000)"
Write-Host "  images-to-pdf <folder>             (or: imgpdf <folder>)"
Write-Host ""
