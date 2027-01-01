import ast
import collections
import pathlib
import re
import typing
import sys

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
    ):
        self.__root: pathlib.Path = root
        self.__warnings: typing.List[WarningType] = []
        self.__number_of_files_checked: int = 0
        self.__known_exceptions: typing.List[pathlib.Path] = known_exceptions

    #
    # PRIVATE
    #

    @staticmethod
    def __is_type_checking_guard(node: ast.expr) -> bool:
        return (isinstance(node, ast.Name) and node.id == "TYPE_CHECKING") or (
            isinstance(node, ast.Attribute)
            and isinstance(node.value, ast.Name)
            and node.value.id == "typing"
            and node.attr == "TYPE_CHECKING"
        )

    #
    # PUBLIC
    #

    def get_number_of_files_checked(self) -> int:
        return self.__number_of_files_checked

    def get_warnings(self) -> typing.List[WarningType]:
        return self.__warnings

    def perform_check_on_directory(self) -> None:
        stk_todo = [self.__root]
        stk_done = []
        while len(stk_todo) > 0:
            f = stk_todo.pop(0)
            if f.is_dir():

                # IF we have reached the /.github directory
                # THEN do not delve into it
                if f.name == ".github":
                    continue

                # IF we have reached the /.venv directory
                # THEN do not delve into it
                if f.name == ".venv":
                    continue

                # IF we have reached the /tests directory
                # THEN do not delve into it
                if f.name == "tests":
                    continue
                stk_todo += [subdir for subdir in f.iterdir()]
            else:
                if f.name.endswith(".py"):
                    stk_done += [f]

        # filter out known_exceptions
        # fmt: off
        known_exceptions_01 = [x for x in self.__known_exceptions if isinstance(x, pathlib.Path)]
        known_exceptions_02 = [re.compile(x) for x in self.__known_exceptions if isinstance(x, str)]
        stk_done = [x for x in stk_done if x not in known_exceptions_01]
        stk_done = [x for x in stk_done if not any([y.match(x.name) is not None for y in known_exceptions_02])]
        # fmt: on

        # perform_check_on_file for each item in stk_done
        stk_done.sort(key=lambda x: x.name)
        for f in stk_done:
            self.perform_check_on_file(f)

    def perform_check_on_file(self, file: pathlib.Path) -> None:
        self.__number_of_files_checked += 1
        try:
            syntax = ast.parse(file.read_text(encoding="utf-8"), filename=str(file))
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

        # Each import is identified by its module, name and alias.
        # An empty module denotes a plain import.
        allowed_imports: typing.Set[typing.Tuple[str, str, typing.Optional[str]]] = {
            ("", name, None)
            for name in (
                "base64",
                "black",
                "collections",
                "copy",
                "datetime",
                "enum",
                "functools",
                "hashlib",
                "io",
                "itertools",
                "json",
                "logging",
                "math",
                "os",
                "pathlib",
                "random",
                "re",
                "requests",
                "setuptools",
                "sys",
                "threading",
                "typing",
                "zlib",
            )
        }
        allowed_imports.add(("__future__", "annotations", None))

        # Optional dependencies are allowed only for static type checking.
        type_checking_imports = {
            ("PIL.Image", "Image", "PILImage"),
            ("fontTools.ttLib", "TTFont", None),
            ("types", "ModuleType", None),
        }
        type_checking_nodes = {
            child
            for node in syntax.body
            if isinstance(node, ast.If)
            and CheckSomethingTemplate.__is_type_checking_guard(node.test)
            for child in node.body
            if isinstance(child, (ast.Import, ast.ImportFrom))
        }

        # Image decoding has a small, separate set of permitted imports.
        if file.parent.name == "image_decoder":
            allowed_imports.update(
                {
                    ("bisect", "bisect_right", None),
                    ("", "operator", None),
                    ("io", "BytesIO", None),
                    ("struct", "pack", None),
                    ("struct", "unpack_from", None),
                    ("PIL", "Image", None),
                    ("PIL", "ImageCms", None),
                    ("PIL", "UnidentifiedImageError", None),
                }
            )

        # Mermaid uses optional local rendering dependencies.
        if file.name == "mermaid.py" and file.parent.name == "image":
            allowed_imports.update(
                {
                    ("", "mermaidx", None),
                    ("", "PIL.Image", None),
                }
            )

        # Digital signatures use the optional cryptography package.
        if (
            file.name == "digital_signature_visitor.py"
            and file.parent.name == "write_new"
        ):
            allowed_imports.update(
                {
                    ("cryptography.hazmat.primitives", "hashes", None),
                    ("cryptography.hazmat.primitives", "serialization", None),
                    ("cryptography.hazmat.primitives.serialization", "pkcs12", None),
                    ("cryptography.hazmat.primitives.serialization", "pkcs7", None),
                }
            )

        # Examine every import, including imports inside functions and classes.
        for node in ast.walk(syntax):
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue

            module = ""
            if isinstance(node, ast.ImportFrom):
                module = "." * node.level + (node.module or "")
                if module.startswith("borb."):
                    continue

            permitted = allowed_imports
            if node in type_checking_nodes:
                permitted = allowed_imports | type_checking_imports
            if all(
                (module, alias.name, alias.asname) in permitted for alias in node.names
            ):
                continue

            self.__warnings.append(
                WarningType(
                    file=file,
                    function=None,
                    line_number=node.lineno,
                    text=f"Forbidden import {ast.unparse(node)}",
                )
            )


if __name__ == "__main__":
    checker = CheckSomethingTemplate(
        root=pathlib.Path(sys.argv[1]),
        known_exceptions=[
            "a4_portrait.py",
            "aes128_security_handler.py",
            "aes256_security_handler.py",
            "avatar.py",
            "barcode.py",
            "code_snippet.py",
            "conformance_checks.py",
            "equation.py",
            "get_images.py",
            "google_true_type_font.py",
            "image.py",
            "legacy_security_handler.py",
            "license.py",
            "openai_image.py",
            "pdf_security_bytes.py",
            "qr_code.py",
            "rc4_security_handler.py",
            "screenshot.py",
            "slideshow.py",
            "sound_annotation.py",
            "true_type_font.py",
            "true_type_font_subsetter.py",
            "unsplash.py",
            "usage_statistics.py",
            "validation_visitor.py",
            "version.py",
            "watermark.py",
        ],
    )
    checker.perform_check_on_directory()
    warnings: typing.List[WarningType] = checker.get_warnings()

    # IF everything passed
    # THEN display pass text
    if len(warnings) == 0:
        print(
            f"Finished checking {checker.get_number_of_files_checked()} file(s), everything OK"
        )

    # IF there are warnings
    # THEN display them
    if len(warnings) > 0:
        print(
            f"Finished checking {checker.get_number_of_files_checked()} file(s), found {len(warnings)} warnings:"
        )
        for w in warnings:
            if (
                w.file is not None
                and w.function is not None
                and w.line_number is not None
                and w.text is not None
            ):
                print(f"{w.file}:{w.function}:{w.line_number} {w.text}")
                continue
            if w.file is not None and w.line_number is not None and w.text is not None:
                print(f"{w.file}:{w.line_number} {w.text}")
                continue
            if w.file is not None and w.text is not None:
                print(f"{w.file} {w.text}")
                continue
            if w.file is not None:
                print(f"{w.file}")
                continue

        sys.exit(1)
