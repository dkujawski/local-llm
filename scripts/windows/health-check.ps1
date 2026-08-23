[CmdletBinding()]
param(
    [string]$Distribution = "Ubuntu",
    [switch]$Deep
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
$portableRepoRoot = $repoRoot.Replace("\", "/")
$wslRepo = (& wsl.exe -d $Distribution -- wslpath -a -u $portableRepoRoot).Trim()
$arguments = @("-d", $Distribution, "--", "bash", "$wslRepo/scripts/wsl/health-check.sh")
if ($Deep) {
    $arguments += "--deep"
}
& wsl.exe @arguments
if ($LASTEXITCODE -ne 0) {
    throw "Health check failed with exit code $LASTEXITCODE."
}
