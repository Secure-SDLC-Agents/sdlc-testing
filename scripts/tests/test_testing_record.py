import json
import os
import subprocess
import unittest

from support import AppTest, files, junit, lcov, testing_record

VITEST = {"testResults": [
    {"name": "/app/test/a.test.ts", "status": "passed", "assertionResults": [
        {"ancestorTitles": ["SEC-001 own notes"], "title": "reads", "fullName": "SEC-001 own notes reads", "status": "passed"},
        {"ancestorTitles": [], "title": "FR-001 later", "fullName": "FR-001 later", "status": "pending"},
        {"ancestorTitles": [], "title": "todo", "fullName": "todo", "status": "todo"}]},
    {"name": "/app/test/b.test.ts", "status": "failed", "assertionResults": [], "message": "SyntaxError"}]}


class ReportTests(AppTest):
    def test_junit_with_groups(self):
        self.record(report="<testsuites><testsuite name='SEC-001 own notes'><testcase name='reads'/><testcase name='FR-001 adds'><error/></testcase>"
                           "</testsuite><testcase name='SEC-001 and FR-001'><skipped/></testcase></testsuites>")
        self.assertEqual(self.stored()["tests"], {"passed": 1, "failed": 1, "skipped": 1})
        self.assertEqual(self.stored()["requirements"], {
            "FR-001": {"passed": 0, "failed": 1, "skipped": 1}, "SEC-001": {"passed": 1, "failed": 1, "skipped": 1}})

    def test_a_file_without_a_test_is_no_passed_test(self):
        """`node --test` lists helpers like this. A name such as SEC-001.test.js must not prove SEC-001."""
        self.write("test/SEC-001.helper.js", "export const a = 1;\n", age=100)
        self.record(report="<testsuites><testcase name='test/SEC-001.test.js' classname='test' file='/app/test/SEC-001.test.js'/>"
                           "<testcase name='test/SEC-001.helper.js' classname='test'/>"  # older versions of Node.js name no file
                           "<testcase name='test/SEC-002.test.js' classname='test' file='/app/test/SEC-002.test.js'><failure/></testcase>"
                           "<testcase name='SEC-003: refuses evil.js' classname='test' file='/app/test/a.test.js'/><testcase name='FR-001 other.js'/></testsuites>")
        self.assertEqual(self.stored()["tests"], {"passed": 2, "failed": 1, "skipped": 0})
        self.assertEqual({name: result["passed"] for name, result in self.stored()["requirements"].items()}, {"FR-001": 1, "SEC-002": 0, "SEC-003": 1})

    def test_the_json_report_of_vitest_and_jest(self):
        result = self.record(report=json.dumps(VITEST), name="vitest.json")
        self.assertEqual((result["tests"], result["failed_tests"]), ({"passed": 1, "failed": 1, "skipped": 2}, ["/app/test/b.test.ts"]))
        self.assertEqual(self.stored()["requirements"]["SEC-001"]["passed"], 1)

    def test_names_that_count(self):
        for name, expected in (("SEC-003: x", {"SEC-003"}), ("test_sec_003_other_person", {"SEC-003"}), ("a (FR-001, SEC-002) b", {"FR-001", "SEC-002"}),
                               ("XSEC-003", set()), ("SEC-0031", set()), ("SEC-03", set()), ("NFR-001", set()), ("aes-sec003", set()), ("answers after 1 sec 100 times", set())):
            with self.subTest(name):
                self.assertEqual(set(testing_record.requirements_of([testing_record.Test(name, "passed")])), expected)

    def test_reports_that_cannot_be_used_store_nothing(self):
        for report in ("", "text", "<html/>", "<testsuites>", "{}", '{"testResults": 1}', "<testsuites/>",
                       "<!DOCTYPE x [<!ENTITY a 'b'>]><testsuites><testcase name='&a;'/></testsuites>",
                       "<!-- <a> --><!DOCTYPE x [<!ENTITY a 'b'>]><testsuites><testcase name='&a;'/></testsuites>",
                       "<testsuites>" + "<testsuite>" * 60 + "</testsuite>" * 60 + "</testsuites>"):
            with self.subTest(report[:40]):
                self.record(report=report, expect=2)
                self.assertFalse((self.app / files.RESULTS).exists())

    def test_output_of_a_test_is_no_doctype(self):
        self.record(report="<testsuites><testcase name='FR-001'><system-out><![CDATA[<!DOCTYPE html><p>]]></system-out></testcase></testsuites>")
        self.assertEqual(self.stored()["tests"]["passed"], 1)

    def test_half_an_emoji_in_a_name(self):
        report = {"testResults": [{"assertionResults": [{"fullName": "FR-001 \ud83d", "status": "failed"}]}]}
        self.assertEqual(self.record(report=json.dumps(report))["failed_tests"], ["FR-001 \ud83d"])

    def test_an_old_report_is_refused(self):
        self.record()
        self.write("src/new.js", "x\n")
        future = (self.app / ".sdlc/testing/junit.xml").stat().st_mtime + 5
        os.utime(self.app / "src/new.js", (future, future))
        code, result = self.call(testing_record.main, "--project", str(self.app), "--results", ".sdlc/testing/junit.xml")
        self.assertEqual(code, 2)
        self.assertIn("older than", result["error"])

    def test_reports_outside_the_project_or_behind_a_link_are_refused(self):
        os.symlink("/etc/hosts", self.app / "link.xml")
        for path in ("../junit.xml", "/etc/hosts", "link.xml", "none.xml"):
            code, _ = self.call(testing_record.main, "--project", str(self.app), "--results", path)
            self.assertEqual(code, 2, path)

    def test_several_reports_are_one_run(self):
        self.write("a.xml", junit(("FR-001", "passed")))
        self.write("b.xml", junit(("SEC-001", "failed")))
        self.assertEqual(self.call(testing_record.main, "--project", str(self.app), "--results", "a.xml", str(self.app / "b.xml"))[0], 0)
        self.assertEqual(self.stored()["tests"], {"passed": 1, "failed": 1, "skipped": 0})

    def test_the_committed_result_has_no_details(self):
        self.record(("FR-001 secret detail", "failed"))
        self.assertNotIn("secret detail", (self.app / files.RESULTS).read_text(encoding="utf-8"))

    def test_an_app_without_a_profile_is_not_linked(self):
        (self.app / ".sdlc/profile.yaml").unlink()
        self.assertIn("/sdlc:init", self.record(expect=2)["error"])


