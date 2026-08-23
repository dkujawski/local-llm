#!/usr/bin/env bash
set -euo pipefail

DEEP=0
if [[ "${1:-}" == "--deep" ]]; then
  DEEP=1
elif [[ $# -gt 0 ]]; then
  echo "Usage: $0 [--deep]" >&2
  exit 2
fi

failures=0
check() {
  local label="$1"
  shift
  if "$@" >/dev/null 2>&1; then
    printf '[OK]   %s\n' "$label"
  else
    printf '[FAIL] %s\n' "$label"
    failures=$((failures + 1))
  fi
}

check "Ollama service is active" systemctl is-active --quiet ollama
check "Ollama version is 0.32.15" bash -c 'ollama --version | grep -q "0.32.15"'
check "ROCm bundle link resolves" test "$(readlink -f /usr/local/lib/ollama/rocm_v7_2 2>/dev/null)" = "/usr/lib/ollama/rocm_v7_2"
check "32K context override is loaded" bash -c 'systemctl show ollama -p Environment | grep -q "OLLAMA_CONTEXT_LENGTH=32768"'
check "512 MiB fit target is loaded" bash -c 'systemctl show ollama -p Environment | grep -q "LLAMA_ARG_FIT_TARGET=512"'
check "Cloud features are disabled" bash -c 'systemctl show ollama -p Environment | grep -q "OLLAMA_NO_CLOUD=1"'
check "Local API responds" curl -fsS http://127.0.0.1:11434/api/tags
check "Default model is installed" bash -c 'ollama list | tail -n +2 | awk "{print \$1}" | grep -Fxq "qwen3.5:9b-q4_K_M"'

if [[ $DEEP -eq 1 ]]; then
  payload='{"model":"code-default","prompt":"Reply with OK.","stream":false,"keep_alive":"5m","options":{"num_predict":8}}'
  check "Default model generates" curl -fsS --max-time 180 -H 'Content-Type: application/json' -d "$payload" http://127.0.0.1:11434/api/generate
  check "Default model is fully on GPU" bash -c 'ollama ps | grep -E "code-default|qwen3.5:9b" | grep -q "100% GPU"'
  check "ROCm gfx1200 was detected" bash -c 'journalctl -u ollama -n 300 --no-pager | grep -Eqi "ROCm|gfx1200"'
fi

if [[ $failures -gt 0 ]]; then
  echo "$failures health check(s) failed." >&2
  exit 1
fi
echo "All requested health checks passed."
