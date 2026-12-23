"""The module guide, enforced: who may use whom, who may use which library, and the docs."""
import ast
from pathlib import Path

import pytest

# the source folder, not the installed package: the .md files are for developers and are not shipped
PACKAGE = Path(__file__).parent.parent / "src" / "rlpp"

# docs/design/module_guide.md, section 3. Anything not listed is forbidden
USES = {
    "config": set(),
    "object_types": {"config"},
    "sprites": {"config"},
    "canvas": {"object_types", "config"},
    "project_store": {"sprites", "object_types"},
    "exporter": {"object_types"},
    "designer": {"canvas", "project_store", "exporter", "sprites", "object_types", "config"},
    "processor": {"exporter"},
    "rl_processor": {"exporter"},
    "rlpp_designer": {"designer"},
}
LIBRARY_OWNERS = {"PySide6": {"designer"}, "cv2": {"sprites"}}


def files_of(module):
    single = PACKAGE / f"{module}.py"
    return [single] if single.exists() else sorted((PACKAGE / module).rglob("*.py"))


def imports_of(module):
    names = set()
    for path in files_of(module):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names |= {alias.name for alias in node.names}
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                names |= {f"rlpp.{a.name}" for a in node.names} if node.module == "rlpp" else {node.module}
    return names


def test_every_module_is_in_the_guide():
    found = {p.stem for p in PACKAGE.iterdir() if (p.suffix == ".py" or (p / "__init__.py").exists())}
    assert found - {"__init__", "resources"} == set(USES)


@pytest.mark.parametrize("module", USES)
def test_module_only_uses_what_the_guide_allows(module):
    used = {name.split(".")[1] for name in imports_of(module) if name.startswith("rlpp.")} - {module}
    assert used <= USES[module]


@pytest.mark.parametrize("library", LIBRARY_OWNERS)
def test_library_stays_hidden_in_its_module(library):
    users = {m for m in USES if library in {name.split(".")[0] for name in imports_of(m)}}
    assert users == LIBRARY_OWNERS[library]


@pytest.mark.parametrize("module", ["config", "object_types", "sprites", "canvas", "project_store", "exporter", "designer"])
def test_module_has_its_document(module):
    folder = PACKAGE if (PACKAGE / f"{module}.py").exists() else PACKAGE / module
    assert (folder / f"{module}.md").read_text(encoding="utf-8").startswith("# ")
