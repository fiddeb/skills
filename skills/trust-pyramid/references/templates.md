# Ready-to-Adapt Templates

Adapt each template to the target repository's real paths and commands. Remove every placeholder and every optional line that does not apply.

## Contents

- 1. `AGENTS.md` Template (Target: < 80 lines)
- 2. `docs/FEATURE_MAP.md` Template (Target: 1 page)
- 3. `scripts/verify-runtime` Contract & `summary.json`
- 4. Deterministic One-Way-Door Rules (`CODEOWNERS` + CI Path Filter)
- 5. Clean-Context Builder -> Verifier Handoff (PR Description Snippet)
- 6. Throwaway Migration Skill Template (Delete at Baseline `0`)

---

## 1. `AGENTS.md` Template (Target: < 80 lines)

```markdown
# [PROJECT_NAME] — agent instructions

## Documentation map (progressive disclosure)

Read only the canonical docs relevant to your task before editing:
- Product flows and verification commands: `docs/FEATURE_MAP.md`
- System architecture and boundaries: `docs/ARCHITECTURE.md`
<!-- Include optional module docs ONLY if those files exist in this repo: -->
- Persisted formats and compatibility contracts: `docs/PERSISTENCE.md`
- Performance and profiling protocol: `docs/PROFILING.md`

## Workflow and verification

- Run `[CHECK_CMD]` (format, lint, typecheck, guardrails) and targeted unit tests after each task group.
  Keep the inner loop green before running production builds, E2E/browser suites, or benchmarks.
- Turn repeated corrections into deterministic checks (`scripts/check-guardrails.*`, linter rules,
  property tests) instead of expanding this file.
- Fix root causes instead of adding lint/type suppressions, skipped tests, or inflating `guardrails-baseline.json`.
- Use `docs/FEATURE_MAP.md` and `[VERIFY_RUNTIME_CMD]` for live verification alongside `[TEST_CMD]`.
- Changes touching one-way-door paths (migrations, auth/billing, public contracts, dependencies,
  or guardrail/CI/test-harness files) require the full outer gate, clean-context review, and human sign-off.
<!-- Include ONLY if Module A (Performance) is active: -->
- Run wall-clock/CPU benchmarks serially on a quiet host (load average below core count) using median
  of alternating runs, with explicit unit, percentile, workload, and measurement window.

## Triage when an existing test fails

When an existing test fails after a behavioral, algorithmic, or resource-footprint change:
1. Trace the exact observed error or value back to its source line before editing any test.
2. Search sibling modules (serialization, configuration, validation, API handlers) for hardcoded
   constants and altered error precedence — stale constants and broken error contracts are code bugs,
   not stale tests.
3. Update an existing test only when it asserts an intentionally superseded design assumption and
   system invariants are verified; add a test for the new boundary alongside it.
4. If a design formula conflicts with a quantitative requirement, stop and escalate the conflict
   with concrete measurements instead of weakening tests or silently bending the contract.

## Documentation and artifact hygiene

- Update existing canonical `docs/` when product behavior changes. Avoid leaving behind ad-hoc
  Markdown reports, checkpoint journals, or write-ups unless explicitly requested.
- Write raw logs, profiles, and verification outputs to Git-ignored `tmp/runs/<run>/` (such as
  `summary.json`), and put concise verification handoff notes in the PR description.
```

---

## 2. `docs/FEATURE_MAP.md` Template (Target: 1 page)

```markdown
# Feature Map & Verification Commands

## Verification commands

- **Fast inner check:** `[CHECK_CMD]`
- **Unit / integration tests:** `[TEST_CMD]`
- **Live runtime verification:** `[VERIFY_RUNTIME_CMD]`
- **End-to-end suite (if any):** `[E2E_CMD]`

## User flows & critical invariants

| Flow / Screen | Primary Module | Public APIs / Commands | Critical User Invariants |
| :--- | :--- | :--- | :--- |
| [e.g. User sign-up & login] | `src/auth/` | `POST /api/auth/login` | Passwords hashed; expired tokens rejected with 401 |
| [e.g. Create & export order] | `src/orders/` | `POST /api/orders`, `GET /api/orders/:id/export` | Totals match line-item sum; export round-trips losslessly |
| [e.g. CLI batch import] | `src/cli/import` | `app import <file>` | Atomic rollback on invalid row; non-zero exit on error |
```

---

## 3. `scripts/verify-runtime` Contract & `summary.json`

Implement `scripts/verify-runtime.*` in the repository's native scripting runtime (Node/TS, Python, Bash, Go, Rust) with these exact invariants:

