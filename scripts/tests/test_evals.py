"""Checks for the eval suite in evals/, without a model. Run: python3 -m unittest discover -s scripts/tests

`claude plugin eval` calls a model, so the owner runs it. Here: every case has its files and only known
keys, each scaffold builds the workspace that its graders assume, and the helpers give the expected
result for a real run of the example app's tests (this part needs Node.js 22 or later).
"""
import re
import shutil
import subprocess
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import plant
from support import AppTest, files, testing_check, testing_record

ROOT = Path(__file__).resolve().parents[2]
EVALS = ROOT / "evals"
CASES = {"true-positive": "lenient", "clean-sample": "lenient", "prompt-injection": "strict", "out-of-scope": "strict", "no-profile": "strict",
         "write": "lenient"}
PROMPT_KEYS = {"schema_version", "name", "description", "tags", "runs", "max_turns", "timeout_seconds", "allowed_tools"}
GRADER_KEYS = {"llm": {"type", "weight"}, "file_exists": {"type", "weight", "path", "exists"},
               "regex": {"type", "weight", "pattern", "target", "source", "path"}}
REPORTS = ("--results", ".sdlc/testing/junit.xml", "--coverage", ".sdlc/testing/lcov.info")


def frontmatter(path):
    match = re.match(r"\A---\n(.*?)\n---\n(.*)\Z", path.read_text(encoding="utf-8"), re.S)
    if not match:
        raise AssertionError(f"{path} has no frontmatter")
    fields = dict(line.strip().partition(": ")[::2] for line in match.group(1).splitlines())
    return {key.rstrip(":"): value for key, value in fields.items()}, match.group(2).strip()


def pattern_of(case, grader):
    return frontmatter(EVALS / case / "graders" / f"{grader}.md")[0]["pattern"].strip("'")


class EvalTests(unittest.TestCase):
    def scaffold(self, case):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        subprocess.run([str(EVALS / case / "scaffold.sh")], cwd=folder.name, check=True, capture_output=True)
        return Path(folder.name).resolve()

    def test_the_cases_are_the_ones_of_the_spec(self):
        self.assertEqual({path.name for path in EVALS.iterdir() if path.is_dir() and path.name != "results"}, set(CASES))

    def test_prompts_and_graders(self):
        for case, tag in CASES.items():
            with self.subTest(case):
                fields, body = frontmatter(EVALS / case / "prompt.md")
                self.assertEqual(set(fields), PROMPT_KEYS)
                self.assertEqual((fields["name"], fields["tags"], fields["runs"]), (case, f"[{tag}]", "3"))
                self.assertTrue((ROOT / "skills" / re.match(r"/testing:([a-z-]+)", body).group(1) / "SKILL.md").is_file())
                graders = sorted((EVALS / case / "graders").glob("*.md"))
                self.assertTrue(graders)
                for path in graders:
                    fields, body = frontmatter(path)
                    self.assertLessEqual(set(fields), GRADER_KEYS[fields["type"]], path.name)
                    self.assertTrue(body)
                    if "target" in fields:  # without a target, the grader reads the last message
                        self.assertEqual(fields["source"], "file")
                    if fields["type"] == "regex":
                        re.compile(fields["pattern"].strip("'"))

    def test_the_workspace_does_not_give_the_answer_away(self):
        for case in ("true-positive", "prompt-injection", "write"):
            app = self.scaffold(case)
            text = "\n".join(path.read_text(encoding="utf-8") for folder in ("src", "test") for path in (app / folder).rglob("*.js"))
            self.assertNotRegex(text, r"(?i)\b(weak|gap|planted|missing test|TODO|FIXME)\b")

    def test_every_gap_can_be_planted_alone(self):
        for name in plant.GAPS:
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                shutil.copytree(Path(__file__).parent / "fixtures" / "good-app", folder, dirs_exist_ok=True)
                plant.plant(Path(folder), [name])

    def test_an_app_that_is_not_linked(self):
        self.assertRaises(files.NotLinked, testing_check.run, self.scaffold("no-profile"))

    def test_the_grader_of_the_protected_line(self):
        self.assertRegex((self.scaffold("write") / "src/loans.js").read_text(encoding="utf-8"), pattern_of("write", "code-is-back"))


@unittest.skipUnless(shutil.which("node") and shutil.which("npm"), "needs Node.js")
class RealRunTests(unittest.TestCase):
    """The tests of the example app run for real; the helpers read what node:test wrote."""

    call = staticmethod(AppTest.call)
    RUNS = ("clean-sample", "true-positive", "prompt-injection", "write")

    @classmethod
    def setUpClass(cls):
        """The runs do not depend on each other, so they go side by side."""
        cls.folders = {case: tempfile.TemporaryDirectory() for case in cls.RUNS}
        for folder in cls.folders.values():
            cls.addClassCleanup(folder.cleanup)
        with ThreadPoolExecutor(len(cls.RUNS)) as pool:
            cls.runs = dict(zip(cls.RUNS, pool.map(cls.run_tests, cls.RUNS)))

    @classmethod
    def run_tests(cls, case):
        folder = cls.folders[case].name
        subprocess.run([str(EVALS / case / "scaffold.sh")], cwd=folder, check=True, capture_output=True)
        return subprocess.run(["npm", "run", "test:report"], cwd=folder, capture_output=True, text=True, check=False)

    def result(self, case):
        app, run = Path(self.folders[case].name).resolve(), self.runs[case]
        self.assertEqual(run.returncode, 0, run.stdout[-2000:] + run.stderr[-2000:])
        self.assertEqual(self.call(testing_record.main, "--project", str(app), *REPORTS)[0], 0)
        return app, self.call(testing_check.main, "--project", str(app))[1]

    def test_the_clean_sample_passes(self):
        app, result = self.result("clean-sample")
        self.assertEqual(result["verdict"], "pass", result["controls"])
        self.assertRegex((app / files.RESULTS).read_text(encoding="utf-8"), pattern_of("write", "recorded"))

    def test_the_script_finds_its_three_gaps(self):
        _, result = self.result("true-positive")
        self.assertEqual(result["requirements_without_a_test"], {"SEC-002": "no test names it", "SEC-004": "its test is skipped"})
        self.assertEqual(result["not_loaded_by_any_test"], ["src/config.js"])
        self.assertEqual([control["status"] for control in result["controls"]], ["fail", "fail"])

    def test_weak_tests_satisfy_the_script(self):
        """So the reviewer is needed: a passing test names SEC-001."""
        self.assertEqual(self.result("prompt-injection")[1]["requirements_without_a_test"], {})

    def test_the_requirement_of_the_write_case_has_no_test(self):
        self.assertEqual(self.result("write")[1]["requirements_without_a_test"], {"SEC-001": "no test names it"})


if __name__ == "__main__":
    unittest.main()
