# Guardrails & Ratcheting Patterns

Reference for designing, implementing, and testing `scripts/check-guardrails.*` and `guardrails-baseline.json`.

## Contents

- 1. Baseline JSON Schema (`guardrails-baseline.json`)
- 2. CI Baseline Monotonicity Check
- 3. Anti-Gaming Rules (Suppressions & Skipped Tests)
- 4. Signal-Preserving Comment Hygiene
- 5. Cohesive File-Size Cap (~500 Lines)
- 6. Actionable Error Message Contract
- 7. Minimum Self-Test Matrix (`scripts/check-guardrails.test.*`)

---

## 1. Baseline JSON Schema (`guardrails-baseline.json`)

Keep the baseline deterministic (sorted keys, 2-space indent, trailing newline) so diffs stay clean and reviewable:

```json
{
  "version": 1,
  "rules": {
    "src/legacy/billing.ts": {
      "comment-hygiene": 3,
      "file-size": 1,
      "suppression": 2
    }
  }
}
```

**Ratchet semantics**

- Compare each file and rule separately. An absent pair in a valid baseline has a zero allowance. Reject duplicate keys, unsafe or ambiguous paths, unsupported versions and anything other than nonnegative integer counts.
- Measure actual debt. For a 500-line cap, a 501-line file carries 1 excess line and a 600-line file carries 100. Counting both as one violation would hide growth.
- Fail above the ceiling. At or below it, require a separate check for new suppression and skip sites. Removing one does not buy another. Compare parsed occurrences against the base using the rule and affected code with occurrence counts, accounting for line moves. Escalate ambiguous matches.
- Architecture is a hard failure, even in old code. Never enter it in a baseline. `--update-baseline` must refuse to write on hard violations, any increase, incomplete scans or invalid inputs. After a successful scan, shrink to observed counts atomically, prune zero entries and verify that a second run produces no diff.

---

## 2. CI Baseline Monotonicity Check

Use an immutable base revision supplied by the trusted review system. Compare like-for-like snapshots and verify scan coverage across source roots. The proposed change must not control both the policy and the verdict.

| State at the trusted base | Required action |
| --- | --- |
| Valid baseline exists | Read it from that revision. Measure actual debt on both snapshots. Reject deletion, replacement by a fresh baseline or unexplained rule removal. |
| Base tree verified, file genuinely absent, first adoption requested | Run the same reviewed rules on the unchanged base and candidate in isolation. Use the base findings as the initial ceiling. Propose only surviving legacy entries, subject to independent review and human approval. A clean new project starts at zero. |
| Base unavailable, scan incomplete, file unreadable or malformed | Block the comparison. Preserve the existing file. Obtain the missing input before claiming success. |

1. For every file/rule pair in either snapshot require `observed <= proposed <= recorded` and `observed <= measured_base`. On first adoption use the measured base as the recorded ceiling and propose exactly the surviving counts. Verify deleted paths are actually gone. A pure rename can carry debt only with verified identity, explicit review and removal of the old entry.
2. Reject a new forbidden site even if counts balance. Example — replacing an old suppression of a legacy adapter with a suppression on a new payment call fails at `1 -> 1`.
3. Keep the comparison and its required status under trusted control. Protect the baseline, scanner, configuration, exclusions, tests, ownership and workflow definitions. A changed checker must not approve its own relaxation.

---

## 3. Anti-Gaming Rules (Suppressions & Skipped Tests)

Ratchet (`new = 0`) escape hatches that silence errors instead of fixing root causes:

- **Lint / type suppressions:**
  - TS/JS: `eslint-disable`, `biome-ignore`, `@ts-ignore`, `@ts-expect-error`, `@ts-nocheck`, `\bas\s+any\b`
  - Rust: `#\[allow\((clippy::|unused|dead_code|warnings)` (outside explicit test modules)
  - Python: `#\s*type:\s*ignore`, `#\s*noqa`, `#\s*pyright:\s*ignore`
  - Go: `//nolint`
  - JVM/.NET: `@SuppressWarnings`, `#pragma warning disable`
- **Skipped tests:**
  - TS/JS: `\b(it|test|describe)\.skip\b`, `\bx(it|test|describe)\b`
  - Rust: `#\[ignore\]`
  - Python: `@pytest\.mark\.skip`
  - Go: `t\.Skip\(`
  - JVM/.NET: `@Disabled`, `@Ignore`, `[Fact(Skip`

