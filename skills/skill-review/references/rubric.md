# Skill review rubric

One entry per rule id in SKILL.md. Each entry gives the reason, how to check, the fix, and a bad and a good example. The linter already covers M and S; read those entries only when a finding needs interpretation. Read C, X and T in full before judging.

Lines in a skill that must show a bad example on purpose can carry the marker `skill-review:ignore` in an HTML comment. The linter skips such lines for the S5 and C7 pattern checks.

## Contents

- M. Metadata: M1 frontmatter, M2 name format, M3 name matches folder, M4 description limits, M5 third person, M6 what and when, M7 YAML quoting, M8 specific description
- S. Structure: S1 body length, S2 links resolve, S3 one level deep, S4 table of contents, S5 forward slashes, S6 reachable files, S7 script intent, S8 descriptive file names
- C. Content: C1 concise, C2 degrees of freedom, C3 workflows, C4 feedback loops, C5 one default, C6 terminology, C7 time-sensitive, C8 examples, C9 template strictness, C10 decision points, C11 tool assumptions
- X. Executable code: X1 solve not defer, X2 justified constants, X3 dependencies, X4 actionable errors, X5 plan validate execute, X6 usage docs
- T. Testing: T1 evaluations, T2 model coverage, T3 observed behavior
- Severity and how to weigh findings

## M. Metadata

### M1 Frontmatter parses

The runtime reads only `name` and `description` at startup. If the YAML does not parse, the skill is invisible and no error is shown.

Check: line 1 is `---`, a closing `---` follows, every line between is `key: value`, no tabs.

Fix: rewrite the block as flat `key: value` pairs with two-space indentation only where YAML needs it.

### M2 Name format

Limits from the specification: 1 to 64 characters, lowercase letters, digits and hyphens, no XML tags, not "anthropic" or "claude".

Bad: `name: PDF_Tools`, `name: claude-helper`. Good: `name: pdf-processing`.

Prefer one naming pattern across a collection. Gerund (`processing-pdfs`), noun phrase (`pdf-processing`) and imperative (`process-pdfs`) all work; mixing them in one folder does not. Avoid vague names made only of generic words such as `helper`, `utils`, `tools`, `documents`, `data` or `files` (the linter warns on these).

### M3 Name matches folder

Loaders map the folder to the `name`. A mismatch is a silent discovery failure in some hosts.

Fix: change `name` to the folder name. Renaming the folder is a proposal (see fix policy in SKILL.md).

### M4 Description limits

Non-empty, at most 1024 characters, no XML tags. The description is injected into the system prompt; tags can break the surrounding prompt.

### M5 Third person

The description sits inside a system prompt written in third person. First or second person confuses attribution.

Bad: "I can help you process Excel files." Bad: "You can use this to process Excel files." Good: "Processes Excel files and generates reports."

### M6 What and when

The model selects among many skills by description alone. It needs the capability and the trigger.

Bad: `description: Generates commit messages.` Good: `description: Generates commit messages from staged git diffs. Use when the user asks for a commit message or wants staged changes summarized.`

### M7 YAML quoting

An unquoted value with `: ` inside, or starting with `[`, `{`, `*`, `&`, `!`, `|`, `>`, `%`, `@`, or a backtick, is a YAML error. The host shows nothing; the skill does not load.

Fix: wrap the value in single quotes and double any single quote inside it.

### M8 Specific description

A vague description loses to a specific one from another skill, or never triggers.

Bad: "Helps with documents." Bad: "Processes data." Good: "Extracts text and tables from PDF files, fills forms, merges documents. Use when working with PDF files or when the user mentions PDFs, forms or document extraction."

The linter warns below six words or on known vague phrases. The model checks that the nouns and verbs match what a user would type. If the user would say "pivot table", the description should contain "pivot table".

## S. Structure

### S1 Body length

Keep the SKILL.md body under 500 lines. Once loaded, every line competes with the conversation. Split detail into linked reference files using one of three progressive disclosure patterns: high-level overview with references, domain-specific files (for example `reference/finance.md`, `reference/sales.md`), or conditional files loaded only for specific branches.

### S2 Links resolve

A broken relative link means the model asks for a file that does not exist and continues with incomplete information. Fix the path or remove the link.

### S3 One level deep

When a reference links to another reference, the model often previews the second file with a partial read and stops. Every file the skill needs must be linked from SKILL.md directly.

Bad: SKILL.md links advanced.md, advanced.md links details.md, details.md has the content. Good: SKILL.md links advanced.md, reference.md and examples.md directly, with one line each saying what is inside.

### S4 Table of contents

Reference files over 100 lines open with a contents list so a partial read still shows the full scope. A heading named "Contents" followed by a bullet list is enough.

### S5 Forward slashes

`reference/guide.md`, never a backslash path. Backslash paths fail on Unix hosts. <!-- skill-review:ignore --> Bad: `scripts\helper.py`.

### S6 Reachable files

A bundled file that SKILL.md never names is a file the model never reads. Either name it with one line on when to read it, or remove it. Scripts need a sentence saying when to run them.

