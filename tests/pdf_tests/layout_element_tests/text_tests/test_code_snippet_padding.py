import sys
from unittest.mock import patch

from borb.pdf import Document, Page
from borb.pdf.layout_element.text.code_snippet import CodeSnippet
from tests.test_case import TestCase


class TestCodeSnippetPadding(TestCase):

    def test_code_snippet_padding(self) -> None:
        """Render a code snippet with padding on all four sides."""
        document = Document()
        page = Page()
        document.append_page(page)

        # The ground truth uses the plain-text fallback without syntax highlighting.
        with patch.dict(sys.modules, {"pygments": None}):
            code_snippet = CodeSnippet(
                code="print(42)",
                padding_bottom=12,
                padding_left=24,
                padding_right=24,
                padding_top=12,
            )
        code_snippet.paint(available_space=(60, 60, 400, 600), page=page)

        self.write(what=document, where_to="test_code_snippet_padding.pdf")
