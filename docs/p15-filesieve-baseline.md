# P15 FileSieve real-repository baseline

Date: 2026-08-22

## Scope

Repository: `dkujawski/filesieve`

Pinned commit:

```text
4ddf7ee8fa79b73f579afedf17b5919a5e94f250
```

The harness reads Git objects from the source repository and materializes the
pinned commit into a separate run directory for every task. Seed mutations,
model edits, pytest caches, and validation artifacts remain outside the source
working tree.

The clean pinned baseline passed all 18 repository tests before model
evaluation.

## Tasks and result

| Task | Type | Result | Objective evidence |
|---|---|---:|---|
| Explain exact collision safety | Multi-file explanation | Pass | Covered quick hash, full hash, byte verification, and collision warning |
| Repair canonical selection | Narrow bug repair | Fail | 16 passed, 2 failed; newest file still selected |
| Repair image threshold boundary | Boundary bug repair | Fail | 17 passed, 1 failed; equality boundary still excluded |
| Repair config precedence | Cross-file reasoning | Fail | 16 passed, 2 failed; downstream `None` overwrite remained |
| Add empty-file quick-hash test | Test generation | Pass | 19 passed; one focused test added, production untouched |

Score: **2/5**.

## Interpretation

Qwen2.5-Coder-14B Q4_K_M is useful for repository explanation and focused test
generation, but this run does not support autonomous repair authority on
FileSieve. The three failed repair tasks were explicit, bounded, and covered by
fast tests, yet the model changed the wrong expression or preserved the seeded
defect.

The results support the existing escalation policy: keep local work bounded,
require validation, and escalate after repeated misunderstanding or failed
validation. P16 should run the same pinned tasks against other viable local
models before changing the default model profile.

## Harness evolution

The first real-repository attempt exposed two harness limitations rather than
model failures:

1. Binary test fixtures required byte-aware snapshots.
2. Full-file replacement was unsuitable for 300-500 line modules and caused
   output truncation.

The harness now handles binary files and supports allowlisted unified diffs
applied through exact old-content matching. Harness unit tests cover response
parsing, path containment, disallowed edits, deterministic seed mutations,
binary diff accounting, and patch application.
