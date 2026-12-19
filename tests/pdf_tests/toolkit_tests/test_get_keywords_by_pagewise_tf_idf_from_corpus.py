import pathlib

from borb.pdf import GetKeywordsByPagewiseTFIDF, PDF, Pipeline, Source
from tests import corpus_test_case


class TestGetKeywordsByPagewiseTFIDFFromCorpus(corpus_test_case.CorpusTestCase):
    """Check keyword extraction on first-page corpus PDFs."""

    _EXPECTED_KEYWORDS = {
        "0001.pdf": {"safety", "responsive", "pipelines"},
        "0004.pdf": {"procedure", "college", "controllers"},
        "0009.pdf": {"slaatje", "coupe", "frietjes"},
    }
    _MAX_KEYWORDS = 10

    def _test_against_file(self, pdf_file: pathlib.Path) -> bool:
        """Check the keyword limit and any expected terms for this PDF."""
        document = PDF.read(where_from=pdf_file)
        if document is None:
            return False

        keywords = Pipeline(
            [Source(), GetKeywordsByPagewiseTFIDF(self._MAX_KEYWORDS)]
        ).process(document.get_page(0))

        expected = self._EXPECTED_KEYWORDS.get(pdf_file.name, set())
        return len(keywords) <= self._MAX_KEYWORDS and expected.issubset(keywords)

    def test_against_corpus(self) -> None:
        """Run the keyword checks through the shared corpus runner."""
        super().test_against_corpus()
