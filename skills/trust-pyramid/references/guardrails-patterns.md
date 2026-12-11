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
      "file-size": 1,
      "suppression": 2,
      "comment-hygiene": 3
    }
  }
}
```

**Ratchet semantics:**
- Any file **absent** from `rules` has an implicit ceiling of `0` for every ratcheted rule.
- Any rule **absent** under an existing file has an implicit ceiling of `0`.
- `observed > baseline` -> **FAIL** with actionable error message.
- `observed < baseline` -> **PASS** (and print a reminder to run `--update-baseline` to lock in the improvement — or auto-prune dead zero entries when updating).
- **Hard rules (architecture boundaries)** are **never** stored in `guardrails-baseline.json`. Any architecture violation fails unconditionally, and `--update-baseline` **must exit non-zero and refuse to write** while any architecture violation exists.

---

## 2. CI Baseline Monotonicity Check

Local `--update-baseline` lets developers and agents shrink debt cleanly, but an agent could misuse it to ratchet *up*. Enforce monotonicity in CI by comparing the PR's `guardrails-baseline.json` against the base branch:

1. Load base JSON via `git show origin/<base>:guardrails-baseline.json` (treat missing file on initial adoption PR as `{}`).
2. Load current `guardrails-baseline.json`.
3. Fail CI if:
   - any file/rule count in current is **greater** than in base, OR
   - a new file key appears in current that did not exist in base (unless explicitly re-mapped during a pure file rename with matching decrease in the old path and human review).
4. Pair with `CODEOWNERS` / one-way-door CI triggers on `guardrails-baseline.json` and `scripts/check-guardrails*`.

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

If a project genuinely needs a rare suppression, allow it **only** when accompanied by an explicit reason token (e.g., `// WHY:` or `// SAFETY:` or tracked issue ID `#123`) and require human review on the PR.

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
