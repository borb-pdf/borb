from pathlib import Path
from tempfile import TemporaryDirectory

from borb.pdf import PDF, Document, Page, X11Color
from borb.pdf.layout_element.annotation.highlight_annotation import HighlightAnnotation
from tests.test_case import TestCase


class TestHighlightAnnotationStrokeColor(TestCase):

    def test_highlight_annotation_stroke_color(self) -> None:
        """Preserve the annotation's stroke color in the saved PDF."""
        document = Document()
        page = Page()
        document.append_page(page)
        HighlightAnnotation(size=(100, 100), stroke_color=X11Color.PRUSSIAN_BLUE).paint(
            available_space=(60, 60, 400, 600), page=page
        )

        with TemporaryDirectory() as directory:
            output = Path(directory) / "highlight.pdf"
            PDF.write(what=document, where_to=output)
            reopened = PDF.read(where_from=output)

        assert reopened is not None
        (annotation,) = reopened.get_page(0)["Annots"]
        self.assertEqual(annotation["Subtype"], "Highlight")
        self.assertEqual(len(annotation["C"]), 3)
        for actual, expected in zip(annotation["C"], (11, 57, 84)):
            self.assertAlmostEqual(actual, expected / 255, places=4)
