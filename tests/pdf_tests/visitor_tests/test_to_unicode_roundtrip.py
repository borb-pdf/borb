import pathlib
import tempfile
import unittest
import zlib

from borb.pdf import PDF, Document, Page
from borb.pdf.font.cmap import CMap
from borb.pdf.font.simple_font.type_1_font import Type1Font
from borb.pdf.primitives import name, stream


class TestToUnicodeRoundTrip(unittest.TestCase):
    """Check that fonts can share an indirect Unicode mapping across a rewrite."""

    def _assert_shared_cmap(self, document: Document) -> tuple[int, int]:
        """Check the font links, the xref target, and a decoded character."""
        fonts = document.get_page(0)["Resources"]["Font"]
        cmap = fonts["F1"]["ToUnicode"]
        self.assertIsInstance(cmap, CMap)
        self.assertIs(fonts["F2"]["ToUnicode"], cmap)
        refs = [ref for ref in document["XRef"] if ref.get_referenced_object() is cmap]
        self.assertEqual(len(refs), 1)
        self.assertEqual(cmap.get_character(0x41), "Ω")
        return refs[0].get_object_nr(), refs[0].get_generation_nr()

    def test_round_trip_preserves_shared_cmap(self) -> None:
        """Register one parsed CMap under the original indirect object number."""
        document = Document()
        page = Page()
        document.append_page(page)
        cmap = stream()
        cmap["Bytes"] = zlib.compress(
            b"/CIDInit /ProcSet findresource begin\n"
            b"12 dict begin\nbegincmap\n"
            b"/CIDSystemInfo << /Registry (Adobe) /Ordering (UCS) /Supplement 0 >> def\n"
            b"/CMapName /Shared-UCS def\n/CMapType 2 def\n"
            b"1 begincodespacerange\n<00> <FF>\nendcodespacerange\n"
            b"1 beginbfchar\n<41> <03A9>\nendbfchar\n"
            b"endcmap\nCMapName currentdict /CMap defineresource pop\nend\nend\n"
        )
        font_a = Type1Font()
        font_b = Type1Font()
        font_a["BaseFont"] = name("FixtureA")
        font_b["BaseFont"] = name("FixtureB")
        font_a["ToUnicode"] = cmap
        font_b["ToUnicode"] = cmap
        page["Resources"] = {name("Font"): {name("F1"): font_a, name("F2"): font_b}}

        with tempfile.TemporaryDirectory() as directory:
            original = pathlib.Path(directory) / "original.pdf"
            rewritten = pathlib.Path(directory) / "rewritten.pdf"
            PDF.write(what=document, where_to=original)
            loaded = PDF.read(where_from=original)
            assert loaded is not None
            ref = self._assert_shared_cmap(document=loaded)

            PDF.write(what=loaded, where_to=rewritten)
            reopened = PDF.read(where_from=rewritten)
            assert reopened is not None
            self.assertEqual(self._assert_shared_cmap(document=reopened), ref)
