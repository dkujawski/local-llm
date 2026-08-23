[CmdletBinding()]
param(
    [string]$Distribution = "Ubuntu",
    [string]$OutputPath = ""
)

$ErrorActionPreference = "Stop"
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..\..")).Path
if (-not $OutputPath) {
    $stamp = Get-Date -Format "yyyyMMdd-HHmmss"
    $OutputPath = Join-Path $repoRoot "artifacts\inventory-$stamp.json"
}

$outputDirectory = Split-Path -Parent $OutputPath
New-Item -ItemType Directory -Force -Path $outputDirectory | Out-Null

$wslScript = @'
set -eu
printf '{'
printf '"distribution":'; . /etc/os-release; printf '"%s",' "$PRETTY_NAME"
printf '"ollamaVersion":'; printf '"%s",' "$(ollama --version 2>/dev/null || true)"
printf '"models":'; ollama list 2>/dev/null | tail -n +2 | awk '{print $1}' | python3 -c 'import json,sys; print(json.dumps([x.strip() for x in sys.stdin if x.strip()]))'
printf '}'
'@

$wslJson = $wslScript | wsl.exe -d $Distribution -- bash
$inventory = [ordered]@{
    capturedAt = (Get-Date).ToString("o")
    windows = [ordered]@{
        edition = (Get-CimInstance Win32_OperatingSystem).Caption
        version = [System.Environment]::OSVersion.Version.ToString()
        architecture = $env:PROCESSOR_ARCHITECTURE
        wslVersion = ((wsl.exe --version | Select-Object -First 1) -replace "`0", "").Trim()
    }
    wsl = ($wslJson | ConvertFrom-Json)
}

$inventory | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath $OutputPath -Encoding utf8
Write-Host "Wrote machine-local inventory to $OutputPath (ignored by Git)."
