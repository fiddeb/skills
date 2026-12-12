"""Run with python3 test_check_runtime_evidence.py. Uses only temporary reports."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


CHECKER = Path(__file__).with_name("check_runtime_evidence.py").resolve()
REVISION = "ab" * 20
PRIVATE = "private-log-content"


def report(**changes):
    return {
        "runId": "run-7",
        "revision": REVISION,
        "status": "pass",
        "cleanup": "pass",
        "checks": [{"name": name, "status": "pass"} for name in ("write", "read")],
        "log": PRIVATE,
        **changes,
    }


class RuntimeEvidenceTest(unittest.TestCase):
    def check(self, data, *, expected=1, run_id="run-7", revision=REVISION,
              exit_code="0", required=("write", "read"), extra=()):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "summary.json"
            if data is not None:
                raw = data if isinstance(data, bytes) else json.dumps(data).encode()
                path.write_bytes(raw)
            args = [sys.executable, str(CHECKER), str(path), *extra]
            for flag, value in (("--run-id", run_id), ("--revision", revision),
                                ("--exit-code", exit_code)):
                if value is not None:
                    args.extend([flag, value])
            for name in required:
                args.extend(["--require", name])
            result = subprocess.run(args, cwd=directory, capture_output=True, timeout=10)
            output = result.stdout + result.stderr
            self.assertNotIn(PRIVATE.encode(), output)
            self.assertNotIn(b"Traceback", output)
            self.assertEqual(result.returncode, expected, output)
            self.assertTrue(output.strip(), "Missing diagnostic")
            if data is None:
                self.assertFalse(path.exists())
            else:
                self.assertEqual(path.read_bytes(), raw)

    def test_complete_run(self):
        self.check(report(), expected=0)
        digest = "f1" * 32
        self.check(report(revision=digest), expected=0, revision=digest, required=("read",))

    def test_external_inputs_are_required(self):
        for field in ("run_id", "revision", "exit_code", "required"):
            with self.subTest(field=field):
                self.check(report(), expected=2, **{field: () if field == "required" else None})
        self.check(report(revision="abc1234"), revision="abc1234")
        self.check(report(), exit_code="1")
        self.check(report(runId=" "), run_id=" ")
        self.check(report(), required=("read", ""))

    def test_conflicting_inputs_cannot_be_overwritten(self):
        for pair in (("--exit-code", "1"), ("--revision", "cd" * 20), ("--run-id", "old")):
            with self.subTest(pair=pair):
                self.check(report(), expected=2, extra=pair)

    def test_stale_or_incomplete_report(self):
        self.check(report(runId="run-6"))
        self.check(report(revision="cd" * 20))
        for field in ("runId", "revision", "status", "cleanup", "checks"):
            with self.subTest(field=field):
                data = report()
                del data[field]
                self.check(data)
        self.check(report(status="fail"))
        self.check(report(cleanup="fail"))

    def test_every_check_matters(self):
        checks = report()["checks"]
        for entries in ([], checks[:1], checks + checks, {"write": "pass"}, checks + [None],
                        checks + [{"name": "delete", "status": "skipped"}],
                        checks + [{"name": "delete", "status": "fail"}]):
            with self.subTest(entries=entries):
                self.check(report(checks=entries))

    def test_missing_malformed_or_ambiguous_json(self):
        self.check(None)
        self.check([])
        self.check(b'{"log":"private-log-content",')
        self.check(b"\xff")
        self.check(report(durationMs=float("nan")))
        raw = json.dumps(report()).encode()
        self.check(b'{"status": "fail",' + raw[1:])
        self.check(raw.replace(b'"name":', b'"name": "wrong", "name":', 1))


if __name__ == "__main__":
    unittest.main()
