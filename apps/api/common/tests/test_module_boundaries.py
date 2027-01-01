"""Keep module-owned models behind service interfaces (architecture rule)."""

import ast
from importlib.util import resolve_name
from pathlib import Path

MODULES = Path(__file__).resolve().parents[2] / "modules"


def test_only_owners_import_their_models_in_application_code() -> None:
    violations = []
    for source in sorted(MODULES.rglob("*.py")):
        relative = source.relative_to(MODULES)
        if {"tests", "migrations"}.intersection(relative.parts) or source.name.startswith("test_"):
            continue
        owner = relative.parts[0]
        package = ".".join(("modules", *relative.parts[:-1]))
        for node in ast.walk(ast.parse(source.read_bytes())):
            if isinstance(node, ast.ImportFrom):
                parent = resolve_name("." * node.level + (node.module or ""), package)
                targets = [f"{parent}.{alias.name}" for alias in node.names]
            elif isinstance(node, ast.Import):
                targets = [alias.name for alias in node.names]
            else:
                continue
            for target in targets:
                match target.split("."):
                    case ["modules", other, "models", *_] if other != owner:
                        violations.append(f"{relative}:{node.lineno} imports {target}")
    assert not violations, violations
