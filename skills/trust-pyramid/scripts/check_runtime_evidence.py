#!/usr/bin/env python3
"""Check one runtime summary against independently supplied run inputs (Python 3.9+)."""

import argparse
import json
import re
import sys
from pathlib import Path


class Once(argparse.Action):
    """Reject ambiguous expectations instead of silently using the last value."""

    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, self.dest) is not None:
            parser.error(f"Specify {option_string} exactly once.")
        setattr(namespace, self.dest, values)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key")
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError("non-JSON number")


def read_report(path):
    if not path.is_file():
        raise ValueError("Provide the regular summary.json file from this run.")
    try:
        return json.loads(
            path.read_text(encoding="utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
        )
    except (ValueError, RecursionError):
        raise ValueError("Expected valid UTF-8 JSON with unique keys.") from None


def verify(args):
    if args.exit_code != 0:
        raise ValueError("The runtime command failed. Inspect its exit status and logs.")
    if not args.run_id.strip() or any(not name.strip() for name in args.require):
        raise ValueError("Supply a nonempty run ID and required check names.")
    # Git object IDs have 40 or 64 hex digits. A local input manifest uses SHA-256.
    if not re.fullmatch(r"[a-fA-F0-9]{40}(?:[a-fA-F0-9]{24})?", args.revision):
        raise ValueError("Supply the full commit ID or SHA-256 of the tested inputs.")
    report = read_report(args.summary)
    if not isinstance(report, dict):
        raise ValueError("Expected a JSON object at the top level.")
    if report.get("runId") != args.run_id or report.get("revision") != args.revision:
        raise ValueError("Run ID or revision mismatch. Obtain evidence for this exact run.")
    if report.get("cleanup") != "pass":
        raise ValueError("Cleanup unconfirmed. Verify process and temporary state removal.")
    if report.get("status") != "pass":
        raise ValueError("Overall status must be pass. Inspect the failed or missing result.")
    checks = report.get("checks")
    if not isinstance(checks, list) or not checks:
        raise ValueError("Expected a nonempty checks array.")

    seen = set()
    for index, check in enumerate(checks):
        name = check.get("name") if isinstance(check, dict) else None
        if not isinstance(name, str) or not name.strip() or name in seen:
            raise ValueError(f"checks[{index}] needs a unique, nonempty name.")
        if check.get("status") != "pass":
            raise ValueError(f"checks[{index}] did not pass. Inspect that flow.")
        seen.add(name)
    missing = set(args.require) - seen
    if missing:
        raise ValueError("Missing required flows: " + ", ".join(sorted(missing)))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("summary", type=Path, help="path to the runtime summary JSON")
    parser.add_argument("--run-id", action=Once, required=True, help="ID assigned before the run")
    parser.add_argument("--revision", action=Once, required=True, help="full commit ID or input SHA-256")
    parser.add_argument("--exit-code", action=Once, required=True, type=int, help="runtime exit code")
    parser.add_argument("--require", action="append", required=True, help="repeat for each expected flow")
    args = parser.parse_args()
    try:
        verify(args)
    except OSError:
        print("Cannot read the summary. Check the path and permissions.", file=sys.stderr)
        return 1
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    print("Runtime summary matches the supplied run, revision and required flows.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
