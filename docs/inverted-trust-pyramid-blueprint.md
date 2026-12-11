# Blueprint: The Inverted Trust Pyramid for AI-Assisted Projects

> [!IMPORTANT]
> **Core Principle:** Do not rely on blind trust in AI agents — **invest in their environment** so that writing the right code becomes the path of least resistance. Whenever you have to correct an agent manually, turn that correction into a **deterministic check in code** first, rather than adding another sentence to an instruction file.

This blueprint is structured as a **Universal Core** (applicable to any new or existing software project, regardless of language or domain) plus **Optional Domain Modules** (Section 4) that you adopt only when your system needs them.

---

## 1. Architecture: The Inverted Trust Pyramid

Traditionally, teams allocate most of their quality effort at the top — lengthy prose guidelines and manual post-hoc code review — leaving only a thin base of automated enforcement. With AI agents, we **invert that allocation** into a foundation-heavy pyramid:

```mermaid
flowchart LR
    subgraph TRAD["Traditional (Top-Heavy)"]
        direction TB
        T3["Prose Guidelines & Manual Review (~70%)"]
        T2["Ad-Hoc Testing (~25%)"]
        T1["Basic Linting & Types (~5%)"]
        T3 --- T2 --- T1
    end

    subgraph INV["Inverted Trust Pyramid (Foundation-Heavy)"]
        direction TB
        L3["Layer 3: Thin Prose Layer (~5%)<br/>AGENTS.md (< 80 lines, progressive-disclosure index + judgment rules)"]
        L2["Layer 2: Automated & Independent Verification (~25%)<br/>FEATURE_MAP.md, verify-runtime, hermetic/property tests, clean-context verifier, deterministic risk gates"]
        L1["Layer 1: Deterministic Foundations (~70%)<br/>Pinned toolchain, strict types/lints, AST boundaries, anti-gaming ratchets, security checks, fast inner loop"]
        FB["Feedback Loop (Gardening)<br/>Human correction -> deterministic rule -> delete prose & shrink baseline"]

        L3 --> L2
        L2 --> L1
        L1 --> FB
        FB -.->|"Hardens environment"| L1
        FB -.->|"Strengthens invariants"| L2
    end

    TRAD ==>|"Invert effort"| INV
```

### Foundational Principle: The Codebase as a Garden
An AI agent generates code based on the patterns it observes in the repository. A single bad pattern — a silent shortcut, a suppressed lint, a leaky persistence abstraction, a 1,500-line god file — will rapidly be replicated across subsequent changes. The three layers below keep the codebase clean automatically so agents always have strong examples to follow.

---

## 2. Layer 1: Deterministic Foundations (Bottom — Universal Core)

Everything that can be verified mechanically by a compiler, linter, typechecker, or security scanner must be stopped **before** code ever reaches human review.

### 2.1 Toolchain, Compiler, Linter & Security Hardening

Enable hard errors (`deny` / `-D warnings` / `--strict`) for patterns that produce silent failures or half-finished code, while keeping test code ergonomic to write:

| Stack | Recommended Hard Checks | What It Eliminates |
| :--- | :--- | :--- |
| **Rust** | `unwrap_used = "deny"`, `undocumented_unsafe_blocks = "deny"`, `dbg_macro = "deny"`, `todo = "deny"`, `unimplemented = "deny"` in production code (allow `unwrap` in tests) + `clippy --all-targets --all-features -- -D warnings` | Unexpected panics in production, leftover placeholders, undocumented `unsafe` |
| **TypeScript / JS** | `strict: true`, `noUncheckedIndexedAccess: true`, strict linter/formatter (e.g., Biome or ESLint) treating warnings as errors | Weak typing, silent `undefined` bugs, dead code clutter |
| **Go** | `golangci-lint` (`errcheck`, `exhaustive`, `staticcheck`, `govet`, `nilerr`), `go test -race` | Ignored errors, data races, incomplete switches |
| **Python** | `ruff check` (strict rule sets) + `pyright --strict` or `mypy --strict` | Dynamic type errors, silent `except: pass`, mutable default arguments |
| **Java / Kotlin / C#** | Null-safety as errors, `ErrorProne` / `SpotBugs` / Roslyn analyzers as errors, `-Werror` | `NullPointerException`, unused return values, resource leaks |

