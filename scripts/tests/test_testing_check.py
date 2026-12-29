import unittest

from support import PASSING, AppTest, files


class CheckTests(AppTest):
    def controls(self):
        return {control["id"]: control for control in self.check()[1]["controls"]}

    def test_a_complete_run_passes(self):
        self.record()
        code, result = self.check()
        self.assertEqual((code, result["verdict"]), (0, "pass"), result["controls"])
        self.assertEqual(result["coverage"]["lines"], {"percent": 90.0, "target": 80.0})
        self.assertEqual(result["other_checks"], {"SEC-002": "The release check scans the address"})

    def test_without_a_run_both_fail(self):
        self.assertEqual(self.statuses(), ["fail", "fail"])

    def test_a_changed_source_or_test_file_ends_the_result(self):
        for name in ("src/notes.js", "test/notes.test.js"):
            with self.subTest(name):
                self.record()
                self.write(name, name + " changed\n", age=100)
                self.assertEqual(self.statuses(), ["fail", "fail"])
                self.assertIn("changed since", self.controls()["TEST-010"]["evidence"])
        self.record()
        self.write("README.md", "changed\n")
        self.assertEqual(self.statuses(), ["pass", "pass"])

    def test_requirements_without_a_passing_test(self):
        for tests, reason in ((PASSING[:1], "no test names it"), ((PASSING[0], ("SEC-001", "failed")), "its test failed"),
                              ((PASSING[0], ("SEC-001", "skipped")), "its test is skipped")):
            with self.subTest(reason):
                self.record(*tests)
                _, result = self.check()
                self.assertEqual((result["requirements_without_a_test"], self.statuses()), ({"SEC-001": reason}, ["fail", "pass"]))

    def test_one_failed_test_fails_the_control(self):
        self.record(*PASSING, ("something else", "failed"))
        self.assertEqual((self.check()[1]["requirements_without_a_test"], self.statuses()[0]), ({}, "fail"))

    def test_bold_and_code_marks_in_tables(self):
        self.record()
        self.edit(files.REQUIREMENTS, "| FR-001 |", "| **`FR-001`** |")
        self.edit(files.STRATEGY, "| SEC-002 |", "| `SEC-002` |")
        self.edit(files.STRATEGY, "Line coverage target: 80 %", "**Line coverage target:** 95 %")
        _, result = self.check()
        self.assertEqual((result["requirements_without_a_test"], result["coverage"]["lines"]["target"]), ({}, 95.0))
        self.assertIn("3 requirements", self.controls()["TEST-010"]["evidence"])

    def test_another_check_needs_a_description(self):
        self.record()
        self.edit(files.STRATEGY, "| SEC-002 | The release check scans the address |", "| SEC-002 | - |")
        self.assertEqual(self.statuses(), ["fail", "pass"])

    def test_a_row_in_a_comment_is_no_check(self):
        self.record()
        self.edit(files.STRATEGY, "| SEC-002 | The release check scans the address | Each release |", "<!-- | SEC-002 | The release check | x | -->")
        self.assertEqual(self.statuses()[0], "fail")

    def test_a_test_that_names_an_unknown_requirement_is_shown(self):
        self.record(*PASSING, ("SEC-099 old", "passed"))
        self.assertEqual(self.check()[1]["unknown_requirements_in_tests"], ["SEC-099"])

    def test_without_requirements_the_tracing_fails(self):
        self.record()
        (self.app / files.REQUIREMENTS).unlink()
        self.assertIn("/architect:requirements", self.controls()["TEST-010"]["evidence"])

    def test_targets(self):
        for coverage, expected in (((10, 8, 10, 7), "pass"), ((1000, 799, 10, 7), "fail"), ((10, 8, 10, 6), "fail"), ((10, 10, 0, 0), "fail"), ((0, 0, 10, 10), "fail")):
            with self.subTest(coverage):
                self.record(coverage={"src__notes_js": coverage, "src__http_ts": (0, 0, 0, 0)})
                self.assertEqual(self.statuses()[1], expected)

    def test_no_target_no_pass(self):
        self.record()
        for old, new in (("Line coverage target: 80 %", "Line coverage target: to be decided"), ("Branch coverage target: 70 %", "Branch coverage target: 0 %")):
            self.edit(files.STRATEGY, old, new)
            self.assertEqual(self.statuses()[1], "fail")

    def test_a_tool_that_cannot_measure_branches(self):
        """No branches in a report must never look like 100 %. The owner can say why there are none."""
        self.record(coverage={"src__notes_js": (10, 10, 0, 0), "src__http_ts": (10, 10, 0, 0)})
        self.assertIn("has no branches", self.controls()["TEST-020"]["evidence"])
        self.edit(files.STRATEGY, "Branch coverage target: 70 %", "Branch coverage target: none")
        self.assertEqual(self.statuses()[1], "fail", "a reason is needed")
        self.edit(files.STRATEGY, "Branch coverage target: none", "Branch coverage target: none, the tool of Go has no branches")
        _, result = self.check()
        self.assertEqual((self.statuses()[1], result["coverage"]["branches"]["not_measured"]), ("pass", "the tool of Go has no branches"))

    def test_a_file_that_no_test_loads(self):
        self.record(coverage={"src__notes_js": (10, 10, 1, 1)})
        _, result = self.check()
        self.assertEqual((result["not_loaded_by_any_test"], self.statuses()[1]), (["src/http.ts"], "fail"))
        self.edit(files.STRATEGY, "| Path | Reason |\n|---|---|\n", "| Path | Reason |\n|---|---|\n| src/http.ts | Starts the server; the smoke test runs it |\n")
        self.assertEqual(self.statuses()[1], "pass")

    def test_a_left_out_file_does_not_raise_or_lower_the_percentage(self):
        self.record(coverage={"src__notes_js": (10, 10, 1, 1), "src__http_ts": (90, 0, 0, 0)})
        self.assertEqual(self.statuses()[1], "fail")
        self.edit(files.STRATEGY, "| Path | Reason |\n|---|---|\n", "| Path | Reason |\n|---|---|\n| src/http.* | |\n")
        self.assertEqual(self.statuses()[1], "fail", "a reason is needed")
        self.edit(files.STRATEGY, "| src/http.* | |", "| src/http.* | The smoke test runs it |")
        self.assertEqual(self.statuses()[1], "pass")

    def test_a_run_without_coverage(self):
        self.record(coverage={})
        self.assertEqual(self.statuses(), ["pass", "fail"])

    def test_baseline_apps_do_not_need_the_controls(self):
        self.edit(".sdlc/profile.yaml", "standard", "baseline")
        self.assertEqual((self.check()[0], self.statuses()), (0, ["not-applicable"] * 2))

    def test_files_that_cannot_be_used(self):
        self.write(files.RESULTS, '{"schema": "testing-results/v1", "code": 1}')
        self.assertEqual(self.check()[0], 2)
        (self.app / files.RESULTS).unlink()
        (self.app / ".sdlc/profile.yaml").unlink()
        self.assertIn("/sdlc:init", self.check()[1]["error"])


if __name__ == "__main__":
    unittest.main()
