# Ready-to-Adapt Templates

These are defaults. Match the repository’s actual paths, tools and rules. Merge into existing files, preserving local permissions and stronger checks. Remove unused examples. The optional evidence checker requires the fields in §3.

## Contents

- 1. `AGENTS.md` Template (Target: < 80 lines)
- 2. `docs/FEATURE_MAP.md` Template (Target: 1 page)
- 3. Runtime evidence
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
<!-- Include optional docs only for applicable modules with existing files. -->
- Persisted formats and compatibility contracts: `docs/PERSISTENCE.md`
- Performance and profiling protocol: `docs/PROFILING.md`

## Workflow and verification

- Preserve local edits and identify the acceptance criteria before changing code.
- Run `[CHECK_CMD]` (format, lint, typecheck, guardrails) and targeted unit tests after each task group.
  Until both pass, defer runtime verification, production builds, E2E/browser suites and benchmarks.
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
  `summary.json`). Exclude secrets, personal data and production payloads.
- Report the tested revision, observed result and remaining risk. Distinguish local checks,
  independent review and human approval. A passing run alone grants no permission to publish.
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

Use the flow IDs below as required checks for the corresponding changes.

| Flow / Screen | Primary Module | Public APIs / Commands | Critical User Invariants |
| :--- | :--- | :--- | :--- |
| `login-expiry` Sign in | `src/auth/` | `POST /api/auth/login` | Passwords hashed; expired tokens rejected with 401 |
| `export-roundtrip` Create and export order | `src/orders/` | `POST /api/orders`, `GET /api/orders/:id/export` | Totals match line-item sum; export round-trips losslessly |
| `import-rollback` Import a batch | `src/cli/import` | `app import <file>` | Atomic rollback on invalid row; non-zero exit on error |
```

---

## 3. Runtime evidence

Implement `scripts/verify-runtime` with the project's native tools. Keep existing report formats if they capture equivalent evidence. Never fabricate missing fields to satisfy the helper.

1. Before execution, take the required check names from the acceptance criteria or trusted feature map. Have the caller assign a fresh run ID. Identify the exact artifact inputs independently of the report. Use a full commit ID for a clean, reproducible checkout. For local edits, use a SHA-256 digest of a deterministic manifest of the actual build inputs, including relevant untracked files, paths and contents. If inputs changed during the run, invalidate it.
2. Build or select the matching real artifact. Use a unique ignored run directory, synthetic data and isolated storage. For servers bind to loopback on port zero and wait for readiness with a deadline. Use fixed seeds and controlled clocks. Never point a write test at live data.
3. Exercise a public API, CLI or library entry point. Check a user-observable success, read-back and a failure invariant such as unchanged state after a rejected import. An exit code alone is insufficient.
4. In a finalizer shut down only processes created for this run. Allow graceful exit, then enforce a timeout and reap remaining children. Verify cleanup of temporary state on success, failure and cancellation. Retain only sanitized evidence.
5. Write `tmp/runs/<run>/summary.json` atomically after cleanup. Report missing results as `not_run`, unreliable ones as `inconclusive` and failed assertions as `fail`. Exit nonzero unless every required check ran, all reported checks passed and cleanup succeeded. A missing summary also blocks verification.

Example of a **failed** run. The export worked but an invalid import left a partial row.

```json
{
  "runId": "orders-42",
  "revision": "cc1658d056ea024edd27173f680932d256ad475a",
  "status": "fail",
  "cleanup": "pass",
  "checks": [
    { "name": "export-roundtrip", "status": "pass" },
    { "name": "import-rollback", "status": "fail" }
  ]
}
```

For this format run the read-only helper from the installed skill directory. Supply the actual command exit code and the caller's original expectations. Never derive them from the summary. Repeat `--require` for every required flow.

```sh
python3 scripts/check_runtime_evidence.py "$summary" \
  --run-id "$run_id" --revision "$revision" --exit-code "$runtime_exit" \
  --require export-roundtrip --require import-rollback
