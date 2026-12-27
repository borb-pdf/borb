"""Verify Type 3 font dictionaries without executing glyph descriptions."""

from borb.pdf import Document, Page, PDF, Type3Font
from borb.pdf.font.cmap import CMap
from borb.pdf.primitives import name, stream
from borb.pdf.visitor.read.compression.decode_stream import decode_stream
from tests.test_case import TestCase


class TestType3Font(TestCase):
    """Check encoding, font matrices, glyph metrics and PDF round-tripping."""

    @staticmethod
    def _get_font_dictionary() -> dict:
        return {
            "Type": name("Font"),
            "Subtype": name("Type3"),
            "FontMatrix": [0.002, 0.001, 0, 0.003, 0, 0],
            "FontBBox": [0, 0, 500, 700],
            "FirstChar": 65,
            "LastChar": 66,
            "Widths": [400, 500],
            "Encoding": {
                "Type": name("Encoding"),
                "Differences": [65, name("A"), name("B")],
            },
            "CharProcs": {
                "A": stream({"DecodedBytes": b"400 0 d0 0 0 200 300 re f\n"}),
                "B": stream({"DecodedBytes": b"500 0 d0 0 0 300 300 re f\n"}),
            },
        }

    def test_type_3_font_metrics(self) -> None:
        font = Type3Font()
        font.update(self._get_font_dictionary())

        self.assertEqual(font.get_character(65), "A")
        self.assertEqual(font.get_character_code("B"), 66)
        self.assertAlmostEqual(font.get_glyph_width(65), 800)
        self.assertAlmostEqual(font.get_glyph_width(66), 1000)
        self.assertEqual(font.get_width("AB", font_size=10), 18)

        # Missing Type 3 glyphs have zero advance, even with MissingWidth.
        font["FontDescriptor"] = {"MissingWidth": 1500}
        self.assertEqual(font.get_glyph_width(64), 0)
        self.assertEqual(font.get_glyph_width(67), 0)
        self.assertEqual(font.get_width("", font_size=10), 0)

    def test_type_3_glyph_stream_encoding(self) -> None:
        font = Type3Font()
        font.update(self._get_font_dictionary())
        font["Encoding"] = {
            "BaseEncoding": name("WinAnsiEncoding"),
            "Differences": [65, name("custom")],
        }
        font["CharProcs"]["custom"] = stream({"DecodedBytes": b"400 0 d0\n"})

        # A custom CharProcs name is not necessarily a Unicode character.
        self.assertEqual(font.get_character(65), "\ufffd")
        self.assertIs(
            font._Type3Font__get_glyph_stream(65), font["CharProcs"]["custom"]  # type: ignore[attr-defined]
        )
        self.assertIs(
            font._Type3Font__get_glyph_stream(66), font["CharProcs"]["B"]  # type: ignore[attr-defined]
        )
        self.assertIsNone(font._Type3Font__get_glyph_stream(67))  # type: ignore[attr-defined]

    def test_type_3_roundtrip(self) -> None:
        document = Document()
        page = Page()
        document.append_page(page)

        # Write a raw PDF dictionary so the reader has to classify the font.
        font = self._get_font_dictionary()
        font["BaseFont"] = name("Courier")
        font["ToUnicode"] = stream(
            {
                "DecodedBytes": b"begincmap\n2 beginbfchar\n"
                b"<41> <00660069>\n<42> <0056>\nendbfchar\nendcmap\n",
            }
        )
        page["Resources"]["Font"] = {name("F1"): font}
        page["Contents"]["DecodedBytes"] = b"BT /F1 10 Tf 100 200 Td (AB) Tj ET"
        path = self.get_assets_dir() / "test_type_3_roundtrip.pdf"
        PDF.write(what=document, where_to=path)
        reopened = self.read(path.name)
        assert reopened is not None

        parsed = reopened.get_page(0)["Resources"]["Font"]["F1"]
        self.assertIsInstance(parsed, Type3Font)
        self.assertIsInstance(parsed["ToUnicode"], CMap)
        self.assertEqual(parsed.get_character(65), "fi")
        self.assertEqual(parsed.get_character(66), "V")
        self.assertAlmostEqual(parsed.get_glyph_width(65), 800)
        glyph = parsed._Type3Font__get_glyph_stream(65)  # type: ignore[attr-defined]
        assert glyph is not None
        self.assertEqual(
            decode_stream(glyph)["DecodedBytes"], b"400 0 d0 0 0 200 300 re f\n"
        )

        # A second serialization must preserve the original glyph program.
        second_path = self.get_assets_dir() / "test_type_3_roundtrip_02.pdf"
        PDF.write(what=reopened, where_to=second_path)
        written = self.read(second_path.name)
        assert written is not None
        font_02 = written.get_page(0)["Resources"]["Font"]["F1"]
        self.assertIsInstance(font_02, Type3Font)
        self.assertEqual(font_02.get_character(65), "fi")
        glyph_02 = font_02._Type3Font__get_glyph_stream(65)  # type: ignore[attr-defined]
        assert glyph_02 is not None
        self.assertEqual(
            decode_stream(glyph_02)["DecodedBytes"],
            decode_stream(glyph)["DecodedBytes"],
        )
