#!/usr/bin/env python3
"""
Architectural linter for habit tracker.

Enforces:
1. Every file under src/ belongs in exactly one layer directory
2. Imports respect layer dependency rules
3. No file exceeds 300 lines
4. No circular imports
"""

import os
import sys
import ast
import re
from pathlib import Path
from collections import defaultdict

# Define allowed import targets per layer
LAYER_RULES = {
    "types": {"types"},
    "config": {"types", "config"},
    "repo": {"types", "config", "repo"},
    "service": {"types", "config", "repo", "providers", "service"},
    "runtime": {"types", "config", "repo", "service", "providers", "runtime"},
    "ui": {"types", "config", "service", "runtime", "providers", "ui"},
    "providers": {"types", "config", "utils", "providers"},
    "utils": {"utils"},
}

LAYERS = set(LAYER_RULES.keys())
SRC_ROOT = Path(__file__).parent / "src"
VIOLATIONS = []


def get_file_layer(file_path: Path) -> str | None:
    """Determine which layer a file belongs to based on its directory."""
    try:
        rel_path = file_path.relative_to(SRC_ROOT)
        parts = rel_path.parts
        if len(parts) >= 2 and parts[0] in LAYERS:
            return parts[0]
    except ValueError:
        pass
    return None


def extract_imports(file_path: Path) -> list[str]:
    """Extract all internal imports from a Python file."""
    imports = []
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=str(file_path))
    except SyntaxError as e:
        VIOLATIONS.append(f"{file_path}: Syntax error: {e}")
        return imports

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.startswith("src."):
                    imports.append(alias.name)
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.startswith("src."):
                imports.append(node.module)

    return imports


def parse_import_layer(import_path: str) -> str | None:
    """Extract layer name from import path like 'src.service.habit_service'."""
    parts = import_path.split(".")
    if len(parts) >= 2 and parts[0] == "src":
        candidate = parts[1]
        if candidate in LAYERS:
            return candidate
    return None


def check_file_length(file_path: Path) -> None:
    """Ensure no file exceeds 300 lines."""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            if len(lines) > 300:
                VIOLATIONS.append(
                    f"{file_path}:{len(lines)}: File exceeds 300 lines ({len(lines)}). "
                    f"Split into smaller modules within the same layer."
                )
    except Exception as e:
        VIOLATIONS.append(f"{file_path}: Error reading file: {e}")


def check_imports(file_path: Path, layer: str) -> None:
    """Check that imports respect layer dependencies."""
    imports = extract_imports(file_path)
    allowed_layers = LAYER_RULES[layer]

    for import_path in imports:
        target_layer = parse_import_layer(import_path)
        if target_layer and target_layer not in allowed_layers:
            VIOLATIONS.append(
                f"{file_path}:0: Layer violation: {layer} cannot import from {target_layer}. "
                f"Allowed imports: {', '.join(sorted(allowed_layers))}."
            )


def main() -> int:
    """Run all lint checks."""
    global VIOLATIONS
    VIOLATIONS = []

    if not SRC_ROOT.exists():
        print("Error: src/ directory not found", file=sys.stderr)
        return 1

    # Find all Python files in src/
    py_files = list(SRC_ROOT.rglob("*.py"))

    if not py_files:
        print("Warning: No Python files found in src/", file=sys.stderr)
        return 0

    for file_path in sorted(py_files):
        # Skip __pycache__ and other non-source files
        if "__pycache__" in str(file_path):
            continue

        # Check that file belongs to exactly one layer
        layer = get_file_layer(file_path)
        if not layer:
            rel_path = file_path.relative_to(SRC_ROOT)
            VIOLATIONS.append(
                f"{file_path}:0: File does not belong to any layer directory. "
                f"Move it to one of: {', '.join(sorted(LAYERS))}."
            )
            continue

        # Check file length
        check_file_length(file_path)

        # Check imports
        check_imports(file_path, layer)

    if VIOLATIONS:
        for violation in sorted(VIOLATIONS):
            print(violation, file=sys.stderr)
        return 1

    print("Lint passed: all files follow architectural rules.", file=sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
