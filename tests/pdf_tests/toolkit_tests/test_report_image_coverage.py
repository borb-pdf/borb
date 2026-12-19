import pathlib

from borb.pdf import PDF
from borb.pdf.toolkit.event import Event
from borb.pdf.toolkit.pipeline import Pipeline
from borb.pdf.toolkit.sink.get_images import GetImages
from borb.pdf.toolkit.sink.sink import Sink
from borb.pdf.toolkit.source.event.image_event import ImageEvent
from borb.pdf.toolkit.source.operator.source import Source
from tests import corpus_test_case


class _CountImageEvents(Sink):
    """Count image events without decoding them."""

    def __init__(self) -> None:
        """Initialize the image count."""
        super().__init__()
        self.count = 0

    def process(self, event: Event) -> None:
        """Count an image event and ignore other events."""
        if isinstance(event, ImageEvent):
            self.count += 1


class TestReportImageCoverage(corpus_test_case.CorpusTestCase):
    """Check that the images on each corpus page can be decoded."""

    def _test_against_file(self, pdf_file: pathlib.Path) -> bool:
        """Return whether every image event yields a decoded image."""
        document = PDF.read(where_from=pdf_file)
        if document is None:
            return False

        page = document.get_page(0)
        counter = _CountImageEvents()
        Pipeline([Source(), counter]).process(page)

        if counter.count == 0:
            return True

        images = Pipeline([Source(), GetImages()]).process(page)
        return len(images.get(0, [])) == counter.count

    def test_against_corpus(self) -> None:
        """Run the image decode check through the shared corpus runner."""
        super().test_against_corpus()