```

Exit 0 means the supplied values and all reported outcomes agree on success. Exit 1 rejects the evidence. Exit 2 indicates incorrect usage. The helper neither runs the application nor authenticates a report. Review the assertions, artifact origin and actual command output independently. With a native equivalent, also reject duplicate keys, duplicate check names, empty lists and missing flows.

---

## 4. Deterministic One-Way-Door Rules (`CODEOWNERS` + CI Path Filter)

Map these examples to real paths and confirmed owners. Protect all workspace roots. Preserve existing ownership and check which matching rule wins. If an owner is unknown, record the gap.

```text
# .github/CODEOWNERS — one-way-door paths
# Persisted schemas & migrations
/migrations/                    @org/maintainers
/prisma/schema.prisma           @org/maintainers

# Auth, billing, secrets & public contracts
/src/auth/                      @org/maintainers
/src/billing/                   @org/maintainers
/src/secrets/                   @org/maintainers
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
/scripts/verify-runtime*        @org/maintainers
/scripts/classify-risk*         @org/maintainers
eslint.config.*                 @org/maintainers
tsconfig*.json                  @org/maintainers
/.github/CODEOWNERS             @org/maintainers
/.github/workflows/             @org/maintainers
```

1. Use trusted base policy and a complete change set, including additions, deletions and both sides of renames. Inspect content for test removals, new skips, weaker assertions and changes outside named directories. For incomplete diffs, unknown base or uncertain classification, block the fast path.
2. Run the common gate for all changes. After the fast check and targeted tests pass, verify baseline monotonicity, unit/integration behavior and the real runtime. For protected changes add the production build, E2E and security checks. Require independent review for non-trivial changes and both independent review and human sign-off for protected changes.
3. Test a reversible edit, a nested lockfile, a move out of a protected directory, a deleted test inside a retained file and policy self-edits. Confirm the required host checks and owner approvals actually apply to the target branch. A proposed configuration can be locally tested while enforcement remains unknown.

---

## 5. Clean-Context Builder -> Verifier Handoff (PR Description Snippet)

Use this as a compact default in an existing review channel. Give the verifier access to the actual evidence through an authorized location. A local ignored path alone is insufficient for a remote reviewer. Leave a handoff locally if publishing is outside scope.

```markdown
## Change
- User outcome and acceptance criteria [link or exact requirement]
- Base and tested candidate [diff, revision or input digest]
- Affected flows and risk [classifier result, matched rules, gaps]

## Evidence
| Criterion | Command or check | Expected | Observed | Result | Run or artifact |
| --- | --- | --- | --- | --- | --- |
| [invariant] | [command] | [boundary] | [value or reason] | [result] | [link or path] |

## Decision
- Independent review [reviewer, outcome and evidence, or pending]
- Human approval [scope and record, pending or not required]
- Remaining risk, safe reversal and any decision needed [specific consequence]
```

The verifier starts from the requirement and diff in fresh context. Check boundary cases, test strength, harness changes, evidence provenance and the final candidate. Try a plausible counterexample. Record any mismatch and return it for correction. Recheck affected results and approvals after changes.

**Example for the failed import above**

> Export round-trip passed. A rejected import left one new row, violating atomicity. Run `orders-42` failed and cleanup succeeded. Hold release. Fix transaction rollback and rerun both flows before review.

---

## 6. Throwaway Migration Skill Template (Delete at Baseline `0`)

For repeated migrations in scope, use a temporary project guide such as `.agents/skills/migrate-<rule-name>/SKILL.md`. Avoid overwriting an existing skill. Retire only the temporary files you created once the measured debt and baseline for the rule reach zero.

````markdown
---
name: migrate-<rule-name>
description: Temporary migration guide for clearing `<rule-name>` entries from guardrails-baseline.json. Retire the temporary guide after verifying zero debt.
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
3. Run `[CHECK_CMD]` and `[TEST_CMD]`. After both pass, shrink via `--update-baseline` and rerun both on the final diff.
4. Confirm the `<rule-name>` count strictly decreased. When total `<rule-name>` entries reach `0`, remove the temporary guide and verify the final diff.
````
