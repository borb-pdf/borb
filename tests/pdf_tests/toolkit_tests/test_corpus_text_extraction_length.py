import pathlib
import re

from borb.pdf import PDF
from borb.pdf.toolkit.pipeline import Pipeline
from borb.pdf.toolkit.sink.get_text import GetText
from borb.pdf.toolkit.source.operator.source import Source
from tests import corpus_test_case


class TestCorpusTextExtractionLength(corpus_test_case.CorpusTestCase):

    def _test_against_file(self, pdf_file: pathlib.Path) -> bool:
        """Compare extracted and reference text lengths after normalization."""
        document = PDF.read(where_from=pdf_file)
        if document is None:
            return False

        extracted: str = (
            Pipeline([Source(), GetText()]).process(document.get_page(0)).get(0, "")
        )
        reference_file = (
            pdf_file.parent.parent / "first-page-txt" / f"{pdf_file.stem}.txt"
        )
        reference = reference_file.read_text(encoding="utf-8")

        return len(re.sub(r"[^a-zA-Z0-9]+", "", extracted)) == len(
            re.sub(r"[^a-zA-Z0-9]+", "", reference)
        )

    def test_against_corpus(self) -> None:
        super().test_against_corpus()
