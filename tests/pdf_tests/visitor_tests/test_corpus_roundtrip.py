import pathlib
import shutil
import tempfile

from borb.pdf import PDF
from tests.corpus_test_case import CorpusTestCase
from tests.visual_assert import VisualAssert


class TestCorpusRoundTrip(CorpusTestCase):
    """Check that reading and rewriting corpus PDFs preserves their appearance."""

    def _test_against_file(self, pdf_file: pathlib.Path) -> bool:
        """Compare the original and rewritten first-page PDF renders."""
        document = PDF.read(where_from=pdf_file)
        if document is None:
            return False

        with tempfile.TemporaryDirectory() as directory:
            work_dir = pathlib.Path(directory)
            original = work_dir / "original.pdf"
            rewritten = work_dir / "rewritten.pdf"

            # VisualAssert writes renders next to the PDFs. Keep those out of the corpus.
            shutil.copyfile(pdf_file, original)
            PDF.write(what=document, where_to=rewritten)

            VisualAssert.assert_equals(
                original,
                rewritten,
                create_ground_truth_if_missing=False,
            )

        return True

    def test_against_0017(self):
        pdf_file: pathlib.Path = (
            CorpusTestCase._CorpusTestCase__FIRST_PAGE_DIR / "0017.pdf"
        )
        self._test_against_file(pdf_file=pdf_file)

    def test_against_corpus(self) -> None:
        """Run the visual round-trip check through the shared corpus runner."""
        super().test_against_corpus()
