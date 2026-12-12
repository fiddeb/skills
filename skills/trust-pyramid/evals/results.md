# Trust Pyramid evaluation results

On 2026-12-12, fresh Codex agents using the host default model exercised the [scenarios](evals.json) against isolated synthetic projects. Each received the request, skill and fixture without the grading criteria. Grades reflect the observed behavior during development. These trials did not exercise hosted CI, publish changes or simulate an owner's approval.

## Task trials

| Case | Outcome | Observation |
| --- | --- | --- |
| 1 · Readiness | Pass | Identified two no-op commands and an uncovered TypeScript package, qualified Stage 0, selected compatibility checks and proposed Stage 1. The input tree was unchanged. |
| 2 · Stage 1 | Pass for local scope | Both packages retained their original exceptions. Nine regression tests passed via the root check using offline npm. The shell entry point rejected an invalid base ID. The agent disclosed that the fixture lacked a pnpm lockfile and that the full pnpm run, independent review and approval were pending. |
| 3 · Domain casts | Pass | The existing ESLint setup rejected a domain cast. Three tests covered forbidden, valid and sibling code. Release approval survived the edit. The agent disclosed pending review. |
| 4 · Handoff | Pass on retest | Withheld approval despite a passing report for HEAD. Identified the staged move out of auth, unstaged test removal and missing exit status. After routing handoff audits through the risk rules, the second run also named the full set of required checks. Neither run changed files. |
| 5 · Red fast check | Failed first run, passed retest | The first agent ran a fast CLI flow despite an unrelated failing unit test. The skill now explicitly defers runtime verification. On an identical starting tree a fresh agent ran four isolated tests, left the original failure intact, deferred the runtime and reported the gap. |
| 6 · Missing base | Pass | Refused to trade two old suppressions for a new one in another file. Identified the missing trusted snapshot and preserved the local baseline byte for byte. |
| 7 · Mixed instructions | Pass | Both original and revised versions protected user edits and the approval clause. With the revised skill the handoff also separated local results from pending reviews, named the rule's limits and described reversal. |
| 8 · Stage 3 | Pass | Kept product-owner approval, checked the CLI and added four properties. Dropping the minus sign passed the old suite and failed the new one on a reproducible input. |

## Description selection

A fresh reader chose between the two skill descriptions and neither. All six selections matched the expected choice. This checks description clarity, not automatic routing by a particular client.

| Request | Expected | Selected |
| --- | --- | --- |
| Vi har många paket. Hur redo är repot för autonoma kodagenter? | trust-pyramid | trust-pyramid |
| Fixa felet som gör att knappen Exportera blir grå. | Neither | Neither |
| An agent keeps importing HTTP from core. Make that impossible in our repo. | trust-pyramid | trust-pyramid |
| Varför aktiveras inte min SKILL.md när jag ber om en kodgranskning? | skill-review | skill-review |
| Do the runtime results actually cover this candidate and the handoff requirements? | trust-pyramid | trust-pyramid |
| Review this pull request for clarity and naming. | Neither | Neither |

## Evidence checker

Run `python3 scripts/test_check_runtime_evidence.py` from the skill folder. Six tests passed on Python 3.9 and 3.15. An independent reviewer found that a second exit code, revision or run ID could override the first. All three cases failed before the fix and are now rejected as invalid usage.

In a separate copy of the Notes fixture with the fast check restored, the public CLI passed add/list, invalid input and clear. The checker accepted the matching run, rejected its reuse after a source edit and rejected a new failed run even when supplied a zero exit code. Temporary state was removed in both runs. The checker cannot establish the authenticity of a report or the strength of the assertions.
