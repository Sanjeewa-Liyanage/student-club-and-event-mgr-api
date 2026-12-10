"""Static architectural rules, enforced by parsing imports with `ast`.

These complement `.importlinter` (which is also executed below) and give
precise, file-level failure messages. Both import styles are covered:
`import a.b` and `from a import b` (including relative imports).
"""

from __future__ import annotations

import ast
import configparser
import subprocess
import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import pytest

pytestmark = pytest.mark.architecture

ROOT = Path(__file__).resolve().parents[2]
TOP_LEVEL_PACKAGES = ("config", "modules", "shared", "infrastructure", "integration")

# package -> top-level packages it must never import
FORBIDDEN_DEPENDENCIES: dict[str, set[str]] = {
    "shared": {"config", "modules", "infrastructure", "integration"},
    "infrastructure": {"config", "modules", "integration"},
    "integration": {"config", "modules"},
    "modules": {"config"},
}


@dataclass(frozen=True)
class ImportRef:
    source_file: Path
    source_module: str
    target: str
    lineno: int

    def __str__(self) -> str:
        rel = self.source_file.relative_to(ROOT).as_posix()
        return f"{rel}:{self.lineno} imports {self.target}"


def _module_name(path: Path) -> str:
    parts = list(path.relative_to(ROOT).with_suffix("").parts)
    if parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _resolve_relative(source_module: str, is_package: bool, level: int, name: str | None) -> str:
    base = source_module.split(".")
    if not is_package:
        base = base[:-1]
    base = base[: len(base) - (level - 1)] if level > 1 else base
    return ".".join([*base, name] if name else base)


