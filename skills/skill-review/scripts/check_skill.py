#!/usr/bin/env python3
"""Lint a skill folder against the mechanical rules (series M and S, plus C7 candidates).

Usage:
    python3 check_skill.py <skill-dir | SKILL.md | folder-of-skills> [...] [--json] [--strict]
    python3 check_skill.py --list-rules

Exit codes:
    0  no errors (warnings and info allowed; with --strict, no warnings either)
    1  at least one error (or one warning with --strict)
    2  usage error, no SKILL.md found at a given path, or a file could not be read

Standard library only. Requires Python 3.8 or newer.

Rule ids match the index in SKILL.md and the entries in references/rubric.md.
A line containing the marker "skill-review:ignore" is skipped by the S5 and C7
pattern checks so a rubric can show a bad example on purpose.
"""

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict, Iterator, List, Optional, Tuple
from urllib.parse import unquote

# Limits come from the Agent Skills specification and best-practices guide.
NAME_MAX_CHARS = 64
DESCRIPTION_MAX_CHARS = 1024
BODY_MAX_LINES = 500          # hard limit from the guide
BODY_WARN_LINES = 400         # 80 % of the limit; warn before it is reached
REFERENCE_TOC_LINES = 100     # files longer than this need a table of contents
TOC_SEARCH_LINES = 40         # a contents list belongs near the top
DESCRIPTION_MIN_WORDS = 6     # below this a description cannot discriminate between skills
S6_GROUP_THRESHOLD = 5        # from this many unnamed files in one top-level folder, report the folder once instead of each file

IGNORE_MARKER = "skill-review:ignore"

RULES: Dict[str, Tuple[str, str]] = {
    "M1": ("error", "Frontmatter opens on line 1, closes with ---, parses as flat YAML, no tabs"),
    "M2": ("error", "name: 1-64 chars, ^[a-z0-9]+(-[a-z0-9]+)*$, not 'anthropic'/'claude', not vague (warning)"),
    "M3": ("error", "name equals the folder name"),
    "M4": ("error", "description: non-empty, at most 1024 chars, no XML tags"),
    "M5": ("warning", "description is written in third person"),
    "M6": ("warning", "description states what the skill does and when to use it"),
    "M7": ("error", "no unquoted value contains ': ' or starts with a YAML special character"),
    "M8": ("warning", "description is specific (not vague, not too short)"),
    "S1": ("error", "SKILL.md body at most 500 lines (warning above 400)"),
    "S2": ("error", "every relative link resolves to an existing file"),
    "S3": ("warning", "references are one level deep from SKILL.md"),
    "S4": ("warning", "reference files over 100 lines open with a table of contents"),
    "S5": ("warning", "paths use forward slashes"),
    "S6": ("warning", "every bundled file is named in SKILL.md"),
    "S7": ("info", "each script is introduced with run or see"),
    "S8": ("info", "file names describe their content"),
    "C7": ("info", "candidate time-sensitive statement (confirm by reading)"),
}

SEVERITY_ORDER = {"error": 0, "warning": 1, "info": 2}

NAME_RE = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
RESERVED_NAME_RE = re.compile(r"anthropic|claude", re.I)
# Generic tokens from the naming guide; a name made solely of these cannot distinguish a skill.
VAGUE_NAME_TOKENS = {
    "helper", "helpers", "util", "utils", "tool", "tools",
    "document", "documents", "doc", "docs", "data", "file", "files",
    "misc", "general", "stuff", "thing", "things", "skill", "skills",
}
XML_TAG_RE = re.compile(r"<[A-Za-z/][^>]*>")
FIRST_PERSON_RE = re.compile(r"(^|[^A-Za-z])I (can|will|help|am|do|analyze|generate|create)\b|\bI'm\b|\bI'll\b")
SECOND_PERSON_RE = re.compile(r"\byou can use (this|it)\b|\bhelps you\b|\blets you\b|\ballows you\b", re.I)
TRIGGER_RE = re.compile(
    r"\buse (when|for|whenever|if|this|to|on|after|before|during|in|with|instead)\b"
    r"|\bapplies (when|to|for)\b"
    r"|\btrigger"
    r"|\bwhen (the user|a user|asked|working|writing|reviewing|creating|debugging|migrating|you)\b"
    r"|\bmust always apply\b"
    r"|\bfor (requests|tasks|questions) (about|involving|on)\b",
    re.I,
)
VAGUE_DESCRIPTION_RE = re.compile(
    r"^(a )?(helpful|useful|general)?\s*(skill|helper|tool)?\s*"
    r"(that )?(helps?|does|processes|handles|works) (with |on )?(stuff|things|data|files|documents|tasks)\b",
    re.I,
)
YAML_SPECIAL_START = set("[]{}&*!|>%@`")

