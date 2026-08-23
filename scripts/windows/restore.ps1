[CmdletBinding()]
param(
    [string]$Distribution = "Ubuntu",
    [switch]$SkipModels,
    [switch]$ApplyWslConfig
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path

if ($ApplyWslConfig) {
    $source = Join-Path $repoRoot "ops\host\.wslconfig"
    $target = Join-Path $env:USERPROFILE ".wslconfig"
    if (Test-Path -LiteralPath $target) {
        $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
        Copy-Item -LiteralPath $target -Destination "$target.$stamp.bak"
        Write-Host "Backed up the existing .wslconfig to $target.$stamp.bak"
    }
    Copy-Item -LiteralPath $source -Destination $target
    Write-Host "Installed host WSL settings. Run 'wsl --shutdown' after restoration."
}

$portableRepoRoot = $repoRoot.Replace("\", "/")
$wslRepo = (& wsl.exe -d $Distribution -- wslpath -a -u $portableRepoRoot).Trim()
if (-not $wslRepo) {
    throw "Could not translate the repository path for WSL distribution '$Distribution'."
}

$arguments = @("-d", $Distribution, "--", "bash", "$wslRepo/scripts/wsl/restore.sh")
if ($SkipModels) {
    $arguments += "--skip-models"
}

& wsl.exe @arguments
if ($LASTEXITCODE -ne 0) {
    throw "WSL restoration failed with exit code $LASTEXITCODE."
}

Write-Host "Restore complete. Run .\scripts\windows\health-check.ps1 -Deep"