def extract_imports(
    source: str, source_module: str, *, is_package: bool = False
) -> list[tuple[str, int]]:
    """Return (fully qualified target, line) pairs for every import in `source`."""
    targets: list[tuple[str, int]] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            targets.extend((alias.name, node.lineno) for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            base = (
                _resolve_relative(source_module, is_package, node.level, node.module)
                if node.level
                else node.module or ""
            )
            # `from pkg import name` may import a submodule; record both forms.
            targets.append((base, node.lineno))
            targets.extend((f"{base}.{alias.name}", node.lineno) for alias in node.names)
    return targets


def iter_project_imports() -> Iterator[ImportRef]:
    for package in TOP_LEVEL_PACKAGES:
        for path in (ROOT / package).rglob("*.py"):
            module = _module_name(path)
            source = path.read_text(encoding="utf-8")
            for target, lineno in extract_imports(
                source, module, is_package=path.name == "__init__.py"
            ):
                yield ImportRef(path, module, target, lineno)


def business_module_of(dotted: str) -> str | None:
    parts = dotted.split(".")
    return parts[1] if len(parts) >= 2 and parts[0] == "modules" else None


def cross_module_violation(source_module: str, target: str) -> bool:
    """True if `source_module` reaches into another business module's internals."""
    source_owner = business_module_of(source_module)
    target_owner = business_module_of(target)
    if source_owner is None or target_owner is None or source_owner == target_owner:
        return False
    parts = target.split(".")
    # `from modules.x import api` yields both "modules.x" and "modules.x.api";
    # the bare package form is tolerated only alongside an `api` submodule import.
    return len(parts) >= 3 and parts[2] != "api"


def business_modules() -> list[str]:
    return sorted(
        p.name for p in (ROOT / "modules").iterdir() if p.is_dir() and (p / "apps.py").is_file()
    )


def find_cycles(graph: dict[str, set[str]]) -> list[list[str]]:
    """Return every elementary cycle reachable in a small directed graph."""
    cycles: list[list[str]] = []

    def visit(node: str, path: list[str]) -> None:
        for neighbour in sorted(graph.get(node, ())):
            if neighbour == path[0]:
                cycles.append([*path, neighbour])
            elif neighbour not in path and neighbour > path[0]:
                visit(neighbour, [*path, neighbour])

    for start in sorted(graph):
        visit(start, [start])
    return cycles


# ---------------------------------------------------------------------------
# Checker self-tests (guard against a silently vacuous rule)
# ---------------------------------------------------------------------------
class TestCheckerDetectsViolations:
    @pytest.mark.parametrize(
        "statement",
        [
            "from modules.student.models import Student",
            "import modules.student.services.student_service",
            "from modules.student import selectors",
            "from modules.student.serializers.request import X",
        ],
    )
    def test_flags_internal_cross_module_imports(self, statement):
        targets = extract_imports(statement, "modules.club.services.club_service")

        assert any(
            cross_module_violation("modules.club.services.club_service", t) for t, _ in targets
        )

    @pytest.mark.parametrize(
        "statement",
        [
            "from modules.student.api.contracts import get_student",
            "from modules.student.api.dto import StudentDTO",
            "from modules.student import api",
            "from modules.club.models import Club",  # own module
            "from ..models import Club",  # relative, own module
        ],
    )
    def test_allows_public_api_and_own_internals(self, statement):
        source = "modules.club.services.club_service"
        targets = extract_imports(statement, source)

        assert not any(cross_module_violation(source, t) for t, _ in targets)

    def test_relative_imports_are_resolved(self):
        targets = {
            t for t, _ in extract_imports("from ..models import Club", "modules.club.services.x")
        }

        assert "modules.club.models.Club" in targets

    def test_cycle_detection(self):
        assert find_cycles({"a": {"b"}, "b": {"c"}, "c": {"a"}}) == [["a", "b", "c", "a"]]
        assert find_cycles({"a": {"b"}, "b": {"c"}}) == []


# ---------------------------------------------------------------------------
# Rules applied to the real code base
# ---------------------------------------------------------------------------
def test_modules_only_use_public_contracts_of_other_modules():
    violations = [
        str(ref)
        for ref in iter_project_imports()
        if cross_module_violation(ref.source_module, ref.target)
    ]

    assert not violations, "Use modules.<name>.api instead:\n" + "\n".join(violations)


def test_layer_dependencies_point_inwards():
    violations = []
    for ref in iter_project_imports():
        source_package = ref.source_module.split(".")[0]
        target_package = ref.target.split(".")[0]
        if target_package in FORBIDDEN_DEPENDENCIES.get(source_package, set()):
            violations.append(str(ref))

    assert not violations, "Forbidden layer dependency:\n" + "\n".join(violations)


def test_business_modules_have_no_circular_dependencies():
    graph: dict[str, set[str]] = {name: set() for name in business_modules()}
    for ref in iter_project_imports():
        source_owner = business_module_of(ref.source_module)
        target_owner = business_module_of(ref.target)
        if source_owner and target_owner and source_owner != target_owner:
            graph.setdefault(source_owner, set()).add(target_owner)

    assert not find_cycles(graph), f"Circular module dependencies: {find_cycles(graph)}"


@pytest.mark.parametrize("module", business_modules())
def test_business_module_follows_structure(module):
    module_dir = ROOT / "modules" / module

    for required in ("__init__.py", "apps.py", "api/__init__.py", "migrations/__init__.py"):
        assert (module_dir / required).is_file(), f"modules/{module}/{required} is missing"


@pytest.mark.parametrize("module", business_modules())
def test_business_module_is_registered_and_protected(module, settings):
    assert f"modules.{module}" in settings.INSTALLED_APPS

    parser = configparser.ConfigParser()
    parser.read(ROOT / ".importlinter", encoding="utf-8")
    protected = {
        line.strip()
        for section in parser.sections()
        if parser.get(section, "type", fallback="") == "protected"
        for line in parser.get(section, "protected_modules").splitlines()
    }

    assert f"modules.{module}.models" in protected, (
        f"Add a 'protected' contract for modules.{module} to .importlinter"
    )


def test_import_linter_contracts_are_kept():
    """Run the `.importlinter` contracts exactly as the `lint-imports` CLI does."""
    script = (
        "import sys; from importlinter.cli import lint_imports; "
        "sys.exit(lint_imports(config_filename='.importlinter', no_cache=True))"
    )
    result = subprocess.run(  # noqa: S603 - fixed interpreter and arguments
        [sys.executable, "-c", script], cwd=ROOT, capture_output=True, text=True, check=False
    )

    assert result.returncode == 0, result.stdout + result.stderr
