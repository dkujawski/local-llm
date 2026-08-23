# Almeria local coding LLM

Reproducible configuration, recovery scripts, and evaluation assets for a local
coding-model stack on Windows 11. The known-good profile runs Ollama 0.32.15 in
WSL2 Ubuntu 24.04 with ROCm on an AMD Radeon RX 9060 XT.

## Restore on a Windows machine

On a machine without Git, install it first from an elevated PowerShell terminal:

```powershell
winget install --id Git.Git --exact
```

Open a new PowerShell terminal, then clone and bootstrap the machine:

```powershell
git clone https://github.com/dkujawski/local-llm.git
Set-Location local-llm
& .\scripts\windows\bootstrap.ps1
```

If Windows or WSL asks for a restart or first-launch Linux account setup, finish
that step. Then restore Ollama, its service configuration, models, and aliases:

```powershell
& .\scripts\windows\restore.ps1
& .\scripts\windows\health-check.ps1 -Deep
```

The model downloads require about 21 GB. Pass `-SkipModels` to restore only the
runtime and configuration. See [docs/windows-restore.md](docs/windows-restore.md)
for prerequisites, recovery paths, and upgrade guidance.

## Repository map

- `ops/host/` records WSL host settings and the known-good inventory.
- `ops/ollama/` contains the systemd override and portable model aliases.
- `scripts/windows/` bootstraps Windows, calls into WSL, and captures inventory.
- `scripts/wsl/` installs and validates the pinned Linux runtime.
- `benchmarks/` contains isolated coding benchmark fixtures and the runner.
- `docs/` records runtime, model, quality, and routing decisions.

Model weights, generated benchmark runs, credentials, and machine-local reports
are deliberately excluded from Git. `llama.cpp` remains the diagnostic and
fallback runtime, but its binary and model files are not vendored here.