### S7 Script intent

State whether to run or read a script. "Run `scripts/analyze.py` to extract fields" executes without loading the source into context. "See `scripts/analyze.py` for the extraction algorithm" loads it as reading material. Running is the default for utility scripts.

### S8 Descriptive file names

The model navigates the folder by name. `form_validation_rules.md` tells it what is inside; `doc2.md` does not. Organize by domain (`reference/finance.md`, `reference/sales.md`), not by sequence.

## C. Content

### C1 Concise

Default assumption: the model already knows the domain. Only add what it lacks: project conventions, local file names, exact commands, non-obvious rules.

Challenge each paragraph: does the model need this explanation, and does it justify its tokens?

Bad (about 150 tokens): "PDF files are a common file format that contains text, images and other content. To extract text you need a library. There are many libraries available but pdfplumber is recommended because it is easy to use. First install it with pip, then ..."

Good (about 50 tokens):

````markdown
## Extract PDF text

Use pdfplumber:

```python
import pdfplumber
with pdfplumber.open("file.pdf") as pdf:
    text = pdf.pages[0].extract_text()
```
````

Fix: delete the explanation, keep the instruction and the example.

### C2 Degrees of freedom

Match specificity to fragility.

High freedom (prose heuristics) when several approaches are valid and context decides. Example: a code review process listed as four goals.

Medium freedom (a template or a script with parameters) when a preferred pattern exists but variation is acceptable.

Low freedom (one exact command, no parameters) when the operation is fragile, sequence matters or consistency is required. Example: "Run exactly `python scripts/migrate.py --verify --backup`. Do not add flags."

Bad: a database migration described as "run the migration tool with suitable options". Bad: a code review reduced to one rigid script. When a markdown-only skill describes fragile, deterministic parsing, transformation or validation in prose, recommend extracting it into a utility script rather than asking the model to regenerate code each run. Fix: raise or lower the specificity of the step to match its risk.

### C3 Workflows

Break multi-step work into numbered steps. For long or error-prone workflows, give a checklist in a code block that the model can copy into its response and tick.

Bad: a paragraph that mentions five actions in passing. Good:

```markdown
Task progress:
- [ ] Step 1: Analyze the form (run analyze_form.py)
- [ ] Step 2: Create the field mapping (edit fields.json)
- [ ] Step 3: Validate the mapping (run validate_fields.py)
- [ ] Step 4: Fill the form (run fill_form.py)
- [ ] Step 5: Verify the output (run verify_output.py)
```

Each step then gets its own short section with the exact command or the judgment to make.

### C4 Feedback loops

Where output quality matters, the workflow runs a validator, fixes what it reports, and runs it again. The validator can be a script or a reference document used as a checklist. The loop needs an explicit stop condition.

Good:

```markdown
2. Validate: `python ooxml/scripts/validate.py unpacked_dir/`
3. If validation fails, read the message, fix the XML, run validation again
4. Only proceed when validation passes
```

Bad: "Validate the output" with no instruction on what to do when it fails. For visual or layout outputs (PDFs, diagrams, UI), render to images and inspect them visually before finishing.

### C5 One default

Offering several equivalent options makes the model deliberate instead of act. Give one default and one escape hatch for the known exception.

Bad: "You can use pypdf, or pdfplumber, or PyMuPDF, or pdf2image, or ...". Good: "Use pdfplumber for text extraction. For scanned PDFs that need OCR, use pdf2image with pytesseract instead."

### C6 Terminology

Pick one word per concept and repeat it. Synonyms read as different things to the model.

Bad: "API endpoint", "URL", "API route" and "path" for the same thing; "field", "box", "element" and "control" for the same thing. Good: always "endpoint", always "field".

### C7 Time-sensitive statements

Dates and words like "currently", "recently", "latest" become wrong without anyone noticing. State the current method plainly. Put history in an "Old patterns" section or a `<details>` block.

<!-- skill-review:ignore --> Bad: "If you are doing this before August 2025, use the old API. After August 2025, use the new API."

Good:

```markdown
## Current method
Use `api.example.com/v2/messages`.

## Old patterns
<details>
<summary>v1 API (deprecated)</summary>
`api.example.com/v1/messages` is no longer supported.
</details>
```

The linter reports candidates; read each line and decide.

### C8 Examples

When the output has a style (commit messages, reports, naming), two or three input and output pairs teach it faster than a description. Examples must be concrete, not placeholders like "a good commit message".

Good:

```markdown
Input: Fixed bug where dates displayed incorrectly in reports
Output:
fix(reports): correct date formatting in timezone conversion
```

#### Skill-review report examples

These synthetic input/output pairs show the report format, not recorded test results. The counts describe hypothetical skill folders.

Input: Review a notes-review skill with evaluation scenarios and recorded model tests. All applicable checks pass.

Output:

```markdown
# Skill review: notes-review
Mode: check. Path: skills/notes-review. Body: 40 lines. References: 1 file, 30 lines. Scripts: 0.
Assessment: no action needed. Files changed: no.
Linter only: ran. Result: 0 errors, 0 warnings, 0 info.
Review total: 0 errors, 0 warnings, 0 info.

## Findings
No findings.

## Passed
M1 M2 M3 M4 M5 M6 M7 M8 S1 S2 S3 S4 S5 S6 S7 S8 C1 C2 C3 C4 C5 C6 C7 C8 C10 C11 T1 T2.

## Not applicable
C9: no output template. X1 to X6: no scripts. T3: no changes assessed.

Next step: None.
```

Input: Review an invoice-review skill. Its description is "Reviews invoice exports for tax and reconciliation." Its first step assumes a Skill tool unavailable in this host, and no model-test results are bundled.

Output:

```markdown
# Skill review: invoice-review
Mode: check. Path: skills/invoice-review. Body: 50 lines. References: 1 file, 30 lines. Scripts: 0.
Assessment: changes recommended. Files changed: no.
Linter only: ran. Result: 0 errors, 1 warning, 0 info.
Review total: 0 errors, 2 warnings, 1 info.

## Findings

| Sev | Rule | Location | Quote | Status | Fix |
|---|---|---|---|---|---|
| W | C11 | SKILL.md:11 | Call the Skill tool | approval needed | Propose a file-reading fallback for hosts without the tool |
| W | M6 | SKILL.md:3 | Reviews invoice exports for tax and reconciliation. | recommended | Add a Use when clause for invoice-export reviews |
| I | T2 | Skill folder | Absent: model-test results | unverified | Record tested models and results; missing records do not prove testing never happened |

## Passed
M1 M2 M3 M4 M5 M7 M8 S1 S2 S3 S4 S5 S6 S7 S8 C1 C2 C3 C4 C5 C6 C7 C8 C10 T1.

## Not applicable
C9: no output template. X1 to X6: no scripts. T3: no changes assessed.

Next step: Request fix mode for M6; the C11 workflow change additionally requires approval.
```

### C9 Template strictness

An output template must say how binding it is. Strict: "ALWAYS use this exact template structure." Flexible: "Here is a sensible default; adapt sections to the analysis." A template with no stated strictness gets followed inconsistently.

### C10 Decision points

When the workflow branches, name the condition and the branch.

Good:

```markdown
1. Determine the modification type:
   Creating new content? Follow "Creation workflow" below.
   Editing existing content? Follow "Editing workflow" below.
```

If a branch grows long, move it to its own file and tell the model which file to read for which case.

### C11 Tool assumptions

Name MCP tools with their server prefix (`BigQuery:bigquery_schema`, `GitHub:create_issue`). Without the prefix the model may not find the tool when several servers are present.

Do not assume a package is installed. Bad: "Use the pdf library to process the file." Good: "Install with `pip install pypdf`, then `from pypdf import PdfReader`."

## X. Executable code

Apply only when the skill ships scripts.

### X1 Solve, do not defer

A script that crashes on a predictable condition leaves the model to guess. Handle the condition in the script.

Bad: `return open(path).read()`. Good: catch `FileNotFoundError`, create the file with a default or print a specific message and return a safe value.

### X2 Justified constants

Every number has a one-line reason. If the author cannot explain the value, the model cannot pick a better one.

Bad: `TIMEOUT = 47`. Good: `REQUEST_TIMEOUT = 30  # typical request completes within 30 s; margin for slow links`.

### X3 Dependencies

SKILL.md lists the interpreter version and the packages a script needs, with the install command. Hosts differ: some can install from PyPI or npm, some have no network. Say which the skill assumes.

### X4 Actionable errors

A validator's message names the problem and the valid alternatives, so the model can fix it without re-reading the whole input.

Good: `Field 'signature_date' not found. Available fields: customer_name, order_total, signature_date_signed`. Bad: `Invalid field`.

### X5 Plan, validate, execute

For batch edits, destructive changes or complex rules, the script writes a plan file first, a validator checks the plan, and only then does execution run. Errors surface before anything is changed, and the plan is reviewable.

### X6 Usage documentation

Each script prints usage with `--help` or has a header comment stating arguments, outputs and exit codes.

## T. Testing

### T1 Evaluations

At least three evaluation scenarios exist, each with a request, input files (if any) and expected behavior. See the evaluations reference for the format and where to store them. Write the evaluations before expanding the skill, so the skill solves observed gaps rather than imagined ones.

### T2 Model coverage

Test with every model the skill will run on. A smaller model may need more guidance; a larger model may need less explanation. Record which models were tested.

### T3 Observed behavior

Improvements come from watching a fresh model instance use the skill: files read in an unexpected order, references never followed, the same file read repeatedly, bundled files never opened. Each of these points at a specific fix. A change without such an observation is a guess; mark it as one.

## Severity and how to weigh findings

Errors block sharing; the skill will not load or will mislead. Warnings should be fixed unless the author states a reason to keep the current form. Info items are judgment calls; report them, do not insist.

When findings conflict, conciseness (C1) yields to safety: an exact command that prevents a destructive mistake stays even if it adds lines. A workflow checklist (C3) stays even if the body is near the S1 limit; move other content instead.