These examples identify constructs. Use syntax-aware rules where possible so strings and documentation do not count as code. A reason or ticket documents a proposed exception. Only an explicit, reviewed project exception can authorize one. Keep it narrowly scoped and separate from the debt baseline.

---

## 4. Signal-Preserving Comment Hygiene

Target noisy agent comment patterns without destroying load-bearing documentation:

- **Always preserve (exempt from noise checks):**
  - Public API doc comments (`///`, `//!`, `/** ... */`, Python module/class/function docstrings).
  - Machine/legal markers (`// SAFETY:`, `// SPDX-License-Identifier:`).
  - Tagged rationale comments explaining non-obvious invariants or upstream constraints (`// WHY:`, `// INVARIANT:`, `// WORKAROUND(#<id>):`).
- **Block / ratchet mechanically:**
  - Commented-out code blocks (heuristic: consecutive comment lines containing code syntax like `;`, `{`, `}`, `=`, `return `, `import `, `fn `, `def `).
  - Orphan task markers (`TODO`, `FIXME`, `HACK`, `XXX`) lacking an issue/ticket reference (e.g., require `TODO(#123):` or `TODO(PROJ-123):`).
  - Decorative divider banners (`// ======`, `# ------`).

---

## 5. Cohesive File-Size Cap (~500 Lines)

- Apply to production source files (default cap: `500` lines; adjust to `400–600` to fit idiomatic language verbosity).
- **Explicitly exclude:**
  - Generated files (`*.gen.*`, `*.pb.*`, `generated/`, `dist/`, `build/`, files with `@generated` / `DO NOT EDIT` header),
  - Database migrations (`migrations/`), OpenAPI/GraphQL/Protobuf schemas,
  - Pure static lookup/fixture/localization data tables,
  - Test files (unless tests themselves are becoming unmaintainable monoliths).
- **Required error message guidance:**
  ```text
  [file-size] src/orders/processor.ts has 542 lines (max 500).
  Split along cohesive domain responsibilities (e.g., validation, pricing, persistence ports) — do not dump overflow into generic *_helpers or *_part2 files.
  ```

---

## 6. Actionable Error Message Contract

Every guardrail failure must act as just-in-time context in three parts:

```text
[<rule-tag>] <relative-path>:<line>: <exact violation>.
<exact root-cause fix and target module/abstraction to use instead>
```

Example:
```text
[architecture] src/domain/billing.ts:4: domain/ imports src/transport/http/client.ts.
Pass plain data or a port interface from the transport layer instead of importing HTTP code into domain/.
```

---

## 7. Minimum Self-Test Matrix (`scripts/check-guardrails.test.*`)

Never ship a guardrail script without proving every rule actually goes **red**. Run tests against isolated temporary fixture directories covering at minimum:

1. **Clean fixture passes** with empty baseline.
2. **Every architecture boundary rule fails** when a forbidden import is added (and fails even if baseline exists).
3. **`--update-baseline` refuses to run** (non-zero exit, file unchanged) when an architecture violation is present.
4. **Suppression & skipped-test escape hatches fail** in new files (`new = 0`).
5. **Comment hygiene:** preserves doc comments and `// WHY:` / `// SAFETY:`, fails on commented-out code and orphan `TODO`.
6. **File-size cap:** fails above threshold on production code, respects exclusions (generated files, migrations).
7. **Ratchet behavior:** passes at exact baseline count, fails at `baseline + 1`, passes and shrinks baseline on `--update-baseline` at `baseline - 1`.
8. **CI monotonicity check:** fails if a candidate baseline increases any count or adds a new non-zero file entry compared to base.
9. **First adoption:** existing debt on a known base can be proposed, new debt cannot. A failed fetch, invalid JSON or a missing candidate baseline must never open the adoption path.
10. **Equal totals:** swapping suppression sites, moving an allowance between files or growing an already oversized file fails. A genuine reduction is idempotent and a rejected update leaves the original bytes intact.
11. **Stale ceiling:** after debt falls from 2 to 1 without a baseline edit, an unrelated change at 1 passes. Returning to 2 fails even if the recorded limit still says 2.
