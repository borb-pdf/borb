import unittest
import zlib

from borb.pdf.font.cmap import CMap


class TestCMap(unittest.TestCase):
    """Check character mappings with and without whitespace between hex strings."""

    def test_bfchar_whitespace(self) -> None:
        """Read individual mappings using adjacent, spaced, or tab-separated tokens."""
        for separator in (b"", b" ", b"\t"):
            with self.subTest(separator=separator):
                cmap = CMap(
                    {
                        "Bytes": zlib.compress(
                            b"1 begincodespacerange\n<00> <FF>\nendcodespacerange\n"
                            b"1 beginbfchar\n"
                            + separator.join((b"<41>", b"<03A9>"))
                            + b"\nendbfchar\n"
                        )
                    }
                )
                self.assertEqual(cmap.first_character_code(), 0x41)
                self.assertEqual(cmap.get_character(0x41), "Ω")

    def test_bfrange_whitespace(self) -> None:
        """Read contiguous mappings, including compact code-space declarations."""
        for separator in (b"", b" ", b"\t"):
            with self.subTest(separator=separator):
                cmap = CMap(
                    {
                        "Bytes": zlib.compress(
                            b"1 begincodespacerange "
                            + separator.join((b"<00>", b"<FF>"))
                            + b" endcodespacerange\n1 beginbfrange\n"
                            + separator.join((b"<21>", b"<23>", b"<0009>"))
                            + b"\nendbfrange\n"
                        )
                    }
                )
                self.assertEqual(cmap.first_character_code(), 0x21)
                self.assertEqual(cmap.last_character_code(), 0x23)
                self.assertEqual(cmap.get_character(0x21), "\t")
                self.assertEqual(cmap.get_character(0x22), "\n")
                self.assertEqual(cmap.get_character(0x23), "\v")
