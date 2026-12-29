"""Shared code of testing-record and testing-check: files, requirements, strategy and the recorded result.

Python 3.9+, standard library only. Everything read here is data. Files are read only when they are
regular files below the project and no part of their path is a symbolic link.
"""
from __future__ import annotations

import contextlib
import fnmatch
import hashlib
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, NamedTuple, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
RESULTS = "docs/sdlc/reports/testing/results.json"
RESULTS_SCHEMA = "testing-results/v1"
REQUIREMENTS, STRATEGY = "docs/sdlc/01-requirements.md", "docs/sdlc/04-test-strategy.md"
MAX_BYTES = 2_000_000

# Languages whose tools can measure coverage
SOURCE_SUFFIXES = frozenset((
    ".ts", ".tsx", ".mts", ".cts", ".js", ".jsx", ".mjs", ".cjs", ".vue", ".svelte", ".py", ".go", ".java", ".kt", ".scala", ".rb",
    ".php", ".cs", ".rs", ".swift"))
# Folders of installed or generated files. They count only when Git tracks the file.
GENERATED_FOLDERS = frozenset((
    ".git", "node_modules", "dist", "build", "out", ".next", ".nuxt", ".turbo", "coverage", "vendor", "target", ".venv", "venv", "__pycache__"))
TEST_FILE = re.compile(r"(?:^|/)(?:__tests__|__mocks__|tests?|specs?|e2e)/|\.(?:test|spec)\.[a-z]+$|(?:^|/)(?:test_[^/]+|conftest)\.py$|_test\.(?:go|py)$")
NO_CODE = re.compile(r"\.d\.[cm]?ts$|(?:^|/)[^/]+\.config\.[cm]?[jt]s$")  # type declarations, settings of tools
# A requirement in a test name. `test_sec_003_...` is for languages whose test names cannot have a hyphen.
REQUIREMENT = re.compile(r"(?<![A-Za-z0-9])(FR|SEC)[-_]([0-9]{3})(?![0-9])", re.I)


class FileProblem(Exception):
    """A file cannot be used; the message never quotes its content."""


class NotLinked(Exception):
    """The project has no .sdlc/profile.yaml."""


def read_bytes(project: Path, relative: str, limit: int = MAX_BYTES) -> Optional[bytes]:
    """The content of a file below the project, or None when there is no such file."""
    pure = PurePosixPath(relative)
    if pure.is_absolute() or ".." in pure.parts or not pure.parts:
        raise FileProblem(f"{relative!r:.120} is not a path inside the project")
    path = project
    for part in pure.parts:
        path = path / part
        if path.is_symlink():
            raise FileProblem(f"{relative}: the path contains a symbolic link")
    try:
        if not path.exists():
            return None
        if not path.is_file():
            raise FileProblem(f"{relative} is not a regular file")
        with path.open("rb") as handle:
            data = handle.read(limit + 1)
    except (OSError, ValueError) as error:
        raise FileProblem(f"{relative} cannot be read ({getattr(error, 'strerror', None) or 'invalid path'})") from None
    if len(data) > limit:
        raise FileProblem(f"{relative} is larger than {limit} bytes")
    return data


def read_text(project: Path, relative: str, limit: int = MAX_BYTES) -> Optional[str]:
    data = read_bytes(project, relative, limit)
    try:
        return None if data is None else data.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise FileProblem(f"{relative} is not UTF-8 text") from None


def show(document: Dict[str, Any]) -> None:
    """Print JSON. A lone surrogate, for example from half an emoji in a test name, becomes an escape."""
    print(json.dumps(document, indent=2, ensure_ascii=False).encode("utf-8", "backslashreplace").decode("utf-8"))


