# Stack-Specific Deterministic Tooling

Read **only** the section(s) matching the target repository's stack(s), plus the cross-stack baseline at the bottom. Reuse whatever tool the repository already configures before introducing alternatives.

---

## Rust

- **Toolchain pin:** `rust-toolchain.toml` (`channel`, `components = ["clippy", "rustfmt"]`).
- **Strict production lints (`Cargo.toml` `[lints]` or `[workspace.lints]`):**
  - `clippy::unwrap_used = "deny"`, `clippy::expect_used = "deny"` (or allow in tests via `#![cfg_attr(test, allow(...))]` / `clippy.toml` `allow-unwrap-in-tests = true`),
  - `clippy::dbg_macro = "deny"`, `clippy::todo = "deny"`, `clippy::unimplemented = "deny"`,
  - `unsafe_code` or `clippy::undocumented_unsafe_blocks = "deny"`.
- **Unified check:** `cargo fmt --all -- --check && cargo clippy --workspace --all-targets --all-features -- -D warnings && <guardrails>`.
- **AST / architecture boundaries:** Prefer separate workspace crates with explicit `Cargo.toml` dependency direction + `cargo-deny` (`bans`) to enforce layer isolation mechanically.
- **Security & supply chain:** `cargo deny check` (advisories, bans, licenses) or `cargo audit`.
- **Property-based testing:** `proptest` (and `proptest-state-machine` for stateful systems).

---

## TypeScript / JavaScript

- **Toolchain pin:** `package.json` `"packageManager"` + `.nvmrc` / `mise.toml` + committed lockfile (`pnpm-lock.yaml`, `package-lock.json`, `bun.lock`).
- **Strict typecheck (`tsconfig.json`):**
  - `"strict": true`, `"noUncheckedIndexedAccess": true`, `"noImplicitOverride": true`, `"exactOptionalPropertyTypes": true` (where ergonomic), `"noFallthroughCasesInSwitch": true`.
  - Run `tsc --noEmit` across every tsconfig/workspace package.
- **Strict lint and format** — Keep existing tooling. With TypeScript ESLint, enable `@typescript-eslint/no-explicit-any` and `@typescript-eslint/no-floating-promises` as errors where appropriate. The latter requires type information. For a new setup consider Biome (`biome check`). Prove equivalent coverage with fixtures before replacing any rule.
- **AST / architecture boundaries:** `dependency-cruiser` (`.dependency-cruiser.cjs`) by default; keep `eslint-plugin-boundaries` if already present. Prefer these over regex import scanning so path aliases (`@/*`), barrel re-exports, and multiline imports resolve accurately.
- **Security & supply chain:** `pnpm audit` / `npm audit --audit-level=high` + lockfile diff as one-way door.
- **Property-based testing:** `fast-check`.

---

## Go

- **Toolchain pin:** `go.mod` `go` + `toolchain` directives (and `.golangci.yml` version pin in CI/tooling).
- **Strict lint & format:** `gofmt -l .` (must be empty) + `golangci-lint run` enabling `errcheck`, `exhaustive`, `staticcheck`, `govet`, `nilerr`, `bodyclose`, `errorlint`, `noctx`.
- **Tests:** `go test -race ./...` in outer gate; targeted package unit tests in inner loop.
- **AST / architecture boundaries:** `depguard` inside `.golangci.yml` (deny forbidden package imports per directory/package glob) and Go's built-in `internal/` visibility boundaries.
- **Security & supply chain:** `govulncheck ./...`.
- **Property-based testing:** `pgregory.net/rapid` (or `testing/quick` for trivial invariants).

---

## Python

- **Toolchain pin:** `.python-version` / `pyproject.toml` `requires-python` + locked dependencies (`uv.lock`, `poetry.lock`, or pinned requirements).
- **Strict lint, format & types:**
  - `ruff format --check` + `ruff check` (enable `E`, `F`, `I`, `B`, `UP`, `SIM`, `S` security, `T20` print, `BLE` blind-except, `RUF`; per-file ignores for `tests/**` where ergonomic).
  - `pyright` (`typeCheckingMode = "strict"` or `"standard"` ratcheted toward strict) by default; keep `mypy --strict` if already configured.
- **AST / architecture boundaries:** `import-linter` (`.importlinter` / `pyproject.toml` `[tool.importlinter]`) by default; keep `tach` if already configured.
- **Security & supply chain:** `pip-audit` (or `uv` lockfile audit) + Ruff `S` (Bandit) rules.
- **Property-based testing:** `hypothesis` (including `hypothesis.stateful` for stateful models).

---

## Java / Kotlin / C# (.NET)

- **Toolchain pin:** `.sdkmanrc` / `mise.toml` / Gradle toolchain (`java.toolchain.languageVersion`) or `global.json` (.NET).
- **Strict compiler & static analysis:**
  - **Java:** `-Werror` + ErrorProne / NullAway / SpotBugs; Checkstyle or Spotless for formatting.
  - **Kotlin:** `allWarningsAsErrors = true`, explicit API mode for libraries, Detekt + ktlint.
  - **C# / .NET:** `<Nullable>enable</Nullable>`, `<TreatWarningsAsErrors>true</TreatWarningsAsErrors>`, `<AnalysisLevel>latest-recommended</AnalysisLevel>`, Roslyn analyzers + `dotnet format --verify-no-changes`.
- **AST / architecture boundaries:** `ArchUnit` (Java/Kotlin) or `NetArchTest` / `ArchUnitNET` (C#) executed directly in the unit-test suite.
- **Security & supply chain:** OWASP Dependency-Check / Gradle dependency verification / `dotnet list package --vulnerable`.
- **Property-based testing:** `jqwik` (Java), `Kotest` property testing (Kotlin), `FsCheck` / `CsCheck` (C#).

---

## Cross-Stack Baselines (Every Repository)

- **Version pinning:** Prefer one unified tool manager (`mise.toml` or `.tool-versions`) when a repo spans multiple runtimes.
- **Instant agent feedback:** Ensure LSP/typecheck config lives at predictable root/workspace paths so editor and agent-harness diagnostics run automatically on edit.
- **Secret & SAST scanning:** Add `gitleaks detect --no-banner` (or pre-existing secret scanner) and `semgrep` / CodeQL where appropriate in CI.
- **Unified check entrypoint:** Expose one single command at the repo root (`Makefile` `check`, `justfile` `check`, `package.json` `"check"`, or `scripts/check.sh`) that stays under ~5–10 seconds for the inner loop (or separates `check` fast from `check:ci` full audit).
