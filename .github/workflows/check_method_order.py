"""Check method ordering within each lexical scope."""

import ast
import collections
import pathlib
import re
import sys
import tokenize
import typing

WarningType = collections.namedtuple(
    "WarningType",
    field_names=[
        "file",
        "function",
        "line_number",
        "text",
    ],
)


class CheckSomethingTemplate:
    """Collect and report methods that appear outside their expected order."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        root: pathlib.Path,
        known_exceptions: typing.List[typing.Union[pathlib.Path, str]],
    ) -> None:
        """Initialize the checker with its search root and file exclusions."""
        self.__known_exceptions = known_exceptions
        self.__number_of_files_checked = 0
        self.__root = root
        self.__warnings: typing.List[WarningType] = []

    #
    # PRIVATE
    #

    def __check_scope(self, file: pathlib.Path, prefix: str, scope: ast.AST) -> None:
        """Check the methods declared immediately within a scope, then its children."""
        definitions = sorted(self.__definitions_in(scope), key=lambda node: node.lineno)
        functions = [
            node
            for node in definitions
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]

        def get_order(
            node: typing.Union[ast.FunctionDef, ast.AsyncFunctionDef],
        ) -> typing.Tuple[int, str]:
            """Place constructors first, private methods next, and public methods last."""
            if isinstance(scope, ast.ClassDef) and node.name == "__init__":
                return 0, node.name
            if node.name.startswith("_"):
                return 1, node.name
            return 2, node.name

        # Methods in each visibility group are sorted alphabetically.
        expected = sorted(functions, key=get_order)
        expected_positions = {
            node: position for position, node in enumerate(expected, start=1)
        }

        for position, node in enumerate(functions, start=1):
            expected_position = expected_positions[node]
            if position != expected_position:
                self.__warnings.append(
                    WarningType(
                        file=file,
                        function=f"{prefix}{node.name}",
                        line_number=node.lineno,
                        text=f"Should be at position {expected_position} in its scope.",
                    )
                )

        for node in definitions:
            self.__check_scope(file=file, prefix=f"{prefix}{node.name}.", scope=node)

    @staticmethod
    def __definitions_in(
        scope: ast.AST,
    ) -> typing.Iterator[
        typing.Union[ast.AsyncFunctionDef, ast.ClassDef, ast.FunctionDef]
    ]:
        """Yield immediate definitions, without traversing into their own scopes."""
        for child in ast.iter_child_nodes(scope):
            if isinstance(child, (ast.AsyncFunctionDef, ast.ClassDef, ast.FunctionDef)):
                yield child
            else:
                yield from CheckSomethingTemplate.__definitions_in(child)

    #
    # PUBLIC
    #

    def get_number_of_files_checked(self) -> int:
        """Return the number of source files checked."""
        return self.__number_of_files_checked

    def get_warnings(self) -> typing.List[WarningType]:
        """Return the collected method-order warnings."""
        return self.__warnings

    def perform_check_on_directory(self) -> None:
        """Visit every Python file outside the excluded paths and directories."""
        excluded_paths = {
            entry
            for entry in self.__known_exceptions
            if isinstance(entry, pathlib.Path)
        }
        excluded_patterns = [
            re.compile(entry)
            for entry in self.__known_exceptions
            if isinstance(entry, str)
        ]

        files: typing.List[pathlib.Path] = []
        pending = [self.__root]
        while pending:
            path = pending.pop()
            if path.is_dir():
                if path.name not in {".github", ".venv", "tests"}:
                    pending.extend(path.iterdir())
                continue

            # Only Python source files participate in the ordering check.
            if path.suffix != ".py":
                continue

            # Exclusions can name an exact path or match a filename pattern.
            if path in excluded_paths:
                continue
            if any(pattern.match(path.name) for pattern in excluded_patterns):
                continue

            files.append(path)

        for file in sorted(files, key=lambda path: (path.name, str(path))):
            self.perform_check_on_file(file)

    def perform_check_on_file(self, file: pathlib.Path) -> None:
        """Parse a file and report syntax or ordering warnings."""
        self.__number_of_files_checked += 1
        try:
            with tokenize.open(str(file)) as handle:
                tree = ast.parse(handle.read(), filename=str(file))
        except (OSError, SyntaxError, UnicodeError) as error:
            self.__warnings.append(
                WarningType(
                    file=file,
                    function=None,
                    line_number=getattr(error, "lineno", None),
                    text=f"Unable to check file: {error}",
                )
            )
            return

        self.__check_scope(file=file, prefix="", scope=tree)


if __name__ == "__main__":
    checker = CheckSomethingTemplate(
        root=pathlib.Path(sys.argv[1]), known_exceptions=[]
    )
    checker.perform_check_on_directory()
    warnings: typing.List[WarningType] = checker.get_warnings()
    if not warnings:
        print(
            f"Finished checking {checker.get_number_of_files_checked()} file(s), everything OK"
        )
    else:
        print(
            f"Finished checking {checker.get_number_of_files_checked()} file(s), found {len(warnings)} warnings:"
        )
        for warning in warnings:
            print(
                f"{warning.file}:{warning.function or ''}:{warning.line_number or ''} {warning.text}"
            )
        sys.exit(1)
