# Evaluating a skill

How to test that a skill triggers when it should and does the job once loaded. Use this for step 6 of the review, for rule T1 to T3, and when the user asks how to test a skill.

## Contents

- Trigger test (does the description select the skill)
- Task evaluations (does the loaded skill do the work)
- Evaluation-driven development (write evaluations before writing more skill)
- Observing a fresh model instance
- Model coverage
- Where to store evaluations

## Trigger test

The host selects skills from `name` and `description` only. Test the description in isolation.

1. Write three requests a user would plausibly type that should load the skill. Use the user's words, not the skill's words.
2. Write three requests from neighbouring domains that should not load it.
3. Collect the descriptions of every skill in the same collection (same folder, or the whole set the host loads).
4. For each request, pick the skill that best matches using only the descriptions. Do it as a fresh reader: do not use what you know from reading the SKILL.md body.
5. Record the result as a table: request, expected, selected, pass or fail.

A fail on a should-trigger request means the description lacks a term from the request. Add the term. A fail on a should-not-trigger request means the description is broader than the skill; narrow the trigger sentence. Repeat until six of six pass.

Example for a commit-message skill:

| Request | Expected | Selected |
|---|---|---|
| "write a commit message for what I have staged" | commit-helper | commit-helper |
| "summarize my staged changes" | commit-helper | commit-helper |
| "git commit msg please" | commit-helper | commit-helper |
| "explain this diff to me" | none | none |
| "rebase my branch onto main" | git-workflow | git-workflow |
| "write release notes for v2" | none | none |

## Task evaluations

An evaluation is a request, optional input files and the behavior that counts as success. Three scenarios is the minimum: one typical case, one edge case, one case where the skill should refuse or ask.

Format, one object per scenario:

```json
{
  "skills": ["pdf-processing"],
  "query": "Extract all text from this PDF file and save it to output.txt",
  "files": ["test-files/document.pdf"],
  "expected_behavior": [
    "Reads the PDF with a PDF library or command-line tool",
    "Extracts text from every page",
    "Writes the text to output.txt"
  ]
}
```

`expected_behavior` lists observable actions, not internal reasoning. Each line should be checkable by reading the transcript or the output file.

To run an evaluation: start a fresh conversation with the skill available, send `query` with `files` attached, and grade each `expected_behavior` line as met or not met. Record the grade next to the scenario.

There is no built-in runner. A folder of JSON files plus a short table of results is enough.

## Evaluation-driven development

Write evaluations before expanding a skill.

1. Run the task without the skill. Note the specific failures or missing context.
2. Turn each failure into an evaluation scenario.
3. Record the baseline result without the skill.
4. Write the least skill content that makes the scenarios pass.
5. Run the scenarios again, compare with the baseline, adjust.

This prevents documenting imagined problems. Content that no scenario needs is a candidate for removal under C1.

## Observing a fresh model instance

Two roles: the author instance refines the skill; a fresh instance with the skill loaded performs real tasks. Watch the fresh instance and bring specifics back to the author.

What to watch for and what it means:

| Observation | Likely cause | Fix |
|---|---|---|
| Reads files in an unexpected order | Structure is not as intuitive as assumed | Reorder links in SKILL.md; name files by content |
| Never follows a link to an important file | Link is not prominent or lacks a reason to open it | Add "when to read" next to the link |
| Reads the same reference repeatedly | Content belongs in SKILL.md | Move it into the body |
| Never opens a bundled file | File is unnecessary or poorly signalled | Remove it or state when to read it |
| Forgets a rule the skill states | Rule is buried or softly worded | Move it up, use "must", add it to the checklist |

Report observations with the request, the step where it went wrong and the file or line involved. "It forgot to filter test accounts in the regional report" is actionable; "it did not work well" is not.

## Model coverage

Run the trigger test and at least one task evaluation on each model the skill will run on. A smaller model needs more explicit steps; a larger model is slowed down by over-explanation. When a single text must serve several models, keep the exact commands and the checklist, and cut the explanations.

Record the models tested in the skill's evaluation folder so the next reviewer knows the coverage.

## Where to store evaluations

Put scenarios in `evals/evals.json` inside the skill folder and name the folder in SKILL.md so rule S6 passes. Keep input files small and synthetic; never store real customer data or secrets in a skill folder. Results can live in `evals/results.md` as a table of scenario, model, date, grade.
