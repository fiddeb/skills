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

Tell the agent the outcome you want and any limits on what it may change.

| Goal | Example request |
| --- | --- |
| Audit readiness | “Use trust-pyramid to find the biggest gap in our checks. Keep this read-only.” |
| Apply one stage | “Apply trust-pyramid Stage 1 locally. Show that the root check catches a broken import in each package. Leave hosted settings alone.” |
| Prevent a repeat mistake | “Use trust-pyramid to stop domain code from importing HTTP clients. Show that adapters still work.” |
| Assess a handoff | “Use trust-pyramid to check whether the last run covers this exact diff. What still needs review?” |

An audit leaves the repository unchanged. For edits, expect a short explanation of scope and how the agent will demonstrate success. The handoff separates the change, observed results, outstanding risks and required approvals. A stage request alone does not authorize publishing, merging or deploying.

The [runtime evidence example](skills/trust-pyramid/references/templates.md#3-runtime-evidence) shows how to compare a run with independently supplied expectations. The optional [checker](skills/trust-pyramid/scripts/check_runtime_evidence.py) uses Python 3.9+ and the standard library. It can catch stale or incomplete reports. The reviewer still needs to check what the tests actually asserted.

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
        ├── evals/                            # Delegation scenarios and evaluation results
        ├── scripts/                          # Read-only runtime evidence checker and tests
        └── references/                       # Progressive-disclosure reference files
            ├── stacks.md                     # Stack-specific compilers, linters, AST boundary & security tools
            ├── guardrails-patterns.md        # Ratcheting schema, CI monotonicity, anti-gaming, self-test specs
            ├── optional-modules.md           # Opt-in modules (performance, persistence, formal methods)
            └── templates.md                  # AGENTS.md, FEATURE_MAP.md, verify-runtime, CODEOWNERS & migration skills
```

## License

[MIT](LICENSE)
