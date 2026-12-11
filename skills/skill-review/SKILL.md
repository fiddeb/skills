---
name: skill-review
description: 'Reviews a skill folder (SKILL.md plus its references and scripts) against the Agent Skills authoring best practices and, on request, fixes it. A linter checks frontmatter, name, description, body length, link depth, bundled files and paths; the model then judges conciseness, degrees of freedom, workflows, feedback loops, terminology and evaluations, and writes a report with stable rule ids. Use when the user asks to review, check, audit, lint, validate, optimize, improve, shorten or clean up a skill, SKILL.md, skill description or skill folder, or asks why a skill does not trigger.'
argument-hint: '[path to skill folder or SKILL.md] [check|fix]'
license: MIT
---

# Skill review

Review one or more skills against the rules in the index below and report findings with stable rule ids. A linter checks the mechanical rules (series M and S). The model judges the content rules (series C, X and T) by reading the skill. The source for the rules is the Agent Skills best-practices guide at https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices.

Supporting files:

- [Rubric](./references/rubric.md): every rule with rationale, a bad and a good example, and the fix. Load before step 3.
- [Evaluations](./references/evaluations.md): trigger tests and task evaluations for the skill under review. Load for step 6, "why does it not trigger" checks, or when the user asks how to test a skill.
- Run [check_skill.py](./scripts/check_skill.py) for the M and S rules. Run [test_check_skill.py](./scripts/test_check_skill.py) after changing the linter.
- [evals/evals.json](./evals/evals.json) holds the evaluation scenarios for this skill itself (format to copy for other skills); recorded runs live in [evals/results.md](./evals/results.md).

## Modes

| User asks to | Mode | Steps |
|---|---|---|
| review, check, audit, lint, validate, "why does it not trigger" | check | 1 to 4. Report only. Change no files. |
| optimize, fix, improve, shorten, clean up, tighten | fix | 1 to 6. Apply changes under the fix policy. |

Default to check when the wording is ambiguous. Say which mode is in effect in the first line of the response.

## Workflow

Copy this checklist into the response and tick items as they complete:

```
Skill review:
- [ ] 1. Locate the skill and read every file in its folder
- [ ] 2. Run the linter and record M and S findings
- [ ] 3. Judge C, X and T rules against the rubric
- [ ] 4. Write the report
- [ ] 5. (fix mode) Apply fixes, re-run the linter, repeat until clean
- [ ] 6. (fix mode) Re-test the description with trigger tests
```

**Step 1. Locate and read.** Resolve the path the user gave. If it is a folder of skills (no SKILL.md directly inside), review each subfolder that has one, each with its own report. Read SKILL.md in full, then every file it links, then any file in the folder it does not link. Record body line count, reference-file line counts and the number of scripts.

**Step 2. Run the linter.** The linter is `scripts/check_skill.py` next to this SKILL.md. Resolve its absolute path, then run:

```bash
python3 <this-skill-dir>/scripts/check_skill.py <skill-dir>
```

Add `--json` for machine-readable output, `--strict` to fail on warnings, `--list-rules` to print the rule table. Exit code 1 means at least one error. The linter needs Python 3.8 or newer and no third-party packages. Do not re-check M and S rules by hand when the linter ran. If it cannot run, say so in the report and mark M and S as unverified.

**Step 3. Judge content rules.** Load the rubric. For each C, X and T rule record pass, fail or not applicable, with file and line. Quote the offending text for every fail. X rules apply only when the skill ships scripts. Treat linter output marked `candidate` (rule C7) as a prompt to read the line, not as a confirmed fail.

**Step 4. Write the report.** Use the report template below. Order findings by severity, then rule id. Each finding has a rule id, a location, a quote and a concrete fix. List passed rules on one line; do not describe them. For "why does it not trigger" checks, include the 6-request trigger test from [Evaluations](./references/evaluations.md) against the current or proposed description.

**Step 5. Apply fixes (fix mode).** Follow the fix policy. After each batch of edits, re-run the linter. Stop when it reports no errors and every remaining warning has a stated reason to keep it. The body must not be longer after the fix than before, unless the user asked for content to be added.

**Step 6. Trigger tests (fix mode).** If the description changed, run the trigger test from the evaluations reference: three requests that should load the skill and three that should not. Adjust the description until all six behave as intended.

## Fix policy

| Change | Action |
|---|---|
| Frontmatter syntax, quoting, third-person wording, trigger phrase in the description | Apply |
| Broken links, Windows paths, missing table of contents, mention of an orphan file | Apply |
| Removing prose that explains what the model already knows (C1) | Apply; list the removed text in the report |
| Moving sections into reference files (S1, progressive disclosure) | Apply when the body exceeds 500 lines; otherwise propose |
| Renaming the folder or the `name` field | Propose only; a rename changes discovery for every caller |
| Rewriting workflow steps, changing a command, changing what a script does | Propose with before and after; apply only after the user confirms |
| Deleting a file | Propose only |

Keep the author's voice and language. A skill written in Swedish stays in Swedish. Do not add sections the rubric does not require.

## Rule index

Severity: E = error (blocks sharing), W = warning (fix unless there is a stated reason), I = info (judgment call). Checked by: L = linter, M = model.

### M. Metadata (frontmatter)

