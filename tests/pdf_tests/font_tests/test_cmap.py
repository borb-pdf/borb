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
                self.assertEqual(cmap._CMap__first_character_code(), 0x41)  # type: ignore[attr-defined]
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
                self.assertEqual(cmap._CMap__first_character_code(), 0x21)  # type: ignore[attr-defined]
                self.assertEqual(cmap._CMap__last_character_code(), 0x23)  # type: ignore[attr-defined]
                self.assertEqual(cmap.get_character(0x21), "\t")
                self.assertEqual(cmap.get_character(0x22), "\n")
                self.assertEqual(cmap.get_character(0x23), "\v")

    def test_bfchar_unicode_sequences(self) -> None:
        """Decode UTF-16BE destinations containing multiple code units."""
        cmap = CMap(
            {
                "DecodedBytes": b"3 beginbfchar\n"
                b"<01><006600660069>\n"
                b"<02><D83D DE00>\n"
                b"<03><0009 000d 0020 00a0>\n"
                b"endbfchar"
            }
        )
        self.assertEqual(cmap.get_character(1), "ffi")
        self.assertEqual(cmap.get_character(2), "\U0001f600")
        self.assertEqual(cmap.get_character(3), "\t\r \xa0")

    def test_bfrange_unicode_sequences(self) -> None:
        """Increment UTF-16BE bytes, including ligatures and surrogate pairs."""
        cmap = CMap(
            {
                "DecodedBytes": b"2 beginbfrange\n"
                b"<01><03><00660066>\n"
                b"<04><05><D83DDE00>\n"
                b"endbfrange"
            }
        )
        self.assertEqual(
            [cmap.get_character(code) for code in range(1, 6)],
            ["ff", "fg", "fh", "\U0001f600", "\U0001f601"],
        )

    def test_bfrange_array(self) -> None:
        """Read an explicit destination array spanning several lines."""
        cmap = CMap(
            {
                "DecodedBytes": b"1 beginbfrange\n"
                b"<01> <03> [<0041>\n"
                b"<00660069> % a ligature\n"
                b"<D83DDE00>]\n"
                b"endbfrange"
            }
        )
        self.assertEqual(
            [cmap.get_character(code) for code in range(1, 4)],
            ["A", "fi", "\U0001f600"],
        )

    def test_empty_cmap(self) -> None:
        """Handle a CMap without any Unicode mappings."""
        from borb.pdf.font.font import Font

        cmap = CMap(
            {"DecodedBytes": b"1 begincodespacerange\n<00><FF>\n" b"endcodespacerange"}
        )
        self.assertEqual(cmap.get_character_codes(), [])
        self.assertEqual(cmap.get_character(65), "\ufffd")
        font = Font()
        font["ToUnicode"] = cmap
        self.assertEqual(font.get_character(65), "\ufffd")

    def test_font_duplicate_unicode_mappings(self) -> None:
        """Preserve distinct source codes mapping to the same Unicode text."""
        from borb.pdf.font.font import Font

        font = Font()
        font["ToUnicode"] = CMap(
            {
                "DecodedBytes": b"3 beginbfchar\n"
                b"<01><0041>\n<03><0041>\n<05><0042>\nendbfchar"
            }
        )
        self.assertEqual(font.get_character(1), "A")
        self.assertEqual(font.get_character(3), "A")
        self.assertEqual(font.get_character(2), "\ufffd")
        self.assertEqual(font.get_character_code("A"), 1)
        self.assertEqual(font["ToUnicode"].get_character_codes(), [1, 3, 5])

    def test_mapping_blocks_whitespace(self) -> None:
        """Accept indentation, CR line endings, and inline mapping blocks."""
        cmap = CMap(
            {
                "DecodedBytes": b"1 begincodespacerange <00><FF> endcodespacerange\r"
                b"  2\tbeginbfchar <01><0041> <02>\r<0042> endbfchar\r"
                b"  1 beginbfrange <03><04><0043> endbfrange\r"
            }
        )
        self.assertEqual(
            [cmap.get_character(code) for code in range(1, 5)],
            ["A", "B", "C", "D"],
        )

    def test_true_type_cmap_unicode_sequences(self) -> None:
        """Write supplementary and multi-character glyph names as UTF-16BE."""
        try:
            from fontTools.ttLib import TTFont  # type: ignore[import-not-found,import-untyped]
        except ImportError:
            self.skipTest("fonttools is not installed.")

        from borb.pdf.font.simple_font.true_type.true_type_font import TrueTypeFont

        ttf = TTFont()
        ttf.setGlyphOrder([".notdef", "uni006600660069", "u1F600"])
        cmap = TrueTypeFont._TrueTypeFont__get_cmap_for_type_0_font(ttf)  # type: ignore[attr-defined]
        self.assertIsInstance(cmap, CMap)
        self.assertEqual(cmap.get_character(1), "ffi")
        self.assertEqual(cmap.get_character(2), "\U0001f600")
