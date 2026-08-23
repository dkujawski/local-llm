# P16 FileSieve model comparison

Date: 2026-08-22

## Controlled setup

All quality runs used Ollama 0.32.15, a 32,768-token context, ROCm on the AMD
Radeon RX 9060 XT, and the same five-task `filesieve-p15-v1` suite. Each task
used an isolated materialization of FileSieve commit
`4ddf7ee8fa79b73f579afedf17b5919a5e94f250`. The OpenAI-compatible requests set
`reasoning_effort` to `none`, and edit responses were subject to the same strict
path and patch checks.

Throughput figures come from separate warm single-request measurements at the
same 32K runtime profile. They are capacity indicators, not the wall-clock rate
of the repository tasks, which also includes prompt processing, patch handling,
and pytest.

## Results

| Model | FileSieve score | Passed tasks | Generation | Prompt processing | GPU fit |
|---|---:|---|---:|---:|---|
| Qwen2.5-Coder 7B Instruct | 2/5 | Explanation, test generation | 53.12 tok/s | 1,494 tok/s | 29/29 layers |
| Qwen3.5 9B Q4_K_M | 2/5 | Explanation, config repair | 44.01 tok/s | 1,035.66 tok/s | 34/34 layers |
| Qwen2.5-Coder 14B Instruct Q4_K_M | 2/5 | Explanation, test generation | about 27.7-28 tok/s | 888 tok/s | 49/49 layers |

Run artifacts:

- 7B: `benchmarks/.runs/20260822-204041`
- 9B: `benchmarks/.runs/20260822-203840`
- 14B: `benchmarks/.runs/20260822-204246`

## What the tied score hides

The 7B and 14B coder models produced the same pass/fail pattern. Both explained
the collision-safety path and added a valid empty-file quick-hash test, but
failed all three seeded repairs. The 14B model therefore showed no quality gain
on this suite while generating at roughly half the 7B rate.

Qwen3.5 9B correctly repaired config precedence, the only successful production
repair by any model. It failed test generation because its otherwise plausible
test was emitted in a malformed, unterminated file block. It also failed the
canonical-selection and media-boundary repairs.

No candidate qualifies for autonomous FileSieve repair authority. The harness,
allowlists, exact patch checks, and pytest validation remain mandatory.

## Decision

The LAB-8 human gate approved `qwen3.5:9b-q4_K_M` as the default local worker.
It was the only candidate to pass a production repair, and its 44 tok/s remains
comfortably interactive. Use `qwen2.5-coder:7b-instruct` as the fast auxiliary
profile for explanation, test drafting, boilerplate, and mechanical changes.
Do not pay the 14B latency cost by default until a larger benchmark demonstrates
a quality gain.

Approval recorded: 2026-08-22.