**Universal environment & security baselines (every stack):**
- **Pinned toolchain & instant feedback:** Pin exact language/tool versions (`mise.toml`, `.tool-versions`, `rust-toolchain.toml`, `packageManager`, lockfiles) so agents never waste turns fighting environment drift. Wire LSP diagnostics or post-edit hooks into the agent harness so type and lint failures surface in milliseconds — even before running the inner-loop check command.
- **Deterministic security & supply-chain checks:** Run automated secret scanning (`gitleaks`), dependency vulnerability/license audits (`cargo-deny`/`cargo-audit`, `npm audit`, `pip-audit`), and static security rules (`semgrep` / SAST) in `check` or CI.

### 2.2 Ratcheted Guardrails (`check-guardrails` + `guardrails-baseline.json`)

> [!TIP]
> **Adopting strict rules on existing codebases without a rewrite:** Use a **ratchet**. Lock existing technical debt per file in a JSON baseline. All *new* code has a ceiling of `0`, existing files may never regress, and total debt can only shrink over time.

**Prefer real AST/ecosystem analyzers over hand-rolled regex parsers:** Regex-based import scanners break on multiline imports, barrel re-exports, path aliases (`@/*`), and workspace crates. Use battle-tested boundary tools where available — `dependency-cruiser` or `eslint-plugin-boundaries` (TS/JS), workspace crate visibility + `cargo-deny` (Rust), `import-linter` or `tach` (Python), `depguard` (Go), `ArchUnit` (JVM) — and keep a small custom glue script (`scripts/check-guardrails.*`) strictly for ratcheting, file-size caps, suppression budgets, and project-specific rules across **all** source roots.

1. **Hard architecture boundaries (never baseline-exempt):**
   - Directory or package structure enforces dependency direction mechanically:
     - `domain/` or `core/` must **never** import `transport/`, `http/`, `cli/`, or `ui/`.
     - Independent supporting modules must **never** import core domain storage internals.
     - Pure utility modules (`lib/` or `utils/`) must **never** import views or framework-specific components.
     - Presentational components (`ui/` or `primitives/`) must **never** import network or data-fetching clients.
   - The `--update-baseline` flag must **refuse to run** if any architecture violation exists.
2. **Anti-gaming & escape-hatch protection (critical):**
   - Under strict checks, agents routinely attempt to silence errors rather than fix root causes.
   - **Ratchet suppressions & skipped tests (`new = 0`):** Block new linter/type suppression directives (`eslint-disable`, `#[allow(...)]`, `@ts-ignore`, `@ts-expect-error`, `# type: ignore`, `# noqa`, `as any`) and skipped tests (`it.skip`, `#[ignore]`, `@pytest.mark.skip`). Require explicit justification markers or human sign-off for legitimate exceptions.
   - **Protect the harness itself:** Enforce baseline monotonicity in **CI against the base branch** (a PR may never increase counts in `guardrails-baseline.json`). Automatically classify edits to guardrail scripts, linter/compiler configs, CI workflows, or test deletions as **one-way doors** requiring human review.
3. **Signal-preserving comment hygiene:**
   - Agents frequently add noisy narration comments ("// Increment counter") and defensive apologies ("// Fallback just in case"), while genuine *why* explanations are invaluable to future humans and agents alike.
   - **Explicitly preserve:** Public API doc comments (`///`, JSDoc, docstrings), safety/license markers (`// SAFETY:`, `// SPDX-`), and tagged rationale comments explaining non-obvious invariants or external constraints (`// WHY:`, `// INVARIANT:`, `// WORKAROUND(#123):`).
   - **Mechanically block/ratchet:** Commented-out code blocks, orphan `TODO`/`FIXME`/`HACK` comments without a ticket/issue reference, and decorative banner dividers (`// ========`). Leave nuanced comment quality to the clean-context Verifier.
4. **Ban nuance-sensitive APIs in production and test code:**
   - Certain patterns require human nuance and routinely produce subtle bugs when generated automatically (e.g., uncontrolled side-effect hooks inside UI views, global mutable state, raw string interpolation in SQL/queries, `sleep()` for synchronization in tests).
   - Disallow them in regular code and direct fixes via the error message to the designated abstraction layer (e.g., `hooks/`, `adapters/`, `queries/`, test clock helpers).
