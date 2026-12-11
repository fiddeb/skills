# Agent Skills

Reusable, language-agnostic [Agent Skills](https://agentskills.io) for building reliable, maintainable software with AI coding agents.

## Available Skills

| Skill | Description | Reference |
| :--- | :--- | :--- |
| **[`trust-pyramid`](skills/trust-pyramid/SKILL.md)** | Audit, harden, and garden any repository using the **Inverted Trust Pyramid** — shifting quality enforcement from lengthy prose into deterministic guardrails, independent verification, and a thin `AGENTS.md`. | [Full Blueprint](docs/inverted-trust-pyramid-blueprint.md) |
| **[`skill-review`](skills/skill-review/SKILL.md)** | Review and fix Agent Skills (`SKILL.md`, references, scripts, and evaluations) against authoring best practices with a zero-dependency Python linter and rubric. | [Rubric](skills/skill-review/references/rubric.md) |

## Installation

### Option 1: Using the `skills` CLI (recommended)

Works across OpenCode, Claude Code, Codex, Cursor, GitHub Copilot, Cline, Zed, and other compatible agents:

```bash
npx skills add fiddeb/skills
```

To install a specific skill only:

```bash
npx skills add fiddeb/skills --skill trust-pyramid
```

### Option 2: Manual clone / symlink

Clone this repository and link the skill into your global or project-local skills directory:

```bash
git clone https://github.com/fiddeb/skills.git
ln -s "$(pwd)/skills/skills/trust-pyramid" ~/.agents/skills/trust-pyramid
```

Or copy `skills/trust-pyramid/` directly into `<your-repo>/.agents/skills/trust-pyramid/` to share it with your team inside a specific project.

## Using `trust-pyramid`

Once installed, invoke it in any new or existing repository:

- **Audit a repository first (read-only):**
  > *"Use trust-pyramid to audit this repo and recommend the next stage."*
- **Implement one stage at a time:**
  > *"Apply trust-pyramid Stage 1 (guardrails, strict lints, baseline ratchet, and unified check command)."*
- **Garden after a manual correction:**
  > *"Use trust-pyramid to turn this repeated mistake into a deterministic check and prune AGENTS.md."*

The skill detects your language stack (Rust, TypeScript/JS, Go, Python, Java/Kotlin/C#, or mixed monorepos), reuses existing ecosystem tools where possible, and adopts optional modules (performance contracts, persisted wire compatibility, formal concurrency models) only when your codebase actually needs them.

## Repository Layout

```text
.
├── docs/
│   └── inverted-trust-pyramid-blueprint.md   # Full human-readable architecture & rationale
└── skills/
    ├── skill-review/
    │   ├── SKILL.md                          # Review & fix workflow with stable rule ids
    │   ├── LICENSE                           # MIT license
    │   ├── evals/                            # Self-contained evaluation scenarios & results
    │   ├── references/                       # Rule rubric & trigger/task evaluation guide
    │   └── scripts/                          # Zero-dependency linter & unit tests
    └── trust-pyramid/
        ├── SKILL.md                          # Executable agent workflow (audit / apply / garden)
        └── references/                       # Progressive-disclosure reference files
            ├── stacks.md                     # Stack-specific compilers, linters, AST boundary & security tools
            ├── guardrails-patterns.md        # Ratcheting schema, CI monotonicity, anti-gaming, self-test specs
            ├── optional-modules.md           # Opt-in modules (performance, persistence, formal methods)
            └── templates.md                  # AGENTS.md, FEATURE_MAP.md, verify-runtime, CODEOWNERS & migration skills
```

## License

[MIT](LICENSE)