def write_json(project: Path, relative: str, document: Dict[str, Any]) -> None:
    """Replace a file in one step, so a crash never leaves half a file."""
    read_bytes(project, relative)  # refuses a link anywhere on the path
    target = project / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary = tempfile.mkstemp(dir=target.parent, prefix=".testing.", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as handle:
            handle.write(json.dumps(document, indent=2, ensure_ascii=False) + "\n")
        os.chmod(temporary, 0o644)
        os.replace(temporary, target)
    except BaseException:
        with contextlib.suppress(OSError):
            os.unlink(temporary)
        raise


class Listing(NamedTuple):
    source: List[str]   # files whose coverage counts
    tests: List[str]
    code: str           # changes when a source or test file changes
    newest: float       # latest change of one of them


def _names(project: Path) -> List[str]:
    """Tracked files and new ones that .gitignore does not exclude; all files when Git cannot answer."""
    command = ["git", "-c", "core.fsmonitor=false", "-c", "core.quotePath=false", "-C", str(project), "ls-files", "-z",
               "--cached", "--others", "--exclude-standard"]
    environment = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    with contextlib.suppress(OSError, subprocess.TimeoutExpired):
        answer = subprocess.run(command, capture_output=True, timeout=30, env=environment, check=False)
        if answer.returncode == 0:
            return [os.fsdecode(name) for name in answer.stdout.split(b"\0") if name]
    found = []
    for folder, folders, names in os.walk(project):
        folders[:] = [name for name in folders if name not in GENERATED_FOLDERS]
        found += [(Path(folder) / name).relative_to(project).as_posix() for name in names]
    return found


def list_files(project: Path) -> Listing:
    source, tests, newest = [], [], 0.0
    digest = hashlib.sha256()
    for path in sorted(set(_names(project))):
        if PurePosixPath(path).suffix.lower() not in SOURCE_SUFFIXES or NO_CODE.search(path):
            continue
        file = project / path
        if file.is_symlink() or not file.is_file():
            continue
        try:
            data = file.read_bytes().replace(b"\r\n", b"\n")  # Git may change line endings at checkout
        except OSError as error:
            raise FileProblem(f"{path!r:.200} cannot be read ({error.strerror})") from None
        digest.update(path.encode("utf-8", "surrogateescape") + b"\0" + hashlib.sha256(data).digest())
        newest = max(newest, file.stat().st_mtime)
        (tests if TEST_FILE.search(path) else source).append(path.encode("utf-8", "backslashreplace").decode("utf-8"))
    return Listing(source, tests, digest.hexdigest()[:16], newest)


# --- documents --------------------------------------------------------------------------------


def read_level(project: Path) -> str:
    """The assurance level. `sdlc-validate` checks the whole file."""
    text = read_text(project, ".sdlc/profile.yaml")
    if text is None:
        raise NotLinked(".sdlc/profile.yaml not found; run /sdlc:init")
    level = re.search(r"^assurance_level:\s*[\"']?(baseline|standard|high)\b", text, re.M)
    if not level:
        raise FileProblem(".sdlc/profile.yaml has no valid assurance_level; run sdlc-validate")
    return level.group(1)


def _visible(text: str) -> str:
    """Markdown without comments and code blocks."""
    text = re.sub(r"<!--.*?(?:-->|\Z)", "", text, flags=re.S)
    return re.sub(r"^ {0,3}(`{3,}|~{3,}).*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)", "", text, flags=re.S | re.M)


def _plain(cell: str) -> str:
    """A cell without bold and code marks. A single `*` stays: it can end a path pattern."""
    return re.sub(r"^\*\*(.*)\*\*$", r"\1", cell.replace("\\|", "|").strip()).strip("` ")


def _rows(text: str) -> List[List[str]]:
    """The cells of each table row, also of header rows."""
    rows = []
    for line in text.split("\n"):
        if line.strip().startswith("|"):
            rows.append([_plain(cell) for cell in re.split(r"(?<!\\)\|", line.strip().strip("|"))])
    return rows


def _section(text: str, title: str) -> str:
    match = re.search(rf"^#+[ \t]+{re.escape(title)}[ \t]*$(.*?)(?=^#|\Z)", text, re.S | re.M | re.I)
    return match.group(1) if match else ""


def required(project: Path) -> Optional[List[str]]:
    """The functional and security requirements; None without the document."""
    text = read_text(project, REQUIREMENTS)
    if text is None:
        return None
    return sorted({row[0] for row in _rows(_visible(text)) if re.fullmatch(r"(?:FR|SEC)-[0-9]{3}", row[0])})


class Strategy(NamedTuple):
    exists: bool
    targets: Dict[str, Optional[float]]  # lines, branches
    no_branches: str                     # why the tool cannot measure branches
    other_checks: Dict[str, str]         # requirement: how it is checked
    not_measured: List[Tuple[str, str]]  # path pattern, reason

    def measured(self, path: str) -> bool:
        return not any(fnmatch.fnmatchcase(path, pattern) for pattern, _ in self.not_measured)


def read_strategy(project: Path) -> Strategy:
    raw = read_text(project, STRATEGY)
    text = _visible(raw or "")
    targets: Dict[str, Optional[float]] = {}
    for key, label in (("lines", "Line"), ("branches", "Branch")):
        match = re.search(rf"^[ \t>*-]*{label} coverage target[^\w\n]*?:[^\w\n]*?([0-9]{{1,3}}(?:\.[0-9]+)?) ?%", text, re.M | re.I)
        targets[key] = float(match.group(1)) if match and 0 < float(match.group(1)) <= 100 else None
    without = re.search(r"^[ \t>*-]*Branch coverage target[^\w\n]*?:[^\w\n]*?none\b[^\w\n]*(\w[^\n]{2,})$", text, re.M | re.I)
    checks = {row[0]: row[1] for row in _rows(_section(text, "Other checks"))
              if len(row) >= 2 and re.fullmatch(r"(?:FR|SEC)-[0-9]{3}", row[0]) and re.search(r"\w{3}", row[1])}
    paths = [(row[0], row[1]) for row in _rows(_section(text, "Not measured"))
             if len(row) >= 2 and re.search(r"[\w]", row[0]) and row[0].casefold() != "path" and re.search(r"\w{3}", row[1])]
    return Strategy(raw is not None, targets, without.group(1).strip() if without else "", checks, paths)


def plugin_version() -> str:
    return json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))["version"]


def read_results(project: Path) -> Optional[Dict[str, Any]]:
    text = read_text(project, RESULTS)
    if text is None:
        return None
    try:
        data = json.loads(text)
        ok = (data["schema"] == RESULTS_SCHEMA and isinstance(data["code"], str)
              and all(isinstance(data["tests"][key], int) for key in ("passed", "failed", "skipped"))
              and all(isinstance(item[key], int) for item in data["requirements"].values() for key in ("passed", "failed", "skipped"))
              and all(len(item) == 4 and all(isinstance(number, int) for number in item) for item in data["coverage"].values()))
        if not ok:
            raise ValueError
    except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
        raise FileProblem(f"{RESULTS} is not a valid result; run the tests and testing-record again") from None
    return data
