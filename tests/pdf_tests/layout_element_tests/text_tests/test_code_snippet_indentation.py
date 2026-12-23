"""Verify indentation handling in code snippets."""

import json
import pathlib
import sys
import tempfile
import typing
from unittest.mock import patch

from borb.pdf import Document, Page, Pipeline, Source
from borb.pdf.layout_element.text.code_snippet import CodeSnippet
from borb.pdf.toolkit.sink.get_events_as_json import GetEventsAsJSON
from tests.test_case import TestCase


class TestCodeSnippetIndentation(TestCase):
    """Check that removing common indentation does not change the code."""

    def test_code_snippet_indentation(self) -> None:
        """Preserve the relative indentation of single-line and multiline code."""
        cases: typing.List[typing.Tuple[str, bool, typing.List[str]]] = [
            ("print(42)", True, ["print(42)"]),
            ("    print(42)", True, ["print(42)"]),
            ("    print(42)", False, ["    print(42)"]),
            ("    if True:\n      print(42)", True, ["if True:", "  print(42)"]),
            (
                "    if True:\n      print(42)",
                False,
                ["    if True:", "      print(42)"],
            ),
            ("print(42)\nprint(43)", True, ["print(42)", "print(43)"]),
            ("\tif True:\n\t\tprint(42)", True, ["if True:", "    print(42)"]),
            ("    if True:\r\n      print(42)", True, ["if True:", "  print(42)"]),
            ('    x = """a\n      b"""', True, ['x = """a', '  b"""']),
        ]
        for code, remove_common_indent, expected in cases:
            for disable_highlighting in (True, False):
                with self.subTest(
                    code=code,
                    remove_common_indent=remove_common_indent,
                    disable_highlighting=disable_highlighting,
                ):
                    # Test the normal path and the optional-dependency fallback.
                    with patch.dict(
                        sys.modules, {"pygments": None} if disable_highlighting else {}
                    ):
                        lines = CodeSnippet._CodeSnippet__code_to_chunks(  # type: ignore[attr-defined]
                            code=code,
                            remove_common_indent=remove_common_indent,
                        )
                    self.assertEqual(
                        ["".join(chunk.get_text() for chunk in line) for line in lines],
                        expected,
                    )

    def test_code_snippet_renders_indentation(self) -> None:
        """Verify that the rendered nested line starts further to the right."""
        document = Document()
        page = Page()
        document.append_page(page)
        CodeSnippet(code="    if True:\n      print(42)").paint(
            available_space=(60, 60, 400, 600), page=page
        )

        with tempfile.TemporaryDirectory() as directory:
            events_file = pathlib.Path(directory) / "events.json"
            Pipeline([Source(), GetEventsAsJSON(where_to=events_file)]).process(page)
            events = json.loads(events_file.read_text())["0"]

        outer = next(e for e in events if e.get("text", "").startswith("if"))
        inner = next(e for e in events if e.get("text", "").startswith("print"))
        self.assertGreater(inner["x"], outer["x"])
        self.assertLess(inner["y"], outer["y"])