LINK_RE = re.compile(r"\[([^\]]*)\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
EXTERNAL_LINK_PREFIXES = ("http://", "https://", "mailto:", "data:", "vscode:", "file:", "#")

WIN_PATH_RE = re.compile(r"(?<![\w\\])[A-Za-z0-9_.-]+(?:\\[A-Za-z0-9_.-]+)+\.[a-z0-9]{1,5}\b")
TOC_HEADING_RE = re.compile(r"^\s*(#{1,6}\s+)?\**\s*(table of )?contents\b", re.I)
OLD_PATTERNS_HEADING_RE = re.compile(r"old patterns|legacy|deprecated|history|changelog", re.I)
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+(.*)$")
MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
TIME_SENSITIVE_RE = re.compile(
    r"\b(before|after|until|as of|since|starting|prior to)\s+(?:(?:" + MONTHS + r")\s+)?(?:19|20)\d{2}\b"
    r"|\b(currently|recently|at the time of writing|for now|latest version|the new (api|version|release))\b",
    re.I,
)

SCRIPT_SUFFIXES = {".py", ".sh", ".bash", ".zsh", ".js", ".mjs", ".ts", ".rb", ".ps1"}
RUN_INTENT_RE = re.compile(r"\b(run|runs|execute|executes|invoke|invokes|call|calls)\b|\b(python3?|bash|sh|node|npx|ruby|pwsh)\s", re.I)
READ_INTENT_RE = re.compile(r"\b(see|read|consult|reference|open)\b", re.I)
BAD_STEM_RE = re.compile(r"^(doc|docs|file|notes?|misc|temp|tmp|new|untitled|stuff|data|info|other|readme2)\d*$", re.I)

SKIP_DIR_NAMES = {"__pycache__", "node_modules", ".git", ".venv", "venv"}
SKIP_SUFFIXES = {".pyc", ".pyo", ".DS_Store"}


class Finding:
    def __init__(self, rule: str, file: str, line: int, message: str, severity: Optional[str] = None) -> None:
        self.rule = rule
        self.severity = severity or RULES[rule][0]
        self.file = file
        self.line = line
        self.message = message

    def as_dict(self) -> Dict[str, object]:
        return {"rule": self.rule, "severity": self.severity, "file": self.file, "line": self.line, "message": self.message}


class SkillReport:
    def __init__(self, skill_dir: Path) -> None:
        self.skill_dir = skill_dir
        self.name: Optional[str] = None
        self.body_lines = 0
        self.findings: List[Finding] = []

    def add(self, rule: str, file: Path, line: int, message: str, severity: Optional[str] = None) -> None:
        rel = self._rel(file)
        self.findings.append(Finding(rule, rel, line, message, severity))

    def _rel(self, file: Path) -> str:
        try:
            return file.resolve().relative_to(self.skill_dir.resolve()).as_posix()
        except ValueError:
            return file.as_posix()

    def counts(self) -> Dict[str, int]:
        out = {"error": 0, "warning": 0, "info": 0}
        for f in self.findings:
            out[f.severity] += 1
        return out

    def as_dict(self) -> Dict[str, object]:
        self.sort()
        return {
            "skill": self.skill_dir.as_posix(),
            "name": self.name,
            "body_lines": self.body_lines,
            "findings": [f.as_dict() for f in self.findings],
            "summary": self.counts(),
        }

    def sort(self) -> None:
        self.findings.sort(key=lambda f: (SEVERITY_ORDER[f.severity], f.rule, f.file, f.line))


# ---------------------------------------------------------------------------
# Frontmatter
# ---------------------------------------------------------------------------

def split_frontmatter(lines: List[str]) -> Tuple[Optional[List[str]], List[str], int]:
    """Return (frontmatter_lines, body_lines, body_start_index). frontmatter is None when absent or unclosed."""
    if not lines or lines[0].strip() != "---":
        return None, lines, 0
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return lines[1:i], lines[i + 1:], i + 1
    return None, lines, 0


def _find_closing_quote(buf: str, quote: str) -> Optional[int]:
    i = 0
    while i < len(buf):
        ch = buf[i]
        if quote == "'" and ch == "'":
            if i + 1 < len(buf) and buf[i + 1] == "'":
                i += 2
                continue
            return i
        if quote == '"':
            if ch == "\\":
                i += 2
                continue
            if ch == '"':
                return i
        i += 1
    return None


def parse_flat_yaml(fm_lines: List[str], report: SkillReport, file: Path) -> Dict[str, Tuple[str, int, str]]:
    """Parse the flat key: value frontmatter used by SKILL.md. Values: (text, line_number, kind)."""
    data: Dict[str, Tuple[str, int, str]] = {}
    i = 0
    while i < len(fm_lines):
        line = fm_lines[i]
        lineno = i + 2  # 1-based, after the opening ---
        if "\t" in line:
            report.add("M1", file, lineno, "tab character in frontmatter; YAML requires spaces")
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z0-9_-]+):(?:\s+(.*))?$", line)
        if not m:
            report.add("M1", file, lineno, "cannot parse line as 'key: value': %r" % stripped)
            i += 1
            continue
        key, raw = m.group(1), (m.group(2) or "").rstrip()

        if raw in (">", "|", ">-", "|-", ">+", "|+"):
            block: List[str] = []
            i += 1
            while i < len(fm_lines) and (fm_lines[i].startswith(" ") or not fm_lines[i].strip()):
                block.append(fm_lines[i].strip())
                i += 1
            joined = " ".join(b for b in block if b) if raw.startswith(">") else "\n".join(block)
            data[key] = (joined.strip(), lineno, "block")
            continue

        if raw and raw[0] in "'\"":
            quote = raw[0]
            buf = raw[1:]
            value = None
            while value is None:
                idx = _find_closing_quote(buf, quote)
                if idx is not None:
                    value = buf[:idx]
                    break
                i += 1
                if i >= len(fm_lines):
                    report.add("M1", file, lineno, "unterminated quoted value for '%s'" % key)
                    value = buf
                    break
                buf += " " + fm_lines[i].strip()
            value = value.replace("''", "'") if quote == "'" else value.replace('\\"', '"')
            data[key] = (value, lineno, "quoted")
            i += 1
            continue

        if raw == "":
            j = i + 1
            nested = False
            while j < len(fm_lines) and (fm_lines[j].startswith(" ") or not fm_lines[j].strip()):
                if fm_lines[j].strip():
                    nested = True
                j += 1
            data[key] = ("", lineno, "nested" if nested else "empty")
            i = j
            continue

        value = re.sub(r"\s+#.*$", "", raw)
        if ": " in value or value.endswith(":"):
            report.add("M7", file, lineno, "unquoted value for '%s' contains a colon; wrap it in single quotes" % key)
        elif value[0] in YAML_SPECIAL_START or value.startswith(("- ", "? ")):
            report.add("M7", file, lineno, "unquoted value for '%s' starts with %r; wrap it in single quotes" % (key, value[0]))
        data[key] = (value, lineno, "plain")
        i += 1
    return data


