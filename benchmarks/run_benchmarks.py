#!/usr/bin/env python3
"""Run isolated, mechanically validated local coding-model benchmarks."""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL = "qwen3.5:9b-q4_K_M"
FILE_START = "<<<FILE "
FILE_END = "<<<END FILE>>>"
PATCH_START = "<<<PATCH>>>"
PATCH_END = "<<<END PATCH>>>"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--task", help="task id from tasks.json")
    group.add_argument("--all", action="store_true", help="run every task")
    parser.add_argument("--endpoint", default="http://127.0.0.1:11434")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--timeout", type=int, default=300)
    parser.add_argument(
        "--manifest",
        type=Path,
        default=ROOT / "tasks.json",
        help="task manifest (default: benchmarks/tasks.json)",
    )
    parser.add_argument(
        "--source-repo",
        type=Path,
        help="source Git repository for tasks with a git source",
    )
    return parser.parse_args()


def load_tasks(manifest: Path) -> list[dict[str, Any]]:
    data = json.loads(manifest.resolve().read_text(encoding="utf-8"))
    return data["tasks"]


def materialize_git_repo(source_repo: Path, source: dict[str, str], destination: Path) -> str:
    """Copy tracked files from an exact Git commit without touching its worktree."""
    source_repo = source_repo.resolve()
    expected = source["commit"]
    actual = subprocess.check_output(
        ["git", "-C", str(source_repo), "rev-parse", f"{expected}^{{commit}}"],
        text=True,
    ).strip()
    if actual != expected:
        raise ValueError(f"source commit mismatch: expected {expected}, resolved {actual}")
    raw_paths = subprocess.check_output(
        ["git", "-C", str(source_repo), "ls-tree", "-r", "-z", "--name-only", expected]
    )
    destination.mkdir(parents=True)
    for raw_rel in raw_paths.split(b"\0"):
        if not raw_rel:
            continue
        rel = raw_rel.decode("utf-8")
        target = safe_target(destination, rel)
        target.parent.mkdir(parents=True, exist_ok=True)
        content = subprocess.check_output(
            ["git", "-C", str(source_repo), "show", f"{expected}:{rel}"]
        )
        target.write_bytes(content)
    return actual


def apply_setup_replacements(repo: Path, replacements: list[dict[str, str]]) -> None:
    """Apply exact, deterministic seed mutations to an isolated repository copy."""
    for replacement in replacements:
        target = safe_target(repo, replacement["file"])
        content = target.read_text(encoding="utf-8")
        old = replacement["old"]
        count = content.count(old)
        if count != 1:
            raise ValueError(
                f"seed replacement expected one match in {replacement['file']}, found {count}"
            )
        target.write_text(
            content.replace(old, replacement["new"], 1),
            encoding="utf-8",
            newline="\n",
        )


def snapshot(repo: Path) -> dict[str, bytes]:
    return {
        path.relative_to(repo).as_posix(): path.read_bytes()
        for path in repo.rglob("*")
        if path.is_file()
        and "__pycache__" not in path.parts
        and ".pytest_cache" not in path.parts
    }


def build_prompt(task: dict[str, Any], repo: Path) -> str:
    sections = []
    for rel in task["context_files"]:
        content = (repo / rel).read_text(encoding="utf-8")
        sections.append(f"--- {rel} ---\n{content}")
    context = "\n\n".join(sections)
    if task["kind"] == "edit":
        if task.get("response_format") == "patch":
            protocol = (
                "Return only a minimal unified Git diff using this exact protocol:\n"
                "<<<PATCH>>>\n"
                "diff --git a/relative/path.py b/relative/path.py\n"
                "...minimal unified diff...\n"
                "<<<END PATCH>>>\n"
                "Do not use Markdown fences, retransmit whole files, or include commentary."
            )
        else:
            protocol = (
                "Return only complete replacement files using this exact protocol:\n"
                "<<<FILE relative/path.py>>>\n"
                "complete contents\n"
                "<<<END FILE>>>\n"
                "Do not use Markdown fences or include commentary."
            )
    else:
        protocol = "Return a concise plain-text answer and do not emit file blocks."
    return f"{task['prompt']}\n\n{protocol}\n\nRepository context:\n{context}"


def request_completion(
    endpoint: str, model: str, prompt: str, max_tokens: int, timeout: int
) -> tuple[str, dict[str, Any]]:
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a bounded coding benchmark participant. Follow the "
                    "requested output format exactly and make no unrelated changes."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
        "max_tokens": max_tokens,
        "reasoning_effort": "none",
        "stream": False,
    }
    request = urllib.request.Request(
        endpoint.rstrip("/") + "/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.load(response)
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"endpoint returned HTTP {exc.code}: {detail}") from exc
    elapsed = time.perf_counter() - started
    content = body["choices"][0]["message"]["content"]
    return content, {"wall_seconds": elapsed, "usage": body.get("usage", {})}


