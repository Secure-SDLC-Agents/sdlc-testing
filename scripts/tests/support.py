"""A small linked app in a temporary folder, for the tests of the helpers."""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import testing_check  # noqa: E402
import testing_files as files  # noqa: E402
import testing_record  # noqa: E402

TODAY = "2026-12-29"
APP = {
    ".sdlc/profile.yaml": "schema: sdlc-profile/v1\nassurance_level: standard\n",
    "src/notes.js": "export const a = 1;\n",
    "src/http.ts": "export const b = 1;\n",
    "src/types.d.ts": "export type A = string;\n",
    "vitest.config.ts": "export default {};\n",
    "test/notes.test.js": "test('x', () => {});\n",
    "README.md": "# Notes\n",
    files.REQUIREMENTS: "# Requirements\n\n| ID | Requirement | Acceptance criteria |\n|---|---|---|\n| FR-001 | Add a note | A test |\n"
                        "| SEC-001 | Own notes only | A test |\n| SEC-002 | TLS | A scan |\n| NFR-001 | Fast | A test |\n",
    files.STRATEGY: "# Test strategy\n\n- Line coverage target: 80 %\n- Branch coverage target: 70 %\n\n## Other checks\n\n"
                    "| Requirement | How it is checked | When |\n|---|---|---|\n| SEC-002 | The release check scans the address | Each release |\n\n"
                    "## Not measured\n\n| Path | Reason |\n|---|---|\n",
}


def junit(*tests, group="notes"):
    """tests: (name, status)"""
    inner = {"passed": "", "failed": "<failure message='x'/>", "skipped": "<skipped/>", "error": "<error/>"}
    cases = "".join(f"<testcase name='{name}' classname='test'>{inner[status]}</testcase>" for name, status in tests)
    return f"<?xml version='1.0' encoding='utf-8'?>\n<testsuites><testsuite name='{group}'>{cases}</testsuite></testsuites>\n"


def lcov(**hits):
    """path with `__` for `/` and `_` for `.`: (lines, hit, branches, hit)"""
    text = ""
    for name, (lines, hit, branches, taken) in hits.items():
        text += f"TN:\nSF:{name.replace('__', '/').replace('_', '.')}\n"
        text += "".join(f"DA:{number},{int(number <= hit)}\n" for number in range(1, lines + 1))
        text += "".join(f"BRDA:{number},0,0,{'1' if number <= taken else '-'}\n" for number in range(1, branches + 1))
        text += "end_of_record\n"
    return text


PASSING = (("FR-001: a person adds a note", "passed"), ("SEC-001: a person cannot read the note of another person", "passed"))
COVERED = {"src__notes_js": (10, 9, 10, 8), "src__http_ts": (10, 9, 10, 8)}


class AppTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.app = Path(folder.name).resolve()
        for name, text in APP.items():
            self.write(name, text, age=100)

    def write(self, name, text, age=0):
        path = self.app / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        if age:
            moment = path.stat().st_mtime - age
            os.utime(path, (moment, moment))

    def edit(self, name, old, new):
        text = (self.app / name).read_text(encoding="utf-8")
        self.assertEqual(text.count(old), 1, old)
        self.write(name, text.replace(old, new), age=100)

    @staticmethod
    def call(main, *arguments):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(list(arguments))
        return code, json.loads(output.getvalue())

    def record(self, *tests, coverage=None, report=None, expect=0, name="junit.xml"):
        self.write(f".sdlc/testing/{name}", report if report is not None else junit(*(tests or PASSING)))
        arguments = ["--project", str(self.app), "--today", TODAY, "--results", f".sdlc/testing/{name}"]
        coverage = COVERED if coverage is None else coverage
        if coverage:
            self.write(".sdlc/testing/lcov.info", coverage if isinstance(coverage, str) else lcov(**coverage))
            arguments += ["--coverage", ".sdlc/testing/lcov.info"]
        code, result = self.call(testing_record.main, *arguments)
        self.assertEqual(code, expect, result)
        return result

    def check(self):
        return self.call(testing_check.main, "--project", str(self.app))

    def statuses(self):
        return [control["status"] for control in self.check()[1]["controls"]]

    def stored(self):
        return json.loads((self.app / files.RESULTS).read_text(encoding="utf-8"))
