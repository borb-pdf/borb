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

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        root: pathlib.Path,
        known_exceptions: typing.List[typing.Union[pathlib.Path, str]],
    ) -> None:
        self.__known_exceptions = known_exceptions
        self.__number_of_files_checked = 0
        self.__root = root
        self.__warnings: typing.List[WarningType] = []

    #
    # PRIVATE
    #

    def __check_scope(self, file: pathlib.Path, prefix: str, scope: ast.AST) -> None:
        definitions = sorted(self.__definitions_in(scope), key=lambda node: node.lineno)
        functions = [
            node
            for node in definitions
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]
        expected = sorted(
            functions,
            key=lambda node: (
                (
                    0
                    if isinstance(scope, ast.ClassDef) and node.name == "__init__"
                    else 1 if node.name.startswith("_") else 2
                ),
                node.name,
            ),
        )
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
        for child in ast.iter_child_nodes(scope):
            if isinstance(child, (ast.AsyncFunctionDef, ast.ClassDef, ast.FunctionDef)):
                yield child
            else:
                yield from CheckSomethingTemplate.__definitions_in(child)

    #
    # PUBLIC
    #

    def get_number_of_files_checked(self) -> int:
        return self.__number_of_files_checked

    def get_warnings(self) -> typing.List[WarningType]:
        return self.__warnings

    def perform_check_on_directory(self) -> None:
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
            elif (
                path.suffix == ".py"
                and path not in excluded_paths
                and not any(pattern.match(path.name) for pattern in excluded_patterns)
            ):
                files.append(path)

        for file in sorted(files, key=lambda path: (path.name, str(path))):
            self.perform_check_on_file(file)

    def perform_check_on_file(self, file: pathlib.Path) -> None:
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
