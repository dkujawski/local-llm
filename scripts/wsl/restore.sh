#!/usr/bin/env bash
set -euo pipefail

OLLAMA_VERSION="0.32.15"
ROCM_BUNDLE="rocm_v7_2"
SKIP_MODELS=0

if [[ "${1:-}" == "--skip-models" ]]; then
  SKIP_MODELS=1
elif [[ $# -gt 0 ]]; then
  echo "Usage: $0 [--skip-models]" >&2
  exit 2
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/../.." && pwd)"

if ! command -v systemctl >/dev/null || [[ "$(systemctl is-system-running 2>/dev/null || true)" == "offline" ]]; then
  sudo install -m 0644 "$REPO_ROOT/ops/host/wsl.conf" /etc/wsl.conf
  echo "Enabled systemd in /etc/wsl.conf. From PowerShell run 'wsl --shutdown', then rerun restore.ps1." >&2
  exit 10
fi

sudo apt-get update
sudo apt-get install -y ca-certificates curl zstd pciutils

current_version="$(ollama --version 2>/dev/null | awk '{print $NF}' || true)"
if [[ "$current_version" != "$OLLAMA_VERSION" ]]; then
  installer="$(mktemp)"
  trap 'rm -f "$installer"' EXIT
  curl -fsSL https://ollama.com/install.sh -o "$installer"
  sudo env OLLAMA_VERSION="$OLLAMA_VERSION" sh "$installer"
  rm -f "$installer"
  trap - EXIT
fi

sudo install -d -m 0755 /etc/systemd/system/ollama.service.d
sudo install -m 0644 "$REPO_ROOT/ops/ollama/override.conf" \
  /etc/systemd/system/ollama.service.d/override.conf

rocm_source="/usr/lib/ollama/$ROCM_BUNDLE"
rocm_link="/usr/local/lib/ollama/$ROCM_BUNDLE"
if [[ ! -d "$rocm_source" ]]; then
  echo "Expected Ollama ROCm bundle not found at $rocm_source." >&2
  exit 11
fi
sudo install -d -m 0755 /usr/local/lib/ollama
if [[ -L "$rocm_link" ]]; then
  if [[ "$(readlink -f "$rocm_link")" != "$rocm_source" ]]; then
    echo "$rocm_link points somewhere unexpected; refusing to replace it." >&2
    exit 12
  fi
elif [[ -e "$rocm_link" ]]; then
  echo "$rocm_link exists and is not a symlink; refusing to replace it." >&2
  exit 12
else
  sudo ln -s "$rocm_source" "$rocm_link"
fi

sudo systemctl daemon-reload
sudo systemctl enable --now ollama

if [[ $SKIP_MODELS -eq 0 ]]; then
  ollama pull qwen3.5:9b-q4_K_M
  ollama pull qwen2.5-coder:7b-instruct
  ollama pull qwen2.5-coder:14b-instruct
  ollama create code-default -f "$REPO_ROOT/ops/ollama/Modelfile.code-default"
  ollama create code-fast -f "$REPO_ROOT/ops/ollama/Modelfile.code-fast"
fi

echo "Ollama $OLLAMA_VERSION restoration finished."