class CoverageTests(AppTest):
    def test_only_source_files_of_the_project_count(self):
        self.record(coverage=lcov(src__notes_js=(10, 5, 4, 1), test__notes_test_js=(3, 3, 0, 0)) + "SF:/elsewhere/x.js\nDA:1,1\nend_of_record\n"
                             + f"SF:{self.app}/src/http.ts\nDA:1,0\nend_of_record\n")
        self.assertEqual(self.stored()["coverage"], {"src/http.ts": [1, 0, 0, 0], "src/notes.js": [10, 5, 4, 1]})

    def test_parts_of_a_run_add_up(self):
        self.record(coverage="SF:src/notes.js\nDA:1,1\nDA:2,0\nBRDA:1,0,0,-\nend_of_record\nSF:src/notes.js\nDA:1,0\nDA:2,3\nBRDA:1,0,0,2\nend_of_record\n")
        self.assertEqual(self.stored()["coverage"], {"src/notes.js": [2, 2, 1, 1]})

    def test_broken_coverage_is_refused(self):
        for text in ("nothing", "SF:src/notes.js\nDA:x,1\nend_of_record\n", "SF:src/notes.js\nBRDA:1,2\nend_of_record\n"):
            with self.subTest(text):
                self.record(coverage=text, expect=2)


class ListingTests(AppTest):
    def test_source_tests_and_files_without_code(self):
        listing = files.list_files(self.app)
        self.assertEqual((listing.source, listing.tests), (["src/http.ts", "src/notes.js"], ["test/notes.test.js"]))

    def test_git_and_folders_give_the_same_code(self):
        self.write("node_modules/x/index.js", "x\n")
        plain = files.list_files(self.app)
        subprocess.run(["git", "-C", str(self.app), "init", "-q"], check=True)
        self.write(".gitignore", "node_modules/\n")
        self.assertEqual(files.list_files(self.app).code, plain.code)


if __name__ == "__main__":
    unittest.main()