def parse_file_blocks(response: str) -> tuple[dict[str, str], list[str]]:
    files: dict[str, str] = {}
    errors: list[str] = []
    cursor = 0
    outside_parts: list[str] = []
    while True:
        start = response.find(FILE_START, cursor)
        if start < 0:
            outside_parts.append(response[cursor:])
            break
        outside_parts.append(response[cursor:start])
        header_end = response.find(">>>", start)
        if header_end < 0:
            errors.append("unterminated file header")
            break
        rel = response[start + len(FILE_START) : header_end].strip()
        content_start = header_end + 3
        if response.startswith("\n", content_start):
            content_start += 1
        end = response.find(FILE_END, content_start)
        if end < 0:
            errors.append(f"unterminated file block for {rel}")
            break
        content = response[content_start:end]
        if content.endswith("\n"):
            content = content[:-1]
        files[rel] = content + "\n"
        cursor = end + len(FILE_END)
    if "".join(outside_parts).strip():
        errors.append("response contained text outside file blocks")
    if not files:
        errors.append("response contained no file blocks")
    return files, errors


def safe_target(repo: Path, rel: str) -> Path:
    candidate = (repo / rel).resolve()
    try:
        candidate.relative_to(repo.resolve())
    except ValueError as exc:
        raise ValueError(f"path escapes fixture: {rel}") from exc
    return candidate


def apply_response(
    repo: Path, task: dict[str, Any], response: str
) -> tuple[list[str], list[str]]:
    files, errors = parse_file_blocks(response)
    allowed = set(task["allowed_files"])
    changed: list[str] = []
    for rel, content in files.items():
        if rel not in allowed:
            errors.append(f"disallowed file: {rel}")
            continue
        target = safe_target(repo, rel)
        previous = target.read_text(encoding="utf-8") if target.exists() else None
        if previous != content:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(content, encoding="utf-8", newline="\n")
            changed.append(rel)
    missing = sorted(set(task.get("required_changed_files", [])) - set(changed))
    errors.extend(f"required file unchanged: {rel}" for rel in missing)
    return sorted(changed), errors


