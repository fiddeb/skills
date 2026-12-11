#!/usr/bin/env python3
"""Tests for check_skill.py. Run from the skill folder:

    python3 scripts/test_check_skill.py

Each test builds a temporary skill folder, runs the linter on it and asserts on
the rule ids it reports. No network, no fixtures on disk.
"""

import io
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_skill  # noqa: E402

GOOD_DESCRIPTION = (
    "Extracts text and tables from PDF files, fills forms and merges documents. "
    "Use when working with PDF files or when the user mentions PDFs or forms."
)
GOOD_BODY = "# PDF processing\n\n## Workflow\n\n1. Read the file.\n2. Extract text.\n"


def frontmatter(name="pdf-processing", description=GOOD_DESCRIPTION, extra=""):
    return "---\nname: %s\ndescription: '%s'\n%s---\n" % (name, description, extra)


class SkillBuilder:
    """Create a skill folder under a temporary directory."""

    def __init__(self, tmp: Path, folder="pdf-processing"):
        self.dir = tmp / folder
        self.dir.mkdir(parents=True)

    def write(self, rel: str, content: str) -> "SkillBuilder":
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
        return self

    def skill_md(self, fm=None, body=GOOD_BODY) -> "SkillBuilder":
        return self.write("SKILL.md", (fm if fm is not None else frontmatter()) + body)


def rules_of(report, severity=None):
    return sorted({f.rule for f in report.findings if severity is None or f.severity == severity})


class LinterTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def build(self, folder="pdf-processing"):
        return SkillBuilder(self.tmp, folder)

    def run_linter(self, builder):
        return check_skill.check_skill(builder.dir)

    # -- clean baseline -----------------------------------------------------

    def test_clean_skill_has_no_findings(self):
        b = self.build().skill_md()
        r = self.run_linter(b)
        self.assertEqual(r.findings, [], [f.as_dict() for f in r.findings])
        self.assertEqual(r.name, "pdf-processing")
        self.assertEqual(r.body_lines, 6)

    # -- M1 -----------------------------------------------------------------

    def test_missing_frontmatter(self):
        b = self.build().skill_md(fm="", body="# Title\n\nBody\n")
        self.assertIn("M1", rules_of(self.run_linter(b), "error"))

    def test_unclosed_frontmatter(self):
        b = self.build().skill_md(fm="---\nname: pdf-processing\n", body="# Title\n")
        self.assertIn("M1", rules_of(self.run_linter(b), "error"))

    def test_tab_in_frontmatter(self):
        fm = "---\nname: pdf-processing\ndescription:\t'%s'\n---\n" % GOOD_DESCRIPTION
        b = self.build().skill_md(fm=fm)
        self.assertIn("M1", rules_of(self.run_linter(b), "error"))

    # -- M2 / M3 ------------------------------------------------------------

    def test_name_with_uppercase_and_underscore(self):
        b = self.build("PDF_Tools").skill_md(fm=frontmatter(name="PDF_Tools"))
        self.assertIn("M2", rules_of(self.run_linter(b), "error"))

    def test_name_with_reserved_word(self):
        b = self.build("claude-helper").skill_md(fm=frontmatter(name="claude-helper"))
        self.assertIn("M2", rules_of(self.run_linter(b), "error"))

    def test_name_too_long(self):
        long = "a" * 65
        b = self.build(long).skill_md(fm=frontmatter(name=long))
        self.assertIn("M2", rules_of(self.run_linter(b), "error"))

    def test_name_missing(self):
        fm = "---\ndescription: '%s'\n---\n" % GOOD_DESCRIPTION
        b = self.build().skill_md(fm=fm)
        self.assertIn("M2", rules_of(self.run_linter(b), "error"))

    def test_name_vague_single_word_is_warning(self):
        for name in ("helper", "files"):
            b = self.build(name).skill_md(fm=frontmatter(name=name))
            r = self.run_linter(b)
            self.assertIn("M2", rules_of(r, "warning"))
            self.assertNotIn("M2", rules_of(r, "error"))

    def test_name_vague_compound_is_warning(self):
        b = self.build("data-tools").skill_md(fm=frontmatter(name="data-tools"))
        r = self.run_linter(b)
        self.assertIn("M2", rules_of(r, "warning"))

    def test_name_domain_plus_generic_word_is_fine(self):
        b = self.build("pdf-tools").skill_md(fm=frontmatter(name="pdf-tools"))
        self.assertNotIn("M2", rules_of(self.run_linter(b)))

    def test_name_folder_mismatch(self):
        b = self.build("other-folder").skill_md()
        r = self.run_linter(b)
        self.assertIn("M3", rules_of(r, "error"))
        self.assertNotIn("M2", rules_of(r))

    # -- M4 .. M8 -----------------------------------------------------------

    def test_description_missing(self):
        b = self.build().skill_md(fm="---\nname: pdf-processing\n---\n")
        self.assertIn("M4", rules_of(self.run_linter(b), "error"))

    def test_description_too_long(self):
        b = self.build().skill_md(fm=frontmatter(description="Use when " + "x" * 1030))
        self.assertIn("M4", rules_of(self.run_linter(b), "error"))

    def test_description_with_xml_tag(self):
        b = self.build().skill_md(fm=frontmatter(description="Extracts <b>PDF</b> text. Use when the user mentions PDFs."))
        self.assertIn("M4", rules_of(self.run_linter(b), "error"))

    def test_description_first_person(self):
        b = self.build().skill_md(fm=frontmatter(description="I can help you process Excel files. Use when the user has spreadsheets."))
        self.assertIn("M5", rules_of(self.run_linter(b), "warning"))

    def test_description_second_person(self):
        b = self.build().skill_md(fm=frontmatter(description="You can use this to process Excel files. Use when spreadsheets appear."))
        self.assertIn("M5", rules_of(self.run_linter(b), "warning"))

    def test_description_without_trigger(self):
        b = self.build().skill_md(fm=frontmatter(description="Extracts text and tables from PDF files and merges documents."))
        self.assertIn("M6", rules_of(self.run_linter(b), "warning"))

    def test_description_too_short(self):
        b = self.build().skill_md(fm=frontmatter(description="Helps with documents."))
        r = self.run_linter(b)
        self.assertIn("M8", rules_of(r, "warning"))
        self.assertIn("M6", rules_of(r, "warning"))

    def test_description_vague_phrase(self):
        b = self.build().skill_md(fm=frontmatter(description="A helpful skill that helps with files. Use when the user needs help."))
        self.assertIn("M8", rules_of(self.run_linter(b), "warning"))

    # -- M7 and quoting -----------------------------------------------------

    def test_unquoted_colon_is_error(self):
        fm = "---\nname: pdf-processing\ndescription: Use when: working with PDFs and forms today\n---\n"
        b = self.build().skill_md(fm=fm)
        self.assertIn("M7", rules_of(self.run_linter(b), "error"))

    def test_quoted_colon_is_fine(self):
        b = self.build().skill_md(fm=frontmatter(description="Use when: working with PDF files, forms or document extraction."))
        self.assertNotIn("M7", rules_of(self.run_linter(b)))

    def test_unquoted_special_start(self):
        fm = "---\nname: pdf-processing\ndescription: *Extracts PDF text. Use when the user mentions PDFs.\n---\n"
        b = self.build().skill_md(fm=fm)
        self.assertIn("M7", rules_of(self.run_linter(b), "error"))

    def test_multiline_quoted_description(self):
        fm = "---\nname: pdf-processing\ndescription: 'Extracts text and tables from PDF files.\n  Use when the user mentions PDFs or forms.'\n---\n"
        b = self.build().skill_md(fm=fm)
        r = self.run_linter(b)
        self.assertEqual(rules_of(r), [])

    def test_block_scalar_description(self):
        fm = "---\nname: pdf-processing\ndescription: >\n  Extracts text and tables from PDF files.\n  Use when the user mentions PDFs or forms.\n---\n"
        b = self.build().skill_md(fm=fm)
        self.assertEqual(rules_of(self.run_linter(b)), [])

    def test_nested_mapping_is_tolerated(self):
        b = self.build().skill_md(fm=frontmatter(extra="metadata:\n  author: me\n  version: 1\n"))
        self.assertEqual(rules_of(self.run_linter(b)), [])

    def test_escaped_single_quote(self):
        b = self.build().skill_md(fm=frontmatter(description="Reads the user''s PDF files and extracts text. Use when the user mentions PDFs."))
        self.assertEqual(rules_of(self.run_linter(b)), [])

    # -- S1 -----------------------------------------------------------------

    def test_body_over_limit_is_error(self):
        body = "# Title\n" + "line\n" * 505
        b = self.build().skill_md(body=body)
        r = self.run_linter(b)
        self.assertIn("S1", rules_of(r, "error"))

    def test_body_near_limit_is_warning(self):
        body = "# Title\n" + "line\n" * 420
        b = self.build().skill_md(body=body)
        r = self.run_linter(b)
        self.assertIn("S1", rules_of(r, "warning"))
        self.assertNotIn("S1", rules_of(r, "error"))

    def test_empty_body_is_error(self):
        b = self.build().skill_md(body="\n\n")
        self.assertIn("S1", rules_of(self.run_linter(b), "error"))

    # -- S2 / S3 / S4 -------------------------------------------------------

    def test_broken_link(self):
        b = self.build().skill_md(body=GOOD_BODY + "\nSee [guide](./references/missing.md).\n")
        self.assertIn("S2", rules_of(self.run_linter(b), "error"))

    def test_external_links_are_ignored(self):
        body = GOOD_BODY + "\nSee [docs](https://example.com/x) and [top](#workflow).\n"
        b = self.build().skill_md(body=body)
        self.assertNotIn("S2", rules_of(self.run_linter(b)))

    def test_link_outside_skill_is_info(self):
        (self.tmp / "outside.md").write_text("x\n", encoding="utf-8")
        b = self.build().skill_md(body=GOOD_BODY + "\nSee [outside](../outside.md).\n")
        r = self.run_linter(b)
        self.assertIn("S2", rules_of(r, "info"))
        self.assertNotIn("S2", rules_of(r, "error"))

    def test_nested_reference_is_warning(self):
        b = (self.build()
             .skill_md(body=GOOD_BODY + "\nSee [advanced](./references/advanced.md).\n")
             .write("references/advanced.md", "# Advanced\n\nSee [details](./details.md).\n")
             .write("references/details.md", "# Details\n\nThe content.\n"))
        r = self.run_linter(b)
        self.assertIn("S3", rules_of(r, "warning"))
        self.assertIn("S6", rules_of(r, "warning"))

    def test_sibling_reference_linked_from_skill_md_is_fine(self):
        body = GOOD_BODY + "\nSee [advanced](./references/advanced.md) and [details](./references/details.md).\n"
        b = (self.build()
             .skill_md(body=body)
             .write("references/advanced.md", "# Advanced\n\nSee [details](./details.md).\n")
             .write("references/details.md", "# Details\n\nThe content.\n"))
        self.assertNotIn("S3", rules_of(self.run_linter(b)))

    def test_long_reference_without_toc(self):
        long_ref = "# Reference\n\n" + "Line.\n" * 120
        b = (self.build()
             .skill_md(body=GOOD_BODY + "\nSee [reference](./references/api_reference.md).\n")
             .write("references/api_reference.md", long_ref))
        self.assertIn("S4", rules_of(self.run_linter(b), "warning"))

    def test_long_reference_with_toc(self):
        long_ref = "# Reference\n\n## Contents\n\n- A\n- B\n\n" + "Line.\n" * 120
        b = (self.build()
             .skill_md(body=GOOD_BODY + "\nSee [reference](./references/api_reference.md).\n")
             .write("references/api_reference.md", long_ref))
        self.assertNotIn("S4", rules_of(self.run_linter(b)))

    # -- S5 / C7 ------------------------------------------------------------

    def test_windows_path(self):
        b = self.build().skill_md(body=GOOD_BODY + "\nRun scripts\\helper.py first.\n")
        self.assertIn("S5", rules_of(self.run_linter(b), "warning"))

    def test_regex_escape_is_not_a_windows_path(self):
        b = self.build().skill_md(body=GOOD_BODY + "\nMatch `foo\\.md` and `\\d+\\.py` with a regex.\n")
        self.assertNotIn("S5", rules_of(self.run_linter(b)))

    def test_ignore_marker_suppresses_s5_and_c7(self):
        body = GOOD_BODY + "\n<!-- skill-review:ignore --> Bad: scripts\\helper.py before August 2025.\n"
        b = self.build().skill_md(body=body)
        r = self.run_linter(b)
        self.assertNotIn("S5", rules_of(r))
        self.assertNotIn("C7", rules_of(r))

    def test_time_sensitive_candidate(self):
        b = self.build().skill_md(body=GOOD_BODY + "\nBefore August 2025 use the v1 endpoint. Currently v2 is preferred.\n")
        r = self.run_linter(b)
        self.assertIn("C7", rules_of(r, "info"))
        self.assertEqual(sum(1 for f in r.findings if f.rule == "C7"), 1)

    def test_time_sensitive_inside_details_is_ignored(self):
        body = GOOD_BODY + "\n<details>\n<summary>Legacy</summary>\nBefore August 2025 use v1.\n</details>\n"
        b = self.build().skill_md(body=body)
        self.assertNotIn("C7", rules_of(self.run_linter(b)))

    def test_time_sensitive_under_old_patterns_heading_is_ignored(self):
        body = GOOD_BODY + "\n## Old patterns\n\nBefore August 2025 use v1.\n\n## Current\n\nRecently we moved.\n"
        b = self.build().skill_md(body=body)
        r = self.run_linter(b)
        c7 = [f for f in r.findings if f.rule == "C7"]
        self.assertEqual(len(c7), 1)
        self.assertIn("Recently", c7[0].message)

    # -- S6 / S7 / S8 -------------------------------------------------------

    def test_orphan_file_is_warning(self):
        b = self.build().skill_md().write("references/extra.md", "# Extra\n")
        self.assertIn("S6", rules_of(self.run_linter(b), "warning"))

    def test_file_mentioned_by_basename_is_fine(self):
        b = self.build().skill_md(body=GOOD_BODY + "\nLoad extra.md when needed.\n").write("references/extra.md", "# Extra\n")
        self.assertNotIn("S6", rules_of(self.run_linter(b)))

    def test_file_whose_folder_is_mentioned_is_info(self):
        b = self.build().skill_md(body=GOOD_BODY + "\nScenarios live in `evals/`.\n").write("evals/cases.json", "[]\n")
        r = self.run_linter(b)
        self.assertIn("S6", rules_of(r, "info"))
        self.assertNotIn("S6", rules_of(r, "warning"))

    def test_many_unnamed_files_in_one_folder_are_grouped(self):
        b = self.build().skill_md()
        for i in range(8):
            b.write("test/fixtures/case_%d.json" % i, "{}\n")
        r = self.run_linter(b)
        s6 = [f for f in r.findings if f.rule == "S6"]
        self.assertEqual(len(s6), 1)
        self.assertEqual(s6[0].file, "test")
        self.assertIn("8 files under test/", s6[0].message)

    def test_hidden_and_cache_files_are_skipped(self):
        b = (self.build().skill_md()
             .write(".DS_Store", "")
             .write("scripts/__pycache__/x.pyc", "")
             .write(".hidden/notes.md", "# n\n"))
        self.assertEqual(rules_of(self.run_linter(b)), [])

    def test_script_without_intent_is_info(self):
        b = self.build().skill_md(body=GOOD_BODY + "\nThere is also scripts/helper.py.\n").write("scripts/helper.py", "print(1)\n")
        self.assertIn("S7", rules_of(self.run_linter(b), "info"))

    def test_script_with_run_intent_is_fine(self):
        b = self.build().skill_md(body=GOOD_BODY + "\nRun `python3 scripts/helper.py` to extract fields.\n").write("scripts/helper.py", "print(1)\n")
        self.assertNotIn("S7", rules_of(self.run_linter(b)))

    def test_undescriptive_file_name(self):
        b = self.build().skill_md(body=GOOD_BODY + "\nSee [doc2](./references/doc2.md).\n").write("references/doc2.md", "# x\n")
        self.assertIn("S8", rules_of(self.run_linter(b), "info"))

    # -- driver -------------------------------------------------------------

    def test_discover_folder_of_skills(self):
        self.build("alpha-skill").skill_md(fm=frontmatter(name="alpha-skill"))
        self.build("beta-skill").skill_md(fm=frontmatter(name="beta-skill"))
        dirs = check_skill.discover_skill_dirs(str(self.tmp))
        self.assertEqual([d.name for d in dirs], ["alpha-skill", "beta-skill"])

    def test_discover_skill_md_path(self):
        b = self.build().skill_md()
        self.assertEqual(check_skill.discover_skill_dirs(str(b.dir / "SKILL.md")), [b.dir])

    def test_main_exit_codes(self):
        good = self.build("good-skill").skill_md(fm=frontmatter(name="good-skill"))
        bad = self.build("bad-skill").skill_md(fm=frontmatter(name="mismatch"))
        warn = self.build("warn-skill").skill_md(fm=frontmatter(name="warn-skill", description="Extracts text from PDF files and merges documents."))
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(check_skill.main([str(good.dir)]), 0)
            self.assertEqual(check_skill.main([str(bad.dir)]), 1)
            self.assertEqual(check_skill.main([str(warn.dir)]), 0)
            self.assertEqual(check_skill.main([str(warn.dir), "--strict"]), 1)
            self.assertEqual(check_skill.main([str(self.tmp / "nope")]), 2)
            self.assertEqual(check_skill.main([]), 2)
            self.assertEqual(check_skill.main(["--list-rules"]), 0)

    def test_json_output_shape(self):
        b = self.build("other-folder").skill_md()
        buf = io.StringIO()
        with redirect_stdout(buf):
            check_skill.main([str(b.dir), "--json"])
        import json
        data = json.loads(buf.getvalue())
        self.assertEqual(len(data["skills"]), 1)
        self.assertEqual(data["skills"][0]["name"], "pdf-processing")
        self.assertEqual(data["summary"]["error"], 1)
        self.assertEqual(data["skills"][0]["findings"][0]["rule"], "M3")

    def test_findings_sorted_by_severity_then_rule(self):
        b = (self.build("other-folder")
             .skill_md(fm=frontmatter(description="Extracts text from PDF files and merges documents."),
                       body=GOOD_BODY + "\nSee [x](./nope.md).\n"))
        r = self.run_linter(b)
        sev = [f.severity for f in r.findings]
        self.assertEqual(sev, sorted(sev, key=lambda s: check_skill.SEVERITY_ORDER[s]))

    def test_unreadable_skill_md_returns_exit_2(self):
        b = self.build("unreadable-skill").skill_md(fm=frontmatter(name="unreadable-skill"))
        skill_md = b.dir / "SKILL.md"
        err = io.StringIO()
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            os.chmod(skill_md, 0)
            try:
                with redirect_stdout(io.StringIO()), redirect_stderr(err):
                    code = check_skill.main([str(b.dir)])
            finally:
                os.chmod(skill_md, 0o644)
        else:
            from unittest.mock import patch
            with patch.object(Path, "read_text", side_effect=PermissionError(13, "Permission denied", str(skill_md))):
                with redirect_stdout(io.StringIO()), redirect_stderr(err):
                    code = check_skill.main([str(b.dir)])
        self.assertEqual(code, 2)
        self.assertIn("cannot read", err.getvalue())
        self.assertIn("SKILL.md", err.getvalue())

    def test_unreadable_reference_returns_exit_2(self):
        b = (self.build("unreadable-ref")
             .skill_md(fm=frontmatter(name="unreadable-ref"), body=GOOD_BODY + "\nSee [ref](./references/guide.md).\n")
             .write("references/guide.md", "# Guide\n"))
        ref = b.dir / "references/guide.md"
        err = io.StringIO()
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            os.chmod(ref, 0)
            try:
                with redirect_stdout(io.StringIO()), redirect_stderr(err):
                    code = check_skill.main([str(b.dir)])
            finally:
                os.chmod(ref, 0o644)
        else:
            orig_read = Path.read_text
            def fake_read(p, *a, **kw):
                if p.resolve() == ref.resolve():
                    raise PermissionError(13, "Permission denied", str(p))
                return orig_read(p, *a, **kw)
            from unittest.mock import patch
            with patch.object(Path, "read_text", autospec=True, side_effect=fake_read):
                with redirect_stdout(io.StringIO()), redirect_stderr(err):
                    code = check_skill.main([str(b.dir)])
        self.assertEqual(code, 2)
        self.assertIn("cannot read", err.getvalue())
        self.assertIn("guide.md", err.getvalue())

    def test_unreadable_directory_returns_exit_2(self):
        locked = self.tmp / "locked-collection"
        locked.mkdir()
        err = io.StringIO()
        if hasattr(os, "geteuid") and os.geteuid() != 0:
            os.chmod(locked, 0)
            try:
                with redirect_stdout(io.StringIO()), redirect_stderr(err):
                    code = check_skill.main([str(locked)])
            finally:
                os.chmod(locked, 0o755)
        else:
            from unittest.mock import patch
            with patch.object(Path, "iterdir", side_effect=PermissionError(13, "Permission denied", str(locked))):
                with redirect_stdout(io.StringIO()), redirect_stderr(err):
                    code = check_skill.main([str(locked)])
        self.assertEqual(code, 2)
        self.assertIn("cannot inspect", err.getvalue())
        self.assertIn("locked-collection", err.getvalue())

    def test_self_check_passes_without_errors(self):
        here = Path(__file__).resolve().parent.parent
        r = check_skill.check_skill(here)
        self.assertEqual(rules_of(r, "error"), [], [f.as_dict() for f in r.findings if f.severity == "error"])
        self.assertEqual(rules_of(r, "warning"), [], [f.as_dict() for f in r.findings if f.severity == "warning"])


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    unittest.main(verbosity=1)
