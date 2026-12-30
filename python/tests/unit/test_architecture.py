"""Enforces the dependency rule: source code may only depend on inner layers."""

import ast
from pathlib import Path

import pytest

SRC = Path(__file__).parents[2] / "src"
ALLOWED = {
    "domain": {"domain"},
    "usecases": {"domain", "usecases"},
    "interface": {"domain", "usecases", "interface"},
}
FRAMEWORKS = {"fastapi", "starlette", "sqlalchemy", "pydantic", "jwt", "bcrypt", "uvicorn"}


def imported_modules(path: Path) -> set[str]:
    modules: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            assert node.level == 0, f"{path}: use absolute imports"
            modules.add(node.module or "")
    return modules


@pytest.mark.parametrize("layer", ALLOWED)
def test_layer_only_imports_inner_layers(layer: str) -> None:
    files = list((SRC / layer).rglob("*.py"))
    assert files
    for path in files:
        for module in imported_modules(path):
            parts = module.split(".")
            if parts[0] == "src":
                assert parts[1] in ALLOWED[layer], f"{path} imports {module}"
            elif layer != "interface":
                assert parts[0] not in FRAMEWORKS, f"{path} imports {module}"
