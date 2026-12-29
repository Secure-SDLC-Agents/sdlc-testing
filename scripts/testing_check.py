#!/usr/bin/env python3
"""Decide TEST-010 and TEST-020 from the recorded test result, the requirements and the test strategy.

Usage: testing-check [--project DIR]

  * TEST-010: the recorded run belongs to the current code, no test failed, and each FR and SEC
    requirement has a passing test that names it, or a row under "Other checks" in the strategy.
  * TEST-020: the recorded run belongs to the current code, lines and branches reach the targets of the
    strategy, and each source file was measured or is listed under "Not measured".

A pass says that a passing test names the requirement. It does not say that the test is good.

Exit code: 0 both pass or do not apply, 1 a control fails, 2 the project is not linked or a file cannot be read.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import testing_files as files

LOWEST = 10


def percent(found: int, hit: int) -> Optional[float]:
    """Rounded down, so 79.96 never counts as 80. None: there was nothing to measure."""
    return 1000 * hit // found / 10 if found else None


def requirement_gaps(needed: List[str], results: Dict[str, Any], strategy: files.Strategy) -> Dict[str, str]:
    gaps = {}
    for name in needed:
        item = results["requirements"].get(name)
        if item and item["passed"]:
            continue
        if name in strategy.other_checks:
            continue
        gaps[name] = "no test names it" if not item else "its test failed" if item["failed"] else "its test is skipped"
    return gaps


def run(project: Path) -> Dict[str, Any]:
    level = files.read_level(project)
    listing = files.list_files(project)
    strategy = files.read_strategy(project)
    needed = files.required(project)
    results = files.read_results(project)

    common = []
    if results is None:
        common.append("no test run is recorded; run the tests and testing-record")
    elif results["code"] != listing.code:
        common.append("source or test files changed since the recorded run; run the tests again")

    tracing, coverage = list(common), list(common)
    gaps: Dict[str, str] = {}
    totals: Dict[str, Any] = {}
    not_loaded: List[str] = []
    lowest: List[Dict[str, Any]] = []
    if needed is None:
        tracing.append(f"{files.REQUIREMENTS} is missing; run /architect:requirements")
    elif not needed:
        tracing.append(f"{files.REQUIREMENTS} has no FR or SEC requirement")
    if results is not None:
        if results["tests"]["failed"]:
            tracing.append(f"{results['tests']['failed']} test(s) failed")
        gaps = requirement_gaps(needed or [], results, strategy)
        if gaps:
            tracing.append(f"{len(gaps)} of {len(needed or [])} requirements have no passing test and no other check")
        measured = {name: item for name, item in results["coverage"].items() if strategy.measured(name)}
        not_loaded = [name for name in listing.source if name not in results["coverage"] and strategy.measured(name)]
        for index, key in ((0, "lines"), (2, "branches")):
            value = percent(sum(item[index] for item in measured.values()), sum(item[index + 1] for item in measured.values()))
            target = strategy.targets[key]
            totals[key] = {"percent": value, "target": target}
            if target is None:
                if key == "branches" and strategy.no_branches:
                    totals[key]["not_measured"] = strategy.no_branches
                else:
                    coverage.append(f"the strategy has no target for {key}; run /testing:strategy")
            elif value is None:
                coverage.append(f"the report has no {key}; switch them on in the coverage tool")
            elif value < target:
                coverage.append(f"{key}: {value} % is below the target of {target:g} %")
        if not measured:
            coverage.append("the recorded run has no coverage")
        elif not_loaded:
            coverage.append(f"{len(not_loaded)} source file(s) are not loaded by any test")
        lowest = [{"path": name, "lines": percent(*item[:2]), "branches": percent(*item[2:])}
                  for name, item in sorted(measured.items(), key=lambda pair: (percent(*pair[1][:2]) or 0.0) if pair[1][0] else 100.0)][:LOWEST]

    controls = [{"id": "TEST-010", "status": "fail" if tracing else "pass",
                 "evidence": "; ".join(tracing) or f"{len(needed or [])} requirements, {results['tests']['passed']} passing tests" if results else "; ".join(tracing)},
                {"id": "TEST-020", "status": "fail" if coverage else "pass",
                 "evidence": "; ".join(coverage) or ", ".join(f"{key} {item['percent']} %" for key, item in totals.items() if item["percent"] is not None)}]
    if level == "baseline":
        for control in controls:
            control["status"] = "not-applicable"
    known = set(needed or [])
    return {
        "tool": "testing-check", "version": files.plugin_version(), "assurance_level": level,
        "verdict": "fail" if any(control["status"] == "fail" for control in controls) else "pass",
        "controls": controls,
        "tests": results["tests"] if results else None,
        "requirements_without_a_test": gaps,
        "other_checks": {name: text for name, text in sorted(strategy.other_checks.items()) if name in known},
        "unknown_requirements_in_tests": sorted(set(results["requirements"]) - known) if results and needed else [],
        "coverage": totals, "not_loaded_by_any_test": not_loaded, "lowest_coverage": lowest,
        "not_measured": [{"path": path, "reason": reason} for path, reason in strategy.not_measured],
    }


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(prog="testing-check", description="Decide TEST-010 and TEST-020.")
    parser.add_argument("--project", type=Path, default=Path.cwd())
    args = parser.parse_args(argv)
    try:
        result = run(args.project.resolve())
    except (files.NotLinked, files.FileProblem) as problem:
        files.show({"tool": "testing-check", "error": str(problem)})
        return 2
    files.show(result)
    return 1 if result["verdict"] == "fail" else 0


if __name__ == "__main__":
    sys.exit(main())
