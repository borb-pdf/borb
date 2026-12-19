import pathlib

from borb.pdf import PDF
from tests import corpus_test_case


class TestCorpusPDFRead(corpus_test_case.CorpusTestCase):
    """Check that borb can open the first-page PDFs in the corpus."""

    def _test_against_file(self, pdf_file: pathlib.Path) -> bool:
        """Read the PDF and verify that its first page can be retrieved."""
        document = PDF.read(where_from=pdf_file)
        if document is None:
            return False

        document.get_page(0)
        return True

    def test_against_corpus(self) -> None:
        """Run the PDF open check through the shared corpus runner."""
        super().test_against_corpus()
