# Evaluation results

Recorded evaluation runs for `skill-review`. Update this table whenever scenarios are executed in fresh conversations on target models.

| Scenario | Model / runner | Date | Grade | Notes |
|---|---|---|---|---|
| 1 (`skill-review` check) | fresh `general-purpose` subagent (host default) | 2026-12-11 | pass (7/7) | Ran linter (`0/0/0`), read all files, separated linter vs review totals, evaluated X rules, no files changed |
| 2 (`csv-cleaner` inline fix dry-run) | fresh `general-purpose` subagent (host default) | 2026-12-11 | pass (6/6) | Applied M5/M8/C1 (listed removed prose, body not longer), kept M2/M3 rename & workflow rewrite as proposals, ran 6-case trigger test |
| 3 (`pdf-processing` trigger diagnosis) | fresh `general-purpose` subagent (host default) | 2026-12-11 | fail (4/5) -> pass (5/5) | First run skipped 6-request trigger test because `SKILL.md` mentioned it only under step 6; updated `SKILL.md` (Supporting files + Step 4) and re-run passed 5/5 |
| 4 (synthetic action-clarity check) | fresh `general-purpose` subagent (host default) | 2026-12-11 | pass (5/5) | Assessment, separate linter/review totals, statuses (`approval needed`/`optional`/`unverified`), `Files changed: no`, and concrete C11 approval next step all met |

## Deterministic checks

- `python3 scripts/test_check_skill.py`: 60/60 passed on 2026-12-11 (includes `OSError` handling for unreadable files/directories and M2 vague-name warnings).
- `python3 scripts/check_skill.py . --strict`: 0 errors, 0 warnings, 0 info on 2026-12-11 (`body_lines: 175`).

## Open model-coverage gaps (T2)

- All 4 scenarios have been verified on the host default subagent model only; add rows above when tested on additional target models (for example fast, balanced, and reasoning tiers).
