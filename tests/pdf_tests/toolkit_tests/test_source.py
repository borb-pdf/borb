import unittest

from borb.pdf import Page, Source


class TestSource(unittest.TestCase):
    """Check content-stream operator dispatch at the end of the stream."""

    def test_multi_character_operator_at_eof(self) -> None:
        """Apply a complete multi-character operator without trailing whitespace."""
        page = Page()
        page["Contents"]["DecodedBytes"] = b"1 0 0 1 10 20 cm"
        source = Source()
        source.process_page(page=page)
        self.assertEqual(source.transformation_matrix[2], [10, 20, 1])

    def test_single_character_operator_at_eof(self) -> None:
        """Restore graphics state when Q is the final content-stream byte."""
        page = Page()
        page["Contents"]["DecodedBytes"] = b"q Q"
        source = Source()
        source.process_page(page=page)
        self.assertEqual(source.graphics_state_stack, [])