def check_metadata(data: Dict[str, Tuple[str, int, str]], report: SkillReport, file: Path) -> None:
    name_entry = data.get("name")
    if not name_entry or not name_entry[0]:
        report.add("M2", file, name_entry[1] if name_entry else 1, "name is missing or empty")
    else:
        name, line, _ = name_entry
        report.name = name
        if len(name) > NAME_MAX_CHARS:
            report.add("M2", file, line, "name has %d characters; maximum is %d" % (len(name), NAME_MAX_CHARS))
        if not NAME_RE.fullmatch(name):
            report.add("M2", file, line, "name %r must match ^[a-z0-9]+(-[a-z0-9]+)*$" % name)
        if RESERVED_NAME_RE.search(name):
            report.add("M2", file, line, "name %r contains a reserved word (anthropic, claude)" % name)
        tokens = set(name.lower().split("-"))
        if tokens and tokens.issubset(VAGUE_NAME_TOKENS):
            report.add("M2", file, line, "name %r is vague; use a specific domain or activity name" % name, severity="warning")
        if name != report.skill_dir.name:
            report.add("M3", file, line, "name %r does not match folder %r" % (name, report.skill_dir.name))

    desc_entry = data.get("description")
    if not desc_entry or not desc_entry[0].strip():
        report.add("M4", file, desc_entry[1] if desc_entry else 1, "description is missing or empty")
        return
    desc, line, _ = desc_entry
    if len(desc) > DESCRIPTION_MAX_CHARS:
        report.add("M4", file, line, "description has %d characters; maximum is %d" % (len(desc), DESCRIPTION_MAX_CHARS))
    if XML_TAG_RE.search(desc):
        report.add("M4", file, line, "description contains an XML tag")
    if FIRST_PERSON_RE.search(desc) or SECOND_PERSON_RE.search(desc):
        report.add("M5", file, line, "description uses first or second person; write it in third person")
    if not TRIGGER_RE.search(desc):
        report.add("M6", file, line, "description has no trigger phrase (for example 'Use when ...')")
    words = len(desc.split())
    if words < DESCRIPTION_MIN_WORDS:
        report.add("M8", file, line, "description has %d words; too short to discriminate between skills" % words)
    if VAGUE_DESCRIPTION_RE.search(desc):
        report.add("M8", file, line, "description is vague; name the artifacts and actions a user would type")


