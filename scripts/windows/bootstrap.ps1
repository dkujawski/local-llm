[CmdletBinding()]
param(
    [string]$Distribution = "Ubuntu-24.04",
    [switch]$SkipPackageInstall
)

$ErrorActionPreference = "Stop"

function Test-Command([string]$Name) {
    return $null -ne (Get-Command $Name -ErrorAction SilentlyContinue)
}

if (-not (Test-Command "winget")) {
    throw "WinGet is required. Install or update App Installer from Microsoft Store."
}

if (-not $SkipPackageInstall) {
    winget install --id Microsoft.WSL --exact --accept-package-agreements --accept-source-agreements
    winget install --id Git.Git --exact --accept-package-agreements --accept-source-agreements
}

if (-not (Test-Command "wsl")) {
    throw "WSL is not available yet. Restart Windows and run this script again."
}

$installed = @(
    wsl.exe --list --quiet |
        ForEach-Object { ($_ -replace "`0", "").Trim() } |
        Where-Object { $_ }
)

if (-not ($installed | Where-Object { $_ -like "Ubuntu*" })) {
    Write-Host "Installing $Distribution. Windows may require a restart."
    wsl.exe --install --distribution $Distribution
    Write-Host "Launch Ubuntu once and create its Linux user, then run restore.ps1."
    exit 0
}

Write-Host "Windows prerequisites are present. Next: .\scripts\windows\restore.ps1"
