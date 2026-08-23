# P15 coding benchmark

The harness evaluates bounded coding tasks against an OpenAI-compatible local
endpoint. Every edit task runs in its own copied fixture; source fixtures are
never modified.

Run a smoke task from WSL:

```bash
python3 benchmarks/run_benchmarks.py --task implement-clamp
```

Run the full initial suite:

```bash
python3 benchmarks/run_benchmarks.py --all
```

Run the FileSieve real-repository suite from Windows, where its existing pytest
dependency is available:

```powershell
py benchmarks/run_benchmarks.py `
  --all `
  --manifest benchmarks/filesieve_tasks.json `
  --source-repo C:\path\to\filesieve
```

FileSieve tasks materialize the pinned commit into each run directory using
read-only Git object access. Seeded regressions and model edits never touch the
source repository's working tree.

Results are written beneath `benchmarks/.runs/` and include validation output,
changed files, diff size, instruction compliance, latency, and token counts.
Generated runs are ignored by Git.

The default endpoint is `http://127.0.0.1:11434` and the default model is
`qwen3.5:9b-q4_K_M`. Override them with `--endpoint` and `--model`. The fast
auxiliary profile is `qwen2.5-coder:7b-instruct`.

Edit responses use this intentionally simple protocol:

```text
<<<FILE relative/path.py>>>
complete replacement file contents
<<<END FILE>>>
```

Only paths explicitly allowed by a task can be written. Validation commands are
argument arrays from the checked-in manifest and are never executed through a
shell.

Large real-repository files use a bounded `<<<PATCH>>>` / `<<<END PATCH>>>`
unified-diff protocol instead of retransmitting complete files. Patch paths are
checked against the task allowlist, and every old hunk must match exactly once
before any file is written. Hunk line numbers are intentionally not trusted.
