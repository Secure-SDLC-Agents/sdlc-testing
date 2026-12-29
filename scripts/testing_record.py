#!/usr/bin/env python3
"""Store the result of a test run as evidence for the gate.

Usage: testing-record [--project DIR] --results REPORT [REPORT ...] [--coverage LCOV [LCOV ...]]

  * --results: JUnit XML, or the JSON report of Vitest or Jest. Several reports are parts of one run.
  * --coverage: LCOV files. Without them TEST-020 fails.

All reports must be inside the project. A report that is older than a source or test file is refused,
because it may belong to other code. A test belongs to each requirement that its name, or the name of
a group around it, contains: `SEC-003: ...`, or `test_sec_003_...`.

Exit code: 0 stored (also when tests failed: the result then says so), 2 nothing was stored.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ElementTree
import xml.parsers.expat as expat
from datetime import date
from pathlib import Path
from typing import Any, Dict, Iterator, List, NamedTuple, Optional, Set, Tuple

import testing_files as files

MAX_REPORT = 100_000_000
MAX_DEPTH = 50


class Test(NamedTuple):
    name: str
    status: str  # passed, failed, skipped


def _only_a_file(project: Path, case: ElementTree.Element) -> bool:
    """`node --test` reports a file without any test, such as a helper, as a passed test with the path as its name."""
    name, file = case.get("name") or "", case.get("file")
    if not re.search(r"\.[cm]?[jt]sx?$", name):
        return False
    return file == name or file.endswith("/" + name) if file else os.path.isfile(project / name)


def _junit(project: Path, node: ElementTree.Element, groups: Tuple[str, ...] = ()) -> Iterator[Test]:
    if len(groups) > MAX_DEPTH:
        raise files.FileProblem("the report has too many nested groups")
    for child in node:
        name = child.get("name") or ""
        if child.tag in ("testsuite", "testsuites"):
            yield from _junit(project, child, groups + (name,))
        elif child.tag == "testcase":
            parts = {part.tag for part in child}
            status = "failed" if parts & {"failure", "error"} else "skipped" if "skipped" in parts else "passed"
            if status != "passed" or not _only_a_file(project, child):
                yield Test(" > ".join(part for part in (*groups, child.get("classname"), name) if part), status)


def _refuse_doctype(*_: Any) -> None:
    raise ValueError


def _parse(text: str) -> ElementTree.Element:
    """A JUnit report has no DOCTYPE. One can define entities that fill the memory, so it is refused before that."""
    guard = expat.ParserCreate()
    guard.StartDoctypeDeclHandler = _refuse_doctype
    guard.Parse(text, True)
    return ElementTree.fromstring(text)


def _json(data: Any) -> Iterator[Test]:
    for file in data["testResults"]:
        tests = file["assertionResults"]
        if not tests and file.get("status") == "failed":
            yield Test(str(file.get("name", "")), "failed")  # the file could not even start
        for item in tests:
            name = item.get("fullName") or " > ".join([*item.get("ancestorTitles", []), item.get("title", "")])
            yield Test(str(name), item["status"] if item["status"] in ("passed", "failed") else "skipped")


def read_report(project: Path, path: str) -> List[Test]:
    text = files.read_text(project, path, MAX_REPORT)
    if text is None:
        raise files.FileProblem(f"{path} does not exist")
    try:
        if text.lstrip().startswith("{"):
            return list(_json(json.loads(text)))
        root = _parse(text)
        if root.tag not in ("testsuites", "testsuite"):
            raise ValueError
        return list(_junit(project, root, (root.get("name") or "",)))
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError, expat.ExpatError, ElementTree.ParseError):
        raise files.FileProblem(f"{path} is not a JUnit report and not a JSON report of Vitest or Jest") from None


def read_coverage(project: Path, paths: List[str]) -> Dict[str, List[int]]:
    """[lines, lines hit, branches, branches hit] of each measured file; several reports add up."""
    lines: Dict[str, Dict[int, int]] = {}
    branches: Dict[str, Dict[str, int]] = {}
    for path in paths:
        text = files.read_text(project, path, MAX_REPORT)
        if text is None:
            raise files.FileProblem(f"{path} does not exist")
        current: Optional[str] = None
        seen = False
        for line in text.splitlines():
            key, _, value = line.partition(":")
            if key == "SF":
                seen = True
                file = Path(value) if Path(value).is_absolute() else project / value
                try:
                    current = file.resolve().relative_to(project).as_posix()
                except (ValueError, OSError, RuntimeError):
                    current = None  # a file outside the project
                if current is not None:
                    lines.setdefault(current, {})
                    branches.setdefault(current, {})
            elif line == "end_of_record":
                current = None
            elif current is not None and key in ("DA", "BRDA"):
                parts = value.split(",")
                try:
                    if key == "DA":
                        number, hits = int(parts[0]), int(parts[1])
                        lines[current][number] = max(hits, lines[current].get(number, 0))
                    else:
                        branch, taken = ",".join(parts[:3]), 0 if parts[3] == "-" else int(parts[3])
                        branches[current][branch] = max(taken, branches[current].get(branch, 0))
                except (ValueError, IndexError):
                    raise files.FileProblem(f"{path} is not a valid LCOV report") from None
        if not seen:
            raise files.FileProblem(f"{path} is not an LCOV report, or it measured no file")
    return {name: [len(lines[name]), sum(1 for hits in lines[name].values() if hits), len(branches[name]), sum(1 for hits in branches[name].values() if hits)]
            for name in lines}


def requirements_of(tests: List[Test]) -> Dict[str, Dict[str, int]]:
    found: Dict[str, Dict[str, int]] = {}
    for test in tests:
        names: Set[str] = {f"{kind.upper()}-{number}" for kind, number in files.REQUIREMENT.findall(test.name)}
        for name in names:
            found.setdefault(name, {"passed": 0, "failed": 0, "skipped": 0})[test.status] += 1
    return dict(sorted(found.items()))


def run(project: Path, reports: List[str], coverage: List[str], today: str) -> Dict[str, Any]:
    files.read_level(project)
    listing = files.list_files(project)
    inside = []
    for name in [*reports, *coverage]:
        path = Path(name)
        relative = path.relative_to(project).as_posix() if path.is_absolute() and project in path.parents else name
        if files.read_bytes(project, relative, MAX_REPORT) is None:
            raise files.FileProblem(f"{name} does not exist")
        if (project / relative).stat().st_mtime < listing.newest:
            raise files.FileProblem(f"{name} is older than a source or test file; run the tests again")
        inside.append(relative)
    tests = [test for name in inside[:len(reports)] for test in read_report(project, name)]
    if not tests:
        raise files.FileProblem("the reports contain no test")
    counts = {status: sum(1 for test in tests if test.status == status) for status in ("passed", "failed", "skipped")}
    known = set(listing.source)
    measured = {name: item for name, item in read_coverage(project, inside[len(reports):]).items() if name in known}
    document = {
        "schema": files.RESULTS_SCHEMA,
        "about": "Written by testing-record from the reports of one test run. It counts while the source and test files are the same.",
        "recorded": today, "code": listing.code, "tests": counts, "requirements": requirements_of(tests), "coverage": dict(sorted(measured.items())),
    }
    files.write_json(project, files.RESULTS, document)
    return {"tool": "testing-record", "version": files.plugin_version(), "written": files.RESULTS, "tests": counts,
            "failed_tests": [test.name[:200] for test in tests if test.status == "failed"][:20],
            "requirements_named": len(document["requirements"]), "files_measured": len(measured)}


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="testing-record", description="Store the result of a test run.")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    parser.add_argument("--results", nargs="+", required=True, metavar="REPORT")
    parser.add_argument("--coverage", nargs="+", default=[], metavar="LCOV")
    parser.add_argument("--today", type=date.fromisoformat, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    try:
        result = run(args.project.resolve(), args.results, args.coverage, (args.today or date.today()).isoformat())
    except (files.NotLinked, files.FileProblem) as problem:
        files.show({"tool": "testing-record", "error": str(problem), "written": False})
        return 2
    except OSError as error:
        files.show({"tool": "testing-record", "error": f"{files.RESULTS} cannot be written ({error.strerror})", "written": False})
        return 2
    files.show(result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