1. **Build or target the real artifact** (not mocked unit handlers).
2. **Isolate runtime state:** create a unique temp directory under `tmp/runs/<timestamp>/` and bind the app to an **ephemeral port (`0` or dynamically probed free port)**.
3. **Guaranteed teardown (`trap` / `try...finally`):** send `SIGTERM`, poll up to a hard timeout (e.g., 5s), then send `SIGKILL` to the process group so zero zombie processes leak even on test failure.
4. **Realistic end-to-end flow:** readiness check -> write/ingest data -> read back via public API/CLI -> exercise state transition & error path -> verify clean state.
5. **Write machine-readable `tmp/runs/<run>/summary.json`:**

```json
{
  "runId": "2026-01-15T10-20-30Z",
  "commit": "abc1234",
  "status": "pass",
  "durationMs": 1840,
  "checks": [
    { "name": "health-ready", "status": "pass", "durationMs": 210 },
    { "name": "create-and-read-roundtrip", "status": "pass", "durationMs": 430 },
    { "name": "invalid-input-rejected", "status": "pass", "durationMs": 95 }
  ],
  "artifacts": {
    "serverLog": "tmp/runs/2026-01-15T10-20-30Z/server.log"
  }
}
```

---

## 4. Deterministic One-Way-Door Rules (`CODEOWNERS` + CI Path Filter)

Adapt paths to the repository's real layout. Any PR touching these paths requires the full outer gate, clean-context verifier review, and explicit human approval:

```text
# .github/CODEOWNERS — one-way-door paths
# Persisted schemas & migrations
/migrations/                    @org/maintainers
/prisma/schema.prisma           @org/maintainers

# Auth, billing, secrets & public contracts
/src/auth/                      @org/maintainers
/src/billing/                   @org/maintainers
/openapi*                       @org/maintainers

# Dependencies & lockfiles
package.json                    @org/maintainers
pnpm-lock.yaml                  @org/maintainers
Cargo.toml                      @org/maintainers
Cargo.lock                      @org/maintainers
pyproject.toml                  @org/maintainers
uv.lock                         @org/maintainers
go.mod                          @org/maintainers
go.sum                          @org/maintainers

# Verification harness & CI (anti-gaming protection)
/scripts/check-guardrails*      @org/maintainers
/guardrails-baseline.json       @org/maintainers
/.github/workflows/             @org/maintainers
```

In CI, pair path filtering (e.g., `dorny/paths-filter` or `git diff --name-only origin/$BASE...HEAD`) with two jobs:
- **Fast gate (all PRs):** `check` + baseline monotonicity check + unit/integration tests + `verify-runtime`.
- **Full outer gate (triggered automatically when any one-way-door path matches or tests are deleted):** production build + E2E suite + security audit + required clean-context verifier & human review.

---

## 5. Clean-Context Builder -> Verifier Handoff (PR Description Snippet)

```markdown
## Summary
- **Touched flows (from `docs/FEATURE_MAP.md`):** ...
- **Risk class:** Two-way door | One-way door *(auto-flagged by CI paths: ...)*

## Verification evidence
- `[CHECK_CMD]`: pass
- `[TEST_CMD]`: pass
- `[VERIFY_RUNTIME_CMD]`: pass (`tmp/runs/<run>/summary.json`)
- **Edge cases / invariants verified:** ...
```

The clean-context Verifier inspects the git diff, linked spec/issue, test assertions, and verification summary directly rather than taking the Builder's narrative on trust.

---

## 6. Throwaway Migration Skill Template (Delete at Baseline `0`)

Place under `.agents/skills/migrate-<rule-name>/SKILL.md` while burning down legacy debt, then **delete the entire folder** once `guardrails-baseline.json` hits `0` for that rule:

````markdown
---
name: migrate-<rule-name>
description: Temporary migration guide for clearing `<rule-name>` entries from guardrails-baseline.json. Delete this skill once the baseline count reaches 0.
---

# Migrate `<rule-name>` (Throwaway — delete at 0)

## Target pattern
Replace `<legacy anti-pattern>` with `<idiomatic target pattern>`.

### Before
```<lang>
// concrete legacy snippet from this repo
```

### After
```<lang>
// concrete idiomatic replacement preserving error handling and public signatures
```

## Process
1. Pick 1–3 files from `guardrails-baseline.json` with `<rule-name> > 0`.
2. Refactor using the exact target pattern (preserve public contracts and error propagation).
3. Run `[CHECK_CMD]`, update the baseline via `--update-baseline`, and run `[TEST_CMD]`.
4. Confirm the `<rule-name>` count strictly decreased. When total `<rule-name>` entries reach `0`, delete this skill folder in the final PR.
````