5. **Cohesive file-size cap (~500 lines for new production code):**
   - Prevents monoliths that neither humans nor agents can modify safely.
   - **Define explicit exclusions** (generated files, schema/OpenAPI definitions, database migrations, pure lookup/data tables, and test suites where appropriate).
   - Error messages must explicitly instruct splitting along **cohesive domain/responsibility boundaries** — never dumping overflow into arbitrary `*_helpers` or `*_part2` files.
6. **Actionable error messages (critical):**
   - Every guardrail failure acts as just-in-time agent context and must state the **rule tag + exact violation + exact root-cause fix**:
     ```text
     [architecture] src/domain/billing.ts: domain module imports src/transport/http.
     Pass plain data or a port interface from the transport layer instead of importing HTTP code into domain/.
     ```
7. **Self-tested guardrails:**
   - Write unit tests (`scripts/check-guardrails.test.*`) proving that every rule fires on violations, suppression escape hatches are caught, and baseline updates fail whenever architecture violations exist.
8. **Paying down legacy debt with throwaway migration skills:**
   - Static ratchets stop *new* debt, but static rules alone can tempt agents into ugly shortcuts (swallowing errors, weakening types) just to clear an old baseline entry.
   - When burning down legacy debt file-by-file, pair the ratchet with a **temporary throwaway migration skill** demonstrating the exact idiomatic target pattern — then **delete the skill** as soon as the baseline reaches zero so it never becomes stale prose.

---

## 3. Layer 2: Automated & Independent Verification (Middle — Universal Core)

Once code compiles and passes guardrails, the verification layer proves the system behaves as intended — scaling agent throughput without sacrificing safety.

### 3.1 Two-Cadence & Deterministic Risk-Tiered Gates

```mermaid
flowchart LR
    T["Implement 1 task group"] --> IN["Inner loop (< 5–10s)<br/>Format + lint + typecheck + guardrails + targeted tests"]
    IN -->|"Red"| FIX["Structured red-test triage"]
    FIX --> IN
    IN -->|"Green"| NEXT{"More task groups?"}
    NEXT -->|"Yes"| T
    NEXT -->|"No"| DOOR{"Deterministic CI/path<br/>risk classification"}
    DOOR -->|"Two-way door<br/>(reversible)"| FAST["Fast gate<br/>Full unit/integration + verify-runtime -> merge"]
    DOOR -->|"One-way door<br/>(irreversible / high-impact)"| FULL["Full outer gate<br/>Prod build + verify-runtime + E2E + clean-context verifier + human sign-off"]
```

- **Fast inner loop before outer gate:** Keep the inner loop genuinely fast (ideally **< 5–10 seconds**, incremental / changed-files-first) so neither humans nor agents are tempted to bypass it. **Never** run heavy production builds, benchmarks, or E2E/browser suites until the inner loop is green.
- **Two-way doors vs. one-way doors — classified mechanically, not by the Builder:**
  - Do **not** rely on the Builder agent to self-classify risk. Enforce one-way-door triggers deterministically via CI path rules and `CODEOWNERS`:
    - **One-way doors (mandatory full outer gate + clean-context verifier + human sign-off):**
      - Persisted schema or wire-format migrations (`migrations/`, persisted schemas)
      - Authentication, authorization, billing, secrets, or destructive data deletion
      - Public API / external contract breaking changes
      - **New or upgraded dependencies / lockfile edits** (`package.json`, `Cargo.toml`, `pyproject.toml`, lockfiles)
      - **Changes to the verification harness itself** (`scripts/check-guardrails*`, `guardrails-baseline.json`, linter/compiler configs, CI workflows, or test deletions)
    - **Two-way doors (fast automated gate -> merge without heavy ceremony):** Reversible internal refactors, isolated bug fixes, UI layout adjustments, additive tests, and doc updates outside protected paths.

### 3.2 Builder / Verifier Separation (Clean-Context Independence)

> [!WARNING]
> **Never let the same agent context that wrote the code act as the final judge of acceptance.** Agents systematically exhibit confirmation bias toward their own implementation and easily write tests that merely mirror their code's assumptions.

