---
name: trust-pyramid
description: Audit, harden, or garden any software repository with the Inverted Trust Pyramid (deterministic guardrails, verification gates, and thin AGENTS.md). Use when making a repo agent-ready, setting up ratcheted lints/architecture boundaries/verify-runtime, or turning a repeated agent correction into a deterministic check.
---

# Trust Pyramid

Harden a repository so writing correct code is the path of least resistance for AI agents and humans alike: put ~70% of enforcement in deterministic checks (Layer 1), ~25% in automated/independent verification (Layer 2), and ~5% in a thin prose index (Layer 3).

## Choose mode first

Select the single branch matching the user's request:

- **Audit** *(default whenever no stage is explicitly approved yet)*: inspect the repository read-only, determine current maturity (**Stage 0–4**), identify applicable Optional Modules, and propose the single next Stage.
- **Apply** *(only one Stage per run, after user confirmation or explicit request)*: implement **Stage 1**, **Stage 2**, or **Stage 3**.
- **Garden** *(on an already-hardened repository)*: convert a manual correction into a deterministic check, burn down `guardrails-baseline.json`, and delete superseded prose from `AGENTS.md`.

Reuse the repository's existing build tools, linters, CI, and conventions before adding new tooling. Keep every check fast and incremental. Evaluation scenarios for this skill live in `evals/evals.json`; read them only when testing or changing this skill.

---

## Mode 1: Audit (read-only)

1. Inventory every source root, workspace/package manifest, lockfile, toolchain pin, linter/formatter/typechecker config, test runner, CI workflow, `CODEOWNERS`, and existing `AGENTS.md` / `CLAUDE.md` / `docs/`.
2. Assess current coverage across the three layers and classify maturity (**Stage 0** = none, **Stage 1** = deterministic base, **Stage 2** = verification & risk gates, **Stage 3** = thin prose & property invariants, **Stage 4** = active gardening).
3. Check whether any Optional Domain Module applies using the Adopt/Skip table in [`references/optional-modules.md`](references/optional-modules.md) (latency/benchmarking SLAs, persisted schemas/wire protocols, or high-stakes concurrent/distributed state machines). Skip modules without concrete evidence in the codebase.
4. Present a concise gap table (already covered vs. missing) and a scoped plan for the **single highest-leverage next Stage**.

**Done when:** every source root, CI workflow, and existing doc/config is accounted for; zero repository files are modified; and the user has an explicit go/no-go plan for one Stage.

---

## Mode 2: Apply (one Stage per run)

Copy this checklist into the response and tick items as they complete:

```
Stage run:
- [ ] Read the references listed for this Stage
- [ ] Complete each numbered step
- [ ] Verify every "Done when" condition; fix and re-run until green
```

### Stage 1: Deterministic Foundations (Layer 1)

Read [`references/stacks.md`](references/stacks.md) (only the section(s) matching detected stacks) and [`references/guardrails-patterns.md`](references/guardrails-patterns.md).

1. Pin toolchain versions if unpinned and wire a single fast unified check command (`make check`, `npm run check`, `just check`, etc.) running format, strict lint, typecheck/compiler, security checks, and guardrails.
2. Harden production lints/compiler checks to hard errors while keeping test code ergonomic.
3. Enforce 2–4 hard architecture boundaries across all source roots using a real AST/ecosystem analyzer where available, falling back to a lightweight script only where none exists.
4. Implement `scripts/check-guardrails.*` and `guardrails-baseline.json` ratcheting:
   - suppression directives & skipped tests (`new = 0`),
   - signal-preserving comment hygiene (preserve doc/rationale comments; block commented-out code, orphan task markers, and divider banners),
   - cohesive file-size cap (~500 lines for new production code, with explicit exclusions),
   - 1–2 stack-specific nuance-sensitive API bans with actionable root-cause fix messages.
5. Add unit tests (`scripts/check-guardrails.test.*`) and a CI baseline-monotonicity check against the base branch so PRs can never inflate `guardrails-baseline.json`.
6. Generate the initial baseline and run the unified check command.

