# P14 runtime decision

Date: 2026-08-22

## Decision

Use Ollama 0.32.15 with ROCm as Almeria's preferred local service runtime.
Retain the pinned llama.cpp ROCm build as the reference, diagnostic, and fallback
runtime.

Original P14 validation profile (superseded as the default model by P16):

- Model: Qwen2.5-Coder-14B-Instruct
- Quantization: Q4_K_M
- Context: 32768
- GPU: AMD Radeon RX 9060 XT (`gfx1200`), 16 GiB
- Ollama fit target: 512 MiB
- Ollama cloud features: disabled

The runtime decision remains current. The later FileSieve comparison changed
the default model to `qwen3.5:9b-q4_K_M`; it did not change the Ollama, ROCm,
context, or fit-target decisions recorded here.

## ROCm discovery repair

The ROCm backend bundle existed at `/usr/lib/ollama/rocm_v7_2`, but Ollama only
searched `/usr/local/lib/ollama`. An isolated launcher test proved the bundle
could detect the GPU when placed in the searched tree. The persistent repair is:

```text
/usr/local/lib/ollama/rocm_v7_2 -> /usr/lib/ollama/rocm_v7_2
```

After restart, discovery reported `library=ROCm`, `compute=gfx1200`, the RX 9060
XT, and 15.9 GiB total VRAM.

## Measured comparison

| Runtime/profile | GPU layers | Prompt throughput | Generation throughput |
|---|---:|---:|---:|
| llama.cpp ROCm, 32K | 49/49 | 402 tok/s interactive | 25.7 tok/s interactive; 29.4 tok/s bench |
| Ollama default 1 GiB fit target, 32K | 48/49 | 602.5 tok/s | 18.8 tok/s |
| Ollama 512 MiB fit target, 32K | 49/49 | 888.3 tok/s | 27.7-28.0 tok/s |

The prompts and measurement paths differ, so prompt throughput is directional,
not a strict apples-to-apples comparison. Generation throughput and placement
are sufficient to show that full-offload Ollama is within the established
llama.cpp range.

Verified Ollama 32K allocation:

- GPU model buffer: 8148.38 MiB
- GPU KV cache: 6144 MiB, f16
- GPU compute buffer: 143.01 MiB
- Layers: 49/49 on GPU
- `ollama ps`: 100% GPU, context 32768
- Observed projected free VRAM: 782-1184 MiB across cold loads

## Operational caveat

An Ollama upgrade may change its library prefix or ROCm bundle name. The upgrade
procedure must recheck the symlink, GPU discovery, 49/49 placement, 32K context,
and benchmark throughput before accepting the upgrade.