# ---------------------------------------------------------------------------
# Links and files
# ---------------------------------------------------------------------------

def iter_links(path: Path, text: str) -> Iterator[Tuple[int, str]]:
    for lineno, line in enumerate(text.splitlines(), start=1):
        for m in LINK_RE.finditer(line):
            target = m.group(2)
            if target.startswith(EXTERNAL_LINK_PREFIXES) or "{{" in target:
                continue
            target = target.split("#", 1)[0]
            if target:
                yield lineno, target


def resolve_link(from_file: Path, target: str) -> Path:
    return (from_file.parent / unquote(target)).resolve()


def is_inside(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def iter_bundled_files(skill_dir: Path) -> Iterator[Path]:
    for p in sorted(skill_dir.rglob("*")):
        if not p.is_file():
            continue
        if any(part in SKIP_DIR_NAMES or part.startswith(".") for part in p.relative_to(skill_dir).parts[:-1]):
            continue
        if p.name.startswith(".") or p.suffix in SKIP_SUFFIXES or p.name in SKIP_SUFFIXES:
            continue
        yield p


class ReadError(OSError):
    """Raised when a skill file or directory cannot be read."""


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            return path.read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            raise ReadError(exc.errno, exc.strerror or str(exc), str(path)) from exc
    except OSError as exc:
        raise ReadError(exc.errno, exc.strerror or str(exc), str(path)) from exc


def check_links(skill_dir: Path, skill_md: Path, skill_text: str, report: SkillReport) -> List[Path]:
    """Check S2 for SKILL.md and return the level-one markdown references inside the skill folder."""
    level_one: List[Path] = []
    for lineno, target in iter_links(skill_md, skill_text):
        resolved = resolve_link(skill_md, target)
        if not resolved.exists():
            report.add("S2", skill_md, lineno, "link target does not exist: %s" % target)
            continue
        if not is_inside(resolved, skill_dir):
            report.add("S2", skill_md, lineno, "link leaves the skill folder (%s); the skill is not self-contained" % target, severity="info")
            continue
        if resolved.suffix.lower() == ".md" and resolved != skill_md.resolve() and resolved not in level_one:
            level_one.append(resolved)
    return level_one


def check_reference_files(skill_dir: Path, skill_md: Path, level_one: List[Path], report: SkillReport) -> None:
    level_one_set = {p.resolve() for p in level_one}
    for ref in sorted(skill_dir.rglob("*.md")):
        if ref.resolve() == skill_md.resolve():
            continue
        if any(part in SKIP_DIR_NAMES or part.startswith(".") for part in ref.relative_to(skill_dir).parts[:-1]):
            continue
        text = read_text(ref)
        lines = text.splitlines()
        for lineno, target in iter_links(ref, text):
            resolved = resolve_link(ref, target)
            if not resolved.exists():
                report.add("S2", ref, lineno, "link target does not exist: %s" % target)
                continue
            if resolved.suffix.lower() == ".md" and is_inside(resolved, skill_dir) \
                    and resolved not in level_one_set and resolved != skill_md.resolve():
                report.add("S3", ref, lineno,
                           "links to %s, which SKILL.md does not link; keep references one level deep" % target)
        if len(lines) > REFERENCE_TOC_LINES:
            head = lines[:TOC_SEARCH_LINES]
            if not any(TOC_HEADING_RE.match(l) for l in head):
                report.add("S4", ref, 1, "%d lines without a 'Contents' heading in the first %d lines" % (len(lines), TOC_SEARCH_LINES))


def check_text_patterns(skill_dir: Path, report: SkillReport) -> None:
    """S5 (Windows paths) and C7 candidates across every markdown file."""
    for md in sorted(skill_dir.rglob("*.md")):
        if any(part in SKIP_DIR_NAMES or part.startswith(".") for part in md.relative_to(skill_dir).parts[:-1]):
            continue
        in_details = False
        in_old_section = False
        for lineno, line in enumerate(read_text(md).splitlines(), start=1):
            if IGNORE_MARKER in line:
                continue
            h = HEADING_RE.match(line)
            if h:
                in_old_section = bool(OLD_PATTERNS_HEADING_RE.search(h.group(1)))
            if "<details" in line:
                in_details = True
            m = WIN_PATH_RE.search(line)
            if m:
                report.add("S5", md, lineno, "backslash path %r; use forward slashes" % m.group(0))
            if not in_details and not in_old_section:
                t = TIME_SENSITIVE_RE.search(line)
                if t:
                    report.add("C7", md, lineno, "candidate: %r" % t.group(0))
            if "</details>" in line:
                in_details = False


def check_bundled_files(skill_dir: Path, skill_md: Path, skill_text: str, report: SkillReport) -> None:
    """S6 reachability, S7 script intent, S8 file names."""
    skill_lines = skill_text.splitlines()
    unnamed: Dict[str, List[str]] = {}          # top-level folder -> unnamed files (warning)
    folder_only: Dict[str, List[str]] = {}      # top-level folder -> files whose folder is named (info)
    for f in iter_bundled_files(skill_dir):
        if f.resolve() == skill_md.resolve():
            continue
        rel = f.relative_to(skill_dir).as_posix()
        mentioned = rel in skill_text or f.name in skill_text
        if not mentioned:
            parents = [p.as_posix() for p in Path(rel).parents if p.as_posix() != "."]
            # A folder counts as named only when it stands alone ("`evals/`"), not as part of a path to another file.
            if any(re.search(r"(?<![\w./-])%s/(?=[\s`.,;:)]|$)" % re.escape(p), skill_text) for p in parents):
                folder_only.setdefault(Path(rel).parts[0], []).append(rel)
            else:
                unnamed.setdefault(Path(rel).parts[0] if len(Path(rel).parts) > 1 else "", []).append(rel)
        if BAD_STEM_RE.match(f.stem):
            report.add("S8", f, 0, "file name %r does not describe its content" % f.name)
        if f.suffix.lower() in SCRIPT_SUFFIXES and mentioned:
            mention_lines = [l for l in skill_lines if f.name in l or rel in l]
            if not any(RUN_INTENT_RE.search(l) or READ_INTENT_RE.search(l) for l in mention_lines):
                report.add("S7", f, 0, "SKILL.md names %s but does not say whether to run it or read it" % rel)

    for folder, files in sorted(unnamed.items()):
        if folder and len(files) >= S6_GROUP_THRESHOLD:
            sample = ", ".join(Path(x).name for x in files[:3])
            report.add("S6", skill_dir / folder, 0,
                       "%d files under %s/ are not named in SKILL.md (%s, ...); name the folder and say when to read it, "
                       "or state that it is internal to a script" % (len(files), folder, sample))
        else:
            for rel in files:
                report.add("S6", skill_dir / rel, 0, "not named in SKILL.md; the model cannot find it")
    for folder, files in sorted(folder_only.items()):
        if len(files) >= S6_GROUP_THRESHOLD:
            report.add("S6", skill_dir / folder, 0,
                       "%d files under %s/ are reachable only through the folder name; fine if SKILL.md says when to read them"
                       % (len(files), folder), severity="info")
        else:
            for rel in files:
                report.add("S6", skill_dir / rel, 0, "only its folder is named in SKILL.md; say when to read %s" % rel, severity="info")


# ---------------------------------------------------------------------------
# Driver
# ---------------------------------------------------------------------------

def check_skill(skill_dir: Path) -> SkillReport:
    skill_dir = skill_dir.resolve()
    report = SkillReport(skill_dir)
    skill_md = skill_dir / "SKILL.md"
    text = read_text(skill_md)
    lines = text.splitlines()

    fm, body, _ = split_frontmatter(lines)
    if fm is None:
        report.add("M1", skill_md, 1, "frontmatter missing or not closed with ---")
        data: Dict[str, Tuple[str, int, str]] = {}
    else:
        data = parse_flat_yaml(fm, report, skill_md)
    check_metadata(data, report, skill_md)

    while body and not body[-1].strip():
        body.pop()
    report.body_lines = len(body)
    if not any(l.strip() for l in body):
        report.add("S1", skill_md, len(lines), "SKILL.md body is empty")
    elif report.body_lines > BODY_MAX_LINES:
        report.add("S1", skill_md, BODY_MAX_LINES + 1, "body has %d lines; maximum is %d. Move detail into reference files" % (report.body_lines, BODY_MAX_LINES))
    elif report.body_lines > BODY_WARN_LINES:
        report.add("S1", skill_md, BODY_WARN_LINES + 1, "body has %d lines; approaching the %d-line limit" % (report.body_lines, BODY_MAX_LINES), severity="warning")

    level_one = check_links(skill_dir, skill_md, text, report)
    check_reference_files(skill_dir, skill_md, level_one, report)
    check_text_patterns(skill_dir, report)
    check_bundled_files(skill_dir, skill_md, text, report)
    report.sort()
    return report


def discover_skill_dirs(arg: str) -> List[Path]:
    p = Path(arg)
    if p.is_file() and p.name == "SKILL.md":
        return [p.parent]
    if p.is_dir():
        if (p / "SKILL.md").is_file():
            return [p]
        found = sorted(child for child in p.iterdir() if child.is_dir() and (child / "SKILL.md").is_file())
        return found
    return []


def format_text(report: SkillReport) -> str:
    out = ["== %s (name=%s, body=%d lines)" % (report.skill_dir.as_posix(), report.name, report.body_lines)]
    for f in report.findings:
        loc = "%s:%d" % (f.file, f.line) if f.line else f.file
        out.append("%-8s %-3s %s  %s" % (f.severity.upper(), f.rule, loc, f.message))
    c = report.counts()
    out.append("-- %d errors, %d warnings, %d info" % (c["error"], c["warning"], c["info"]))
    return "\n".join(out)


def list_rules() -> str:
    return "\n".join("%s  %-8s %s" % (rid, sev, text) for rid, (sev, text) in RULES.items())


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="*", help="skill folder, SKILL.md, or a folder containing skill folders")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of text")
    parser.add_argument("--strict", action="store_true", help="exit 1 on warnings as well as errors")
    parser.add_argument("--list-rules", action="store_true", help="print the rule table and exit")
    args = parser.parse_args(argv)

    if args.list_rules:
        print(list_rules())
        return 0
    if not args.paths:
        parser.print_usage(sys.stderr)
        print("error: give at least one skill path", file=sys.stderr)
        return 2

    skill_dirs: List[Path] = []
    for arg in args.paths:
        try:
            found = discover_skill_dirs(arg)
        except OSError as exc:
            target = exc.filename or arg
            reason = exc.strerror or str(exc)
            print("error: cannot inspect %s: %s" % (target, reason), file=sys.stderr)
            return 2
        if not found:
            print("error: no SKILL.md found at %s" % arg, file=sys.stderr)
            return 2
        skill_dirs.extend(found)

    reports: List[SkillReport] = []
    for d in skill_dirs:
        try:
            reports.append(check_skill(d))
        except OSError as exc:
            target = exc.filename or d.as_posix()
            reason = exc.strerror or str(exc)
            print("error: cannot read %s: %s" % (target, reason), file=sys.stderr)
            return 2
    totals = {"error": 0, "warning": 0, "info": 0}
    for r in reports:
        for k, v in r.counts().items():
            totals[k] += v

    if args.json:
        print(json.dumps({"skills": [r.as_dict() for r in reports], "summary": totals}, indent=2))
    else:
        print("\n\n".join(format_text(r) for r in reports))
        if len(reports) > 1:
            print("\nTotal: %d skills, %d errors, %d warnings, %d info" % (len(reports), totals["error"], totals["warning"], totals["info"]))

    if totals["error"] or (args.strict and totals["warning"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
