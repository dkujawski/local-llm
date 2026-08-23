# Windows restore and replication guide

This guide rebuilds the known-good local coding LLM on the original Windows
machine or a second Windows machine. It restores configuration and downloads
models from their upstream registry; the repository does not contain model
weights.

## Known-good topology

Windows 11 hosts WSL2 Ubuntu 24.04. Ollama 0.32.15 runs as a systemd service in
Ubuntu and listens on `127.0.0.1:11434`, which WSL exposes to Windows. Ollama's
ROCm 7.2 bundle uses WSL's DXG device to reach the Radeon RX 9060 XT (`gfx1200`).
The service is configured for 32K context, a 512 MiB fit target, and no cloud
features.

The checked-in `.wslconfig` allocates up to 24 GB of host RAM and 8 GB of swap.
Those are ceilings, not reservations, but a second machine with less memory
should lower them before applying the file.

## Fresh-machine restore

1. Enable CPU virtualization in firmware and install the current AMD Windows
   display driver that supports WSL GPU compute.
2. Install Git with `winget install --id Git.Git --exact`, open a new elevated
   PowerShell terminal, and clone this repository. Downloading the repository's
   source ZIP from GitHub is an alternative when Git is not yet available.
3. Run `scripts\windows\bootstrap.ps1`. Restart if requested, launch Ubuntu
   once, and create a normal Linux account.
4. Run `scripts\windows\restore.ps1`. Add `-ApplyWslConfig` only after reviewing
   `ops\host\.wslconfig`; an existing host file is backed up first.
5. Run `scripts\windows\health-check.ps1 -Deep`.
6. Run a benchmark smoke test from the repository root:

   ```powershell
   py benchmarks\run_benchmarks.py --task implement-clamp
   ```

The restore script is safe to rerun. It refuses to replace an unexpected ROCm
path. It does update APT metadata, installs a short prerequisite list, installs
the pinned Ollama release when needed, and downloads approximately 21 GB of
models unless `-SkipModels` is supplied.

## Back up or compare a machine

Run `scripts\windows\export-inventory.ps1`. It writes a timestamped JSON report
under `artifacts/`, which Git ignores because reports can contain machine-local
details. Compare that report with `ops\host\known-good.json`; update the
known-good file only after a successful deep health check and benchmark.

Do not commit model blobs, `.env` files, tokens, private keys, shell history, or
generated benchmark runs. The ignore rules provide a guardrail, but review
`git diff --cached` before every push.

## Recovery and upgrades

- If systemd is unavailable, the WSL restore script writes the portable
  `/etc/wsl.conf` and stops. Run `wsl --shutdown` in PowerShell, then rerun it.
- If the API responds but GPU checks fail, inspect
  `journalctl -u ollama -n 300 --no-pager` and confirm `rocminfo` reports
  `gfx1200`.
- If a future Ollama release changes its library prefix or ROCm bundle name,
  update the pinned version and symlink logic together. Do not accept an
  upgrade until the deep health check reports 100% GPU and the benchmark is
  within the recorded performance range.
- The Windows host configuration is intentionally optional because replacing
  `.wslconfig` can affect every WSL distribution on the machine.

The install flow follows Ollama's supported version pinning mechanism. The
runtime version remains pinned because the August 2026 benchmark and placement
results were collected against 0.32.15.