def apply_patch_response(
    repo: Path, task: dict[str, Any], response: str
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    start = response.find(PATCH_START)
    end = response.find(PATCH_END, start + len(PATCH_START)) if start >= 0 else -1
    if start < 0 or end < 0:
        return [], ["response contained no complete patch block"]
    if (response[:start] + response[end + len(PATCH_END) :]).strip():
        errors.append("response contained text outside patch block")
    patch_text = response[start + len(PATCH_START) : end].strip() + "\n"
    paths: set[str] = set()
    for line in patch_text.splitlines():
        if not line.startswith(("--- ", "+++ ")):
            continue
        raw = line[4:].split("\t", 1)[0].strip()
        if raw == "/dev/null":
            continue
        rel = raw[2:] if raw.startswith(("a/", "b/")) else raw
        safe_target(repo, rel)
        paths.add(rel)
    if not paths:
        errors.append("patch contained no file paths")
        return [], errors
    allowed = set(task["allowed_files"])
    disallowed = sorted(paths - allowed)
    errors.extend(f"disallowed file: {rel}" for rel in disallowed)
    if errors:
        return [], errors

    # Model-generated hunk line numbers are often stale. Apply transactionally by
    # exact old-content matching while retaining strict path allowlisting.
    file_hunks: dict[str, list[list[str]]] = {}
    current_file: str | None = None
    current_hunk: list[str] | None = None
    for line in patch_text.splitlines():
        if line.startswith("+++ "):
            raw = line[4:].split("\t", 1)[0].strip()
            current_file = raw[2:] if raw.startswith("b/") else raw
            current_hunk = None
        elif line.startswith("@@"):
            if current_file is None:
                return [], ["patch hunk appeared before a target file"]
            current_hunk = []
            file_hunks.setdefault(current_file, []).append(current_hunk)
        elif current_hunk is not None:
            if line.startswith("\\ No newline at end of file"):
                continue
            if line[:1] in {" ", "+", "-"}:
                current_hunk.append(line)

    if not file_hunks:
        return [], ["patch contained no hunks"]
    proposed: dict[str, str] = {}
    for rel, hunks in file_hunks.items():
        target = safe_target(repo, rel)
        content = target.read_text(encoding="utf-8")
        for hunk in hunks:
            old_lines = [line[1:] for line in hunk if line.startswith((" ", "-"))]
            new_lines = [line[1:] for line in hunk if line.startswith((" ", "+"))]
            old_block = "\n".join(old_lines) + "\n"
            new_block = "\n".join(new_lines) + "\n"
            if old_block == new_block:
                continue
            count = content.count(old_block)
            if count != 1:
                return [], [
                    f"patch hunk expected one exact match in {rel}, found {count}"
                ]
            content = content.replace(old_block, new_block, 1)
        proposed[rel] = content

    changed = []
    for rel, content in proposed.items():
        target = safe_target(repo, rel)
        if target.read_text(encoding="utf-8") != content:
            target.write_text(content, encoding="utf-8", newline="\n")
            changed.append(rel)
    changed.sort()
    missing = sorted(set(task.get("required_changed_files", [])) - set(changed))
    errors.extend(f"required file unchanged: {rel}" for rel in missing)
    return changed, errors


def diff_stats(before: dict[str, bytes], after: dict[str, bytes]) -> dict[str, int]:
    added = deleted = binary_changed = 0
    for rel in sorted(set(before) | set(after)):
        before_bytes = before.get(rel, b"")
        after_bytes = after.get(rel, b"")
        if before_bytes == after_bytes:
            continue
        try:
            before_text = before_bytes.decode("utf-8")
            after_text = after_bytes.decode("utf-8")
        except UnicodeDecodeError:
            binary_changed += 1
            continue
        lines = difflib.ndiff(
            before_text.splitlines(), after_text.splitlines()
        )
        for line in lines:
            if line.startswith("+ "):
                added += 1
            elif line.startswith("- "):
                deleted += 1
    return {
        "lines_added": added,
        "lines_deleted": deleted,
        "binary_files_changed": binary_changed,
    }


def validate(repo: Path, commands: list[list[str]], timeout: int) -> list[dict[str, Any]]:
    results = []
    for argv in commands:
        argv = [sys.executable if item == "{python}" else item for item in argv]
        started = time.perf_counter()
        completed = subprocess.run(
            argv,
            cwd=repo,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        results.append(
            {
                "argv": argv,
                "exit_code": completed.returncode,
                "wall_seconds": time.perf_counter() - started,
                "stdout": completed.stdout,
                "stderr": completed.stderr,
            }
        )
    return results


def run_task(
    task: dict[str, Any], run_root: Path, args: argparse.Namespace
) -> dict[str, Any]:
    repo = run_root / task["id"] / "repo"
    source_commit = None
    if "fixture" in task:
        shutil.copytree(ROOT / task["fixture"], repo)
    elif task.get("source", {}).get("kind") == "git":
        if args.source_repo is None:
            raise ValueError(f"task {task['id']} requires --source-repo")
        source_commit = materialize_git_repo(args.source_repo, task["source"], repo)
    else:
        raise ValueError(f"task {task['id']} has no supported source")
    apply_setup_replacements(repo, task.get("setup_replacements", []))
    before = snapshot(repo)
    prompt = build_prompt(task, repo)
    response, timing = request_completion(
        args.endpoint, args.model, prompt, task.get("max_tokens", 1024), args.timeout
    )
    task_dir = repo.parent
    (task_dir / "response.txt").write_text(response, encoding="utf-8")

    errors: list[str] = []
    changed: list[str] = []
    validations: list[dict[str, Any]] = []
    if task["kind"] == "edit":
        if task.get("response_format") == "patch":
            changed, errors = apply_patch_response(repo, task, response)
        else:
            changed, errors = apply_response(repo, task, response)
        for rel, terms in task.get("required_file_terms", {}).items():
            lowered = safe_target(repo, rel).read_text(encoding="utf-8").lower()
            errors.extend(
                f"{rel} missing required term: {term}"
                for term in terms
                if term.lower() not in lowered
            )
        validations = validate(repo, task.get("validation", []), args.timeout)
    else:
        lowered = response.lower()
        errors.extend(
            f"missing required term: {term}"
            for term in task.get("required_terms", [])
            if term.lower() not in lowered
        )

    after = snapshot(repo)
    passed = not errors and all(item["exit_code"] == 0 for item in validations)
    result = {
        "task_id": task["id"],
        "kind": task["kind"],
        "model": args.model,
        "endpoint": args.endpoint,
        "source_commit": source_commit,
        "passed": passed,
        "compliance_errors": errors,
        "changed_files": changed,
        "diff": diff_stats(before, after),
        "timing": timing,
        "validation": validations,
    }
    (task_dir / "result.json").write_text(
        json.dumps(result, indent=2) + "\n", encoding="utf-8"
    )
    return result


def main() -> int:
    args = parse_args()
    tasks = load_tasks(args.manifest)
    selected = tasks if args.all else [task for task in tasks if task["id"] == args.task]
    if not selected:
        print(f"unknown task: {args.task}", file=sys.stderr)
        return 2
    stamp = dt.datetime.now().astimezone().strftime("%Y%m%d-%H%M%S")
    run_root = ROOT / ".runs" / stamp
    run_root.mkdir(parents=True)
    results = []
    for task in selected:
        print(f"running {task['id']}...", flush=True)
        try:
            result = run_task(task, run_root, args)
        except Exception as exc:  # Keep suite-level evidence when one task fails.
            result = {"task_id": task["id"], "passed": False, "error": str(exc)}
        results.append(result)
        print(f"  {'PASS' if result.get('passed') else 'FAIL'}")
    summary = {
        "created_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "model": args.model,
        "endpoint": args.endpoint,
        "passed": sum(bool(item.get("passed")) for item in results),
        "total": len(results),
        "results": results,
    }
    (run_root / "summary.json").write_text(
        json.dumps(summary, indent=2) + "\n", encoding="utf-8"
    )
    print(f"summary: {summary['passed']}/{summary['total']} passed")
    print(f"results: {run_root}")
    return 0 if summary["passed"] == summary["total"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