- **Separate the roles:** After the Builder finishes and automated gates pass, hand the diff and verification artifacts to an **independent Verifier / Reviewer agent** running in a **clean conversation context** (and optionally on a different model).
- **Inspect concrete handoff artifacts, not narrative claims:** Standardize the handoff package between Builder and Verifier:
  1. The git diff and linked spec/contract or acceptance criteria
  2. Machine-readable verification output (`tmp/runs/<run>/summary.json`, plus any screenshots/traces)
  3. The PR description summarizing touched flows, risk triggers, and verification commands run
  - The Verifier checks edge-case boundaries, test assertion strength, suppression/comment hygiene, and contract alignment directly against these artifacts.

### 3.3 User-Perspective & Hermetic Verification: `docs/FEATURE_MAP.md` + `scripts/verify-runtime`

1. **`docs/FEATURE_MAP.md` (1 page, kept in sync with the product):**
   - Opens with the project's 3–4 exact verification commands (`check`, `test`, `verify-runtime`, `e2e`).
   - Provides a compact table of every user flow:
     `Flow / Screen | Primary Module | Primary APIs / Commands | Critical User Invariants`.
   - Gives both Builders and clean-context Verifiers a complete product map in under a second without scanning the entire repository.
2. **Reusable runtime verification (`scripts/verify-runtime.*`):**
   - Starts the **real built application** on ephemeral ports with an isolated temporary data directory or ephemeral database.
   - Exercises a realistic end-to-end flow: ingest/write data -> read back through public interfaces -> verify state transitions (e.g., reset/delete, export/import round-trip, error handling).
   - Shuts down cleanly using graceful signaling plus a hard timeout (`SIGTERM` -> timeout -> `SIGKILL`) so no zombie processes leak.
   - Saves a machine-readable summary under Git-ignored `tmp/runs/<run>/summary.json`.
3. **Hermetic & deterministic test hygiene:**
   - Flaky tests poison agent loops: an agent hitting an unrelated timing flake burns turns "fixing" healthy code or weakening assertions.
   - Enforce hermeticity mechanically: inject controllable clocks instead of wall-clock time, seed all PRNGs, isolate filesystem/DB state per test, ban `sleep()` synchronization in favor of explicit readiness conditions, and quarantine or immediately fix any flaky test.

### 3.4 Verification Ladder: Property-Based to Formal Methods

Climb the verification ladder proportionally to the cost of bugs in each subsystem:

1. **Property-based testing (`proptest`, `fast-check`, `hypothesis`, `rapid`) — recommended for core invariants:**
   - *Algebraic laws:* Idempotence, commutativity, associativity, monotonicity.
   - *Round-trip invariants:* `decode(encode(x)) == x`, including compatibility with versioned legacy fixtures.
   - *Resource & budget invariants:* Reserved capacity/budget always covers actual growth (`reserved >= actual_delta`), zero leaks across repeated cycles.
   - *Atomic rollback:* Inject errors or cancellation at every step in a transaction and assert exact state and version preservation.
   - *Quantitative / statistical properties:* Validate estimators, heuristics, and thresholds against known synthetic populations with explicit error bounds and confidence coverage.
2. **Stateful / model-based testing *(opt-in for stateful subsystems)*:**
   - Generate random command sequences against stateful services, schedulers, or complex UI flows (`proptest-state-machine`, model-based fuzzing) and assert invariants after every transition.
3. **Design-level formal verification *(opt-in — see Module C)*:**
   - Model high-stakes distributed or concurrent designs formally before or alongside implementation.

---

## 4. Optional Domain Modules (Adopt Only When Needed)

Keep the Universal Core lightweight. Adopt these modules — and their corresponding canonical docs — **only** for projects where the failure mode actually applies:

### Module A: Performance & Benchmarking Contracts (`docs/PROFILING.md`)
*Use for latency-sensitive services, engines, compilers, databases, or data pipelines.*