| Id | Rule | Sev | By |
|---|---|---|---|
| M1 | Frontmatter opens on line 1, closes with `---`, parses as flat YAML, contains no tabs | E | L |
| M2 | `name` is 1 to 64 chars, `^[a-z0-9]+(-[a-z0-9]+)*$`, no "anthropic"/"claude", not vague (W) | E / W | L |
| M3 | `name` equals the folder name | E | L |
| M4 | `description` is non-empty, at most 1024 characters, contains no XML tags | E | L |
| M5 | `description` is written in third person (no "I can", "you can use this") | W | L |
| M6 | `description` states what the skill does and when to use it (a trigger phrase such as "Use when") | W | L |
| M7 | No unquoted value contains `: ` or starts with a YAML special character | E | L |
| M8 | `description` is specific: it names the artifacts, verbs and terms a user would type, not "helps with documents" | W | L+M |

### S. Structure

| Id | Rule | Sev | By |
|---|---|---|---|
| S1 | SKILL.md body is at most 500 lines | E over 500, W over 400 | L |
| S2 | Every relative link resolves to an existing file | E | L |
| S3 | References are one level deep: a file that a reference links to is also linked from SKILL.md | W | L |
| S4 | Reference files over 100 lines open with a table of contents | W | L |
| S5 | Paths use forward slashes | W | L |
| S6 | Every bundled file is named in SKILL.md | W | L |
| S7 | Each script is introduced with "Run ..." (execute) or "See ... for ..." (read) | I | L |
| S8 | File names describe their content (`form_rules.md`, not `doc2.md`) | I | L |

### C. Content

| Id | Rule | Sev | By |
|---|---|---|---|
| C1 | Concise: no explanation of what the model already knows; each paragraph adds information the model lacks | W | M |
| C2 | Degrees of freedom match fragility: exact commands for fragile sequences, heuristics for judgment tasks | W | M |
| C3 | Multi-step work is a numbered workflow; long workflows ship a copyable checklist | W | M |
| C4 | Quality-critical steps have a feedback loop: validate, fix, repeat, with a stop condition | W | M |
| C5 | One default per decision plus an escape hatch, not a menu of equivalent options | W | M |
| C6 | One term per concept throughout | W | M |
| C7 | No time-sensitive statements outside an "old patterns" section or `<details>` block | W | L candidates + M |
| C8 | Where output style matters, concrete input and output examples exist | I | M |
| C9 | Output templates state their strictness ("use exactly" or "sensible default") | I | M |
| C10 | Decision points are explicit ("Creating? Follow A. Editing? Follow B.") | I | M |
| C11 | Tool and package assumptions are explicit: MCP tools as `Server:tool`, install commands given | W | M |

### X. Executable code (only when the skill ships scripts)

| Id | Rule | Sev | By |
|---|---|---|---|
| X1 | Scripts handle expected failures themselves instead of crashing for the model to interpret | W | M |
| X2 | Every constant has a one-line justification | W | M |
| X3 | Interpreter version and dependencies are listed in SKILL.md | W | M |
| X4 | Validation output names the problem and the valid options | W | M |
| X5 | Batch or destructive operations go through plan, validate, execute | W | M |
| X6 | Each script documents its usage (`--help` or a header comment) | I | M |

### T. Testing

| Id | Rule | Sev | By |
|---|---|---|---|
| T1 | At least three evaluations exist (request, inputs, expected behavior) | W | M |
| T2 | The skill was tested with each model it targets | I | M |
| T3 | Changes trace to observed behavior, not assumptions | I | M |

## Report template
Use exactly this structure; omit fix-only sections in check mode. Use "No findings." instead of an empty findings table. Write findings, fixes and `Next step` in the user's language while keeping rule ids and template labels exact. See the rubric's C8 section for complete examples.

Assessment precedence: unresolved E -> blocked; unresolved W -> changes recommended; otherwise a required check that could not run -> verification incomplete; otherwise no action needed. I findings alone require no action. Review total counts all listed findings, separately from linter counts.
Status: required for E, recommended for W, optional for I; use approval needed for confirmation-only changes and unverified for missing evidence. State whether files changed. Next step names one concrete fix request or approval needed, or says None.

```markdown
# Skill review: <name>
Mode: <check | fix>. Path: <skill-dir>. Body: <n> lines. References: <n> files, <n> lines. Scripts: <n>.
Assessment: <blocked | changes recommended | verification incomplete | no action needed>. Files changed: <yes | no>.
Linter only: <ran | could not run, reason>. Result: <n> errors, <n> warnings, <n> info.
Review total: <n> errors, <n> warnings, <n> info.

## Findings

| Sev | Rule | Location | Quote | Status | Fix |
|---|---|---|---|---|---|
| E | M3 | SKILL.md:2 | `name: pdf_tools` | approval needed | Propose setting name to pdf-tools to match the folder |

## Passed
M1 M2 M4 ... (one line)

## Not applicable
X1 to X6 (no scripts) ...
## Changes made (fix mode)
- <file>: <what changed, rule id>

## Open proposals (fix mode)
- <change that needs confirmation, with before and after>

Next step: <one concrete action, or None>.
```

## Boundaries

- Review only the skill folder named. Do not edit other skills, instruction files or agent files unless asked.
- Do not change what a skill does. The review changes how the skill is written, not its purpose.
- Rule ids are stable. Add new rules at the end of a section; never renumber or reuse an id.
- This skill must pass its own linter with no errors.

## Maintaining this skill

Run `python3 scripts/test_check_skill.py` from this folder after changing the linter. The tests build temporary skill folders and need no network. Licensed under [MIT](./LICENSE).