**Done when:** unified `check` passes green on the repo, baseline is deterministic and clean, and guardrail self-tests prove every rule goes **red** on a violation (including suppression escape hatches and blocked `--update-baseline` under architecture violations).

### Stage 2: Verification Engine & Deterministic Risk Gates (Layer 2)

Read [`references/templates.md`](references/templates.md).

1. Create a 1-page user-perspective `docs/FEATURE_MAP.md` listing the exact verification commands and every user flow with its primary module, public interfaces, and critical invariants.
2. Implement `scripts/verify-runtime.*` starting the real built app on ephemeral ports/storage, exercising an end-to-end flow, shutting down cleanly (`SIGTERM` -> timeout -> `SIGKILL`), and writing `tmp/runs/<run>/summary.json`. Add `tmp/runs/` to `.gitignore`.
3. Enforce hermetic test hygiene (ban `sleep()` synchronization, isolate state, inject clocks/seeds where needed).
4. Wire deterministic CI path rules and `CODEOWNERS` classifying **one-way doors** mechanically (migrations/persisted schemas, auth/billing/secrets, public contracts, dependency/lockfile changes, and guardrail/CI/linter/test-harness edits) separately from fast **two-way-door** merges.

**Done when:** `verify-runtime` runs end-to-end against the real build, writes valid `tmp/runs/<run>/summary.json`, leaves zero stray processes or untracked artifacts, and every protected path category is wired in CI/`CODEOWNERS`.

### Stage 3: Thin Prose, Clean-Context Independence & Core Invariants (Layer 3 + Invariants)

Read [`references/templates.md`](references/templates.md). Read [`references/optional-modules.md`](references/optional-modules.md) **only** if the audit confirmed an applicable module.

1. Write or prune `AGENTS.md` to strictly **under 80 lines** as a progressive-disclosure index into existing canonical `docs/` plus core workflow, red-test triage, and artifact hygiene rules. Omit every optional module line that does not apply.
2. Document the clean-context Builder -> Verifier handoff package (diff + spec + `tmp/runs/<run>/summary.json` + PR summary) in the PR template or workflow docs.
3. Add 3–5 targeted property-based tests (using the stack's library from [`references/stacks.md`](references/stacks.md)) covering the highest-cost invariants (round-trip serialization, idempotence, budgets/permissions, atomic rollback).
4. Apply only confirmed Optional Domain Modules from [`references/optional-modules.md`](references/optional-modules.md).

**Done when:** `AGENTS.md` is strictly under 80 lines, every file path referenced in it exists, zero inapplicable optional modules appear, and the full `check` + test suite + new property tests pass green.

---

## Mode 3: Garden (Continuous Hardening)

Read [`references/guardrails-patterns.md`](references/guardrails-patterns.md) (and the throwaway migration skill section of [`references/templates.md`](references/templates.md) when burning down legacy debt).

1. **Correction -> deterministic rule:** Given a bug or repeated manual agent correction, encode it at the lowest reliable layer (compiler/linter rule -> AST boundary -> guardrail check -> property test). Prove the new check goes **red** on the failure pattern before fixing it.
2. **Burn down legacy baseline safely:** When clearing `guardrails-baseline.json` entries across multiple files, pair the ratchet with a temporary **throwaway migration skill** showing the exact idiomatic target pattern; delete the skill as soon as that category reaches `0`.
3. **Prune prose & reconcile docs:** Delete any sentence from `AGENTS.md` now enforced mechanically, and reconcile `docs/FEATURE_MAP.md` with current routes/commands/invariants.
4. **Autonomous gardening bounds (if scheduling background jobs):** Restrict scheduled gardening PRs strictly to two-way-door changes, cap open bot PRs at 2–3 simultaneously, and require green CI before merge.

**Done when:** the target failure class is caught mechanically, `check` and tests pass green, `guardrails-baseline.json` has strictly fewer or equal violations than before, and superseded prose is deleted.
