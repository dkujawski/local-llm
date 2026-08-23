# Ollama service profile

`scripts/wsl/restore.sh` installs this profile and the model aliases. The manual
equivalent for the ROCm discovery repair is below. On this host, the bundle was
originally extracted under `/usr/lib/ollama`, while Ollama searched
`/usr/local/lib/ollama`.

```bash
sudo ln -s /usr/lib/ollama/rocm_v7_2 \
  /usr/local/lib/ollama/rocm_v7_2

sudo install -m 0644 override.conf \
  /etc/systemd/system/ollama.service.d/override.conf
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

Health checks:

```bash
systemctl is-active ollama
journalctl -u ollama -n 100 --no-pager | \
  grep -Ei 'inference compute|ROCm|gfx1200|vram'
ollama ps
```

The approved default 9B/32K profile is `qwen3.5:9b-q4_K_M`. It should report
`ROCm`, `gfx1200`, all `34/34` layers offloaded, and `100% GPU` in `ollama ps`.
The measured profile generated at 44.01 tok/s and processed prompts at 1035.66
tok/s.

The 512 MiB fit target is deliberate. Ollama's default 1 GiB target moved one
layer and 128 MiB of KV cache to CPU on the validated 14B profile, reducing
generation from about 28 tok/s to about 19 tok/s. Keeping the override also
preserves the known full-offload behavior for larger auxiliary profiles.
