#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Reject standalone keyword-only parameter separators in Python signatures."""

import ast
import os
import pathlib
import sys


def check(root: pathlib.Path) -> int:
    """Check Python definitions for bare star separators, returning an exit code."""
    ignored_directories = {
        ".git",
        ".venv",
        "venv",
        ".mypy_cache",
        ".pytest_cache",
        ".ruff_cache",
        ".tox",
        "__pycache__",
    }
    number_of_files_checked = 0
    warnings = []

    for directory, subdirectories, files in os.walk(root):
        subdirectories[:] = sorted(
            name for name in subdirectories if name not in ignored_directories
        )
        for filename in sorted(files):
            if not filename.endswith(".py"):
                continue
            path = pathlib.Path(directory) / filename
            number_of_files_checked += 1
            try:
                syntax = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
            except (OSError, UnicodeError, SyntaxError) as error:
                warnings.append(f"{path}: Unable to parse Python file: {error}")
                continue

            for node in ast.walk(syntax):
                if not isinstance(
                    node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
                ):
                    continue

                # IF keyword-only arguments exist without a variadic argument
                # THEN a standalone star separator is present in the signature.
                if node.args.kwonlyargs and node.args.vararg is None:
                    function_name = (
                        node.name if not isinstance(node, ast.Lambda) else "<lambda>"
                    )
                    warnings.append(
                        f"{path}:{node.lineno} {function_name}: "
                        "Standalone keyword-only separator (*,) is not allowed."
                    )

    if warnings:
        print(
            f"Finished checking {number_of_files_checked} file(s), "
            f"found {len(warnings)} warnings:"
        )
        for warning in warnings:
            print(warning)
        return 1

    print(f"Finished checking {number_of_files_checked} file(s), everything OK")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2 or not pathlib.Path(sys.argv[1]).is_dir():
        print("Usage: python check_keyword_only_separators.py <directory>")
        sys.exit(2)
    sys.exit(check(pathlib.Path(sys.argv[1])))