- **Separate binding requirements from back-of-the-envelope estimates:** An approximate rationale in design prose must never be treated as a hard SLA.
- **Every numerical acceptance criterion must state:**
  1. **Unit** (`ms`, `µs`, `B`, `%`, `ops/s`)
  2. **Aggregate / percentile** (e.g., median of repeated alternating runs' `p99` — **never** raw wall-clock `max` across thousands of calls on a general-purpose OS subject to scheduling jitter)
  3. **Workload, environment, and measurement window** (dataset size, concurrency, build profile, quiet-host constraint)
- **Parallel correctness, serial benchmarks:** Correctness checks parallelize cleanly across agents, but wall-clock/CPU benchmarks **must run serially** via a lock or dedicated final stage on a quiet host (load average below core count). Never attribute host-saturation noise to the code under test.
- **Artifact discipline:** Write raw profiles and benchmark dumps to Git-ignored `tmp/runs/<run>/`. Record only concise verification lines (criterion, observed result, `pass/fail/inconclusive`, commit SHA, evidence path) in the **PR description** (or the project's canonical benchmark ledger in `docs/PROFILING.md`).

### Module B: Persisted Formats & Wire Compatibility (`docs/PERSISTENCE.md`)
*Use for storage engines, event schemas, file formats, or versioned public protocols.*

- Maintain versioned golden fixtures for every supported legacy schema/wire version.
- Pair every schema/wire change with automated forward/backward round-trip tests and crash/rollback injection tests.
- Trigger the one-way-door gate mechanically on all persisted schema and migration paths.

### Module C: High-Stakes Concurrency & Formal Design Models
*Use for consensus protocols, distributed coordination, financial ledgers, or complex state machines.*

- Model critical state transitions formally (TLA+, Lean, or executable statecharts) before or alongside implementation.
- Pair formal specs with stateful fuzzing or simulation testing to catch divergence between model and code.

---

## 5. Layer 3: Thin Prose Layer (`AGENTS.md`) — Ready-to-Use Template

Keep `AGENTS.md` concise (**under ~60–80 lines**). Use it as a **progressive-disclosure table of contents** into a small set of canonical living docs (`docs/`) plus core judgment rules. Delete every optional line below that does not apply to your project, and delete any rule once a deterministic check enforces it.

```markdown
# [PROJECT_NAME] — agent instructions

## Documentation map (progressive disclosure)

Read only the canonical docs relevant to your task before editing:
- Product flows and verification commands: `docs/FEATURE_MAP.md`
- System architecture and boundaries: `docs/ARCHITECTURE.md`
<!-- Include optional module docs ONLY if applicable to this project: -->
- Persisted formats and compatibility contracts: `docs/PERSISTENCE.md`
- Performance and profiling protocol: `docs/PROFILING.md`

## Workflow and verification

- Run `[CHECK_CMD]` (format, lint, typecheck, guardrails) and targeted unit tests after each task group.
  Do not run production builds, E2E/browser suites, or benchmarks until `[CHECK_CMD]` and unit tests are green.
- Turn repeated corrections into deterministic checks (`scripts/check-guardrails.*`, linter rules,
  property tests) instead of expanding this file.
- Never bypass checks with lint/type suppressions, skipped tests, or baseline inflation; fix the root cause.
- Use `docs/FEATURE_MAP.md` and `[VERIFY_RUNTIME_CMD]` for live verification alongside `[TEST_CMD]`.
- Changes touching one-way-door paths (migrations, auth/billing, public contracts, dependencies,
  or guardrail/CI/test-harness files) require the full outer gate, clean-context review, and human sign-off.
<!-- Optional (Module A only): -->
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

- Update existing canonical `docs/` when product behavior changes. Do not commit or leave behind
  ad-hoc Markdown reports, checkpoint journals, or write-ups unless explicitly requested.
- Write raw logs, profiles, and verification summaries to Git-ignored `tmp/runs/<run>/` (such as
  `summary.json`), and put concise verification handoff notes in the PR description.
```

---

## 6. Six Universal Failure Classes Stopped by This Blueprint

| Universal Failure Class | Typical AI-Agent Symptom | How the Blueprint Neutralizes It |
| :--- | :--- | :--- |
| **1. Heavy verification on a red foundation** | The agent repeatedly runs expensive builds and E2E suites while cheap lint errors or stale sibling constants remain unresolved. | **Fast inner loop before outer gate** + **red-test triage steps 1–2**. |
| **2. Guardrail gaming & supply-chain drift** | The agent silences errors with `eslint-disable`/`as any`/skipped tests, inflates baselines, self-downgrades risky diffs, or pulls in unvetted packages. | **Suppression & skip ratchets** + **CI baseline monotonicity** + **deterministic one-way-door triggers** (guardrails, CI, lockfiles) + **security audits**. |
| **3. Self-grading confirmation bias** | The builder writes weak tests mirroring its own implementation and declares victory despite missed edge cases or contract drift. | **Clean-context Builder/Verifier separation** + **standardized handoff artifacts** (`FEATURE_MAP.md`, `verify-runtime`, `summary.json`). |
| **4. Noisy tests & over-literal performance gates** | Flaky tests derail agent loops, a design rule-of-thumb is treated as hard `max`, or parallel agents saturate a shared host and blame the code. | **Hermetic test hygiene** + **Module A** (requirement vs. estimate separation, median/percentile contracts, serial quiet-host benchmarking). |
| **5. Mathematical or logical drift between design and requirements** | A simplified design formula fails acceptance targets on realistic inputs, tempting the agent to weaken assertions. | **Property / synthetic-population tests** + **escalation rule #4** rewarding an honest, data-backed stop. |
| **6. Comment, monolith, and report bloat** | The codebase fills up with narrated comments, `*_helpers` dumps, growing monoliths, and ad-hoc Markdown files — or naive linter workarounds during migrations. | **Signal-preserving comment hygiene** + **cohesive file-size caps** + **throwaway migration skills** + **canonical `docs/` vs. banned ad-hoc reports**. |

---

## 7. Rollout Plan & Maturity Path (Staged Adoption)

Adopt incrementally by maturity stage rather than trying to stand everything up in a single sitting.

### Stage 1: Minimum Viable Foundation
- [ ] Pin toolchain versions and create a single unified, fast command (`make check`, `npm run check`, or equivalent) running formatter, strict linter, typechecker/compiler, security checks, and guardrails.
- [ ] Enable strict `deny`/error lints for production code (keeping test code ergonomic) and wire LSP/post-edit diagnostics into the agent harness.
- [ ] Enforce 2–4 hard architecture boundaries using an ecosystem AST tool (or lightweight script where none exists) across all source roots.
- [ ] Introduce `guardrails-baseline.json` ratcheting suppressions, skipped tests, comment anti-patterns, cohesive file-size caps (~500 lines with explicit exclusions), and 1–2 stack-specific anti-patterns — plus unit tests and a CI baseline-monotonicity check against the base branch.

### Stage 2: Verification Engine & Deterministic Risk Gates
- [ ] Write a 1-page user-perspective `docs/FEATURE_MAP.md`.
- [ ] Implement `scripts/verify-runtime.*` exercising the real built application end-to-end on ephemeral ports/storage with guaranteed teardown and `tmp/runs/<run>/summary.json` output.
- [ ] Add `tmp/runs/` to `.gitignore` and establish hermetic test rules (no `sleep()`, controlled clocks, isolated state).
- [ ] Configure deterministic CI/path-based one-way-door triggers (`CODEOWNERS` + workflow rules covering migrations, auth/billing, public contracts, dependencies/lockfiles, and harness/CI/guardrail edits).

### Stage 3: Thin Prose, Independence & Core Invariants
- [ ] Copy and trim the `AGENTS.md` template from Section 5 (< 80 lines — include only docs and rules relevant to the project).
- [ ] Establish clean-context Builder / Verifier separation with standardized handoff artifacts for all non-trivial or one-way-door PRs.
- [ ] Add 3–5 targeted property-based tests covering the project's highest-cost invariants.
- [ ] Opt into Optional Domain Modules (Section 4) **only** if your system genuinely needs performance contracts, persisted format compatibility, or formal concurrency models.

### Stage 4: Ongoing Gardening (Two Maturity Levels)
- **Level 1 — Weekly human-led gardening:**
  - [ ] After any PR where an agent required manual correction, ask: *"Can this correction become a linter rule, an architecture check, or a property test?"*
  - [ ] Burn down `guardrails-baseline.json` using temporary throwaway migration skills — delete each skill once its baseline reaches zero.
  - [ ] Once a prose rule in `AGENTS.md` is backed by a deterministic check: **delete that sentence from `AGENTS.md`**.
- **Level 2 — Autonomous background gardening (with PR-fatigue guardrails):**
  - [ ] Schedule periodic background agents to reconcile `docs/FEATURE_MAP.md` and canonical `docs/` against live routes/schemas, prune dead code, tighten baselines, and run stateful fuzzing.
  - [ ] Constrain autonomous gardening strictly to **two-way-door** changes, enforce a hard cap on open bot PRs (e.g., max 2–3 active at once), and define an explicit auto-merge or batched-digest policy so gardening never becomes review spam.
