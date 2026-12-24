import json
import pathlib

from borb.pdf import Event, PDF, Pipeline, Sink, Source
from borb.pdf.toolkit.source.event.text_event import TextEvent
from tests import corpus_test_case


class _CollectGlyphPositions(Sink):
    """Collect glyph positions from text events."""

    def __init__(self) -> None:
        """Initialize the position collection."""
        super().__init__()
        self._positions: list[tuple[float, float]] = []

    def get_output(self) -> list[tuple[float, float]]:
        """Return the collected positions."""
        return self._positions

    def process(self, event: Event) -> None:
        """Collect positions from a text event."""
        if isinstance(event, TextEvent):
            self._positions.extend(event.get_glyph_positions())


class TestCorpusTextEvents(corpus_test_case.CorpusTestCase):
    """Check extracted glyph positions against first-page corpus references."""

    _TOLERANCE = 10

    def _test_against_file(self, pdf_file: pathlib.Path) -> bool:
        """Return whether each reference glyph position has a nearby match."""
        document = PDF.read(where_from=pdf_file)
        if document is None:
            return False

        ops_file = pdf_file.parent.parent / "first-page-ops" / f"{pdf_file.stem}.json"
        glyphs = json.loads(ops_file.read_text(encoding="utf-8"))
        if any("cid" not in glyph for glyph in glyphs):
            raise ValueError("The corpus glyph references need to be regenerated.")
        reference = [(glyph["x"], glyph["y"]) for glyph in glyphs]
        actual: list[tuple[float, float]] = Pipeline(
            [Source(), _CollectGlyphPositions()]
        ).process(document.get_page(0))

        if not reference:
            return not actual

        return all(
            any(
                abs(actual_x - expected_x) <= self._TOLERANCE
                and abs(actual_y - expected_y) <= self._TOLERANCE
                for actual_x, actual_y in actual
            )
            for expected_x, expected_y in reference
        )

    def test_against_corpus(self) -> None:
        """Run the glyph position check through the shared corpus runner."""
        super().test_against_corpus()
