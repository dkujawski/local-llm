# P17 local task routing policy

Date: 2026-08-22

## Model roles

- Default local worker: `qwen3.5:9b-q4_K_M`
- Fast auxiliary: `qwen2.5-coder:7b-instruct`
- Frontier subscription: planning, deep reasoning, ambiguity resolution, and
  medium- or high-complexity implementation
- Qwen2.5-Coder 14B: retained for comparison, not used in normal routing

## Eligible local issues

A Linear issue may be delegated to the local worker only when all of these are
true:

1. Complexity is explicitly marked low.
2. The requested behavior and acceptance criteria are unambiguous.
3. The affected component or file set is narrow.
4. An automated validation command is supplied or readily available.
5. The change is not security-sensitive, destructive, architectural, a data
   migration, or dependent on subtle concurrency behavior.

The frontier model should turn suitable work into self-contained issues that
name the relevant context, constraints, acceptance criteria, and validation.
The local worker implements the issue; it does not expand or reinterpret scope.

## Validation and escalation

All local edits require path restrictions, reviewable diffs, and automated
validation. A local result is not complete merely because a patch was emitted.

Escalate to the frontier model immediately when any of these occurs:

- the first validation failure;
- an unexpected or disallowed file change;
- ambiguity about intended behavior or acceptance criteria;
- a required change outside the issue's declared scope;
- discovery of security, migration, architectural, or concurrency implications.

Use the 7B auxiliary for quick explanations, test scaffolding, boilerplate, and
mechanical transformations when production-code reasoning is not the dominant
risk.
