"""Test glyph origins produced by the text-showing operators."""

import typing
import unittest

from borb.pdf import Event, Page, Pipeline, Sink, Source, Standard14Fonts
from borb.pdf.font.cmap import CMap
from borb.pdf.font.composite_font.cid_type_0_font import CIDType0Font
from borb.pdf.font.composite_font.composite_font import CompositeFont
from borb.pdf.font.font import Font
from borb.pdf.font.simple_font.type_3_font import Type3Font
from borb.pdf.primitives import name
from borb.pdf.toolkit.source.event.text_event import TextEvent


class _CollectText(Sink):
    """Collect text events without changing their positions."""

    def __init__(self) -> None:
        """Initialize the collection."""
        super().__init__()
        self.__events: typing.List[TextEvent] = []

    def get_output(self) -> typing.List[TextEvent]:
        """Return the collected text events."""
        return self.__events

    def process(self, event: Event) -> None:
        """Record a text event."""
        if isinstance(event, TextEvent):
            self.__events.append(event)


class TestTextPositions(unittest.TestCase):
    """Check page-space glyph origins and text-space advancement."""

    @staticmethod
    def __get_events(
        content: bytes, font: typing.Optional[Font] = None
    ) -> typing.List[TextEvent]:
        page = Page()
        page["Resources"]["Font"] = {
            name("F1"): font if font is not None else Standard14Fonts.get("Helvetica")
        }
        page["Contents"]["DecodedBytes"] = content
        return Pipeline([Source(), _CollectText()]).process(page)

    def test_character_and_word_spacing(self) -> None:
        """Apply character and word spacing in unscaled text units."""
        events = self.__get_events(
            b"BT /F1 20 Tf 2 Tc 3 Tw 1 0 0 1 100 200 Tm (A A) Tj (B) Tj ET"
        )
        self.assertEqual(events[0].get_text(), "A A")
        for actual, expected in zip(
            events[0].get_glyph_positions(), [(100, 200), (115.34, 200), (125.9, 200)]
        ):
            self.assertAlmostEqual(actual[0], expected[0])
            self.assertAlmostEqual(actual[1], expected[1])
        self.assertAlmostEqual(events[1].get_x(), 141.24)
        self.assertAlmostEqual(events[0].get_height(), 20)

    def test_composite_font_widths(self) -> None:
        """Use CID width lists, ranges and default metrics for Identity-H."""
        font = CompositeFont()
        font[name("Encoding")] = name("Identity-H")
        font[name("ToUnicode")] = CMap(
            {
                name("DecodedBytes"): b"begincmap\n3 beginbfchar\n"
                b"<0003> <0041>\n<0066> <0056>\n<0007> <0042>\n"
                b"endbfchar\nendcmap\n"
            }
        )
        descendant = CIDType0Font()
        descendant[name("W")] = [3, [600], 102, 102, 800]
        descendant[name("DW")] = 1000
        font[name("DescendantFonts")] = [descendant]
        events = self.__get_events(
            b"BT /F1 10 Tf 1 0 0 1 100 200 Tm <000300660007> Tj ET", font
        )
        self.assertEqual(events[0].get_text(), "AVB")
        self.assertEqual(
            events[0].get_glyph_positions(), [(100, 200), (106, 200), (114, 200)]
        )
        self.assertAlmostEqual(events[0].get_width(), 24)

    def test_graphics_state_restores_text_parameters(self) -> None:
        """Restore font size and horizontal scaling after Q."""
        events = self.__get_events(
            b"BT /F1 20 Tf ET q BT /F1 10 Tf 50 Tz ET Q "
            b"BT 1 0 0 1 100 200 Tm (AB) Tj ET"
        )
        self.assertAlmostEqual(events[0].get_glyph_positions()[1][0], 113.34)

    def test_leading(self) -> None:
        """Move successive text lines using TL and TD."""
        events = self.__get_events(
            b"BT /F1 20 Tf 1 0 0 1 100 200 Tm 24 TL "
            b"(A) Tj T* (B) Tj 0 -18 TD (C) Tj T* (D) Tj ET"
        )
        self.assertEqual(
            [event.get_glyph_positions()[0] for event in events],
            [(100, 200), (100, 176), (100, 158), (100, 140)],
        )

    def test_ligature_positions(self) -> None:
        """Keep all characters of a ligature at the same encoded glyph origin."""
        font = CompositeFont()
        font[name("Encoding")] = name("Identity-H")
        font[name("ToUnicode")] = CMap(
            {
                name("DecodedBytes"): b"2 beginbfrange\n"
                b"<0001><0001><006600660069>\n"
                b"<0002><0002><0041>\nendbfrange"
            }
        )
        descendant = CIDType0Font()
        descendant[name("W")] = [1, [600, 800]]
        font[name("DescendantFonts")] = [descendant]

        events = self.__get_events(
            b"BT /F1 10 Tf 1 0 0 1 100 200 Tm <00010002> Tj ET", font
        )
        self.assertEqual(events[0].get_text(), "ffiA")
        self.assertEqual(
            events[0].get_glyph_positions(),
            [(100, 200), (100, 200), (100, 200), (106, 200)],
        )
        self.assertAlmostEqual(events[0].get_width(), 14)

    def test_scaled_ctm(self) -> None:
        """Do not transform the text advance twice under a scaled CTM."""
        events = self.__get_events(
            b"q .5 0 0 .5 0 0 cm BT /F1 20 Tf 1 0 0 1 100 200 Tm " b"(A) Tj (B) Tj ET Q"
        )
        self.assertAlmostEqual(events[0].get_x(), 50)
        self.assertAlmostEqual(events[1].get_x(), 56.67)
        self.assertAlmostEqual(events[0].get_height(), 10)

    def test_text_adjustment(self) -> None:
        """Subtract positive TJ adjustments in text space."""
        events = self.__get_events(
            b"BT /F1 20 Tf 2 0 0 2 100 200 Tm [(A) 500 (B)] TJ ET"
        )
        self.assertAlmostEqual(events[0].get_x(), 100)
        self.assertAlmostEqual(events[1].get_x(), 106.68)

    def test_text_rotation_and_rise(self) -> None:
        """Transform the glyph origins using the full text matrix and rise."""
        events = self.__get_events(b"BT /F1 20 Tf 3 Ts 0 1 -1 0 100 200 Tm (AB) Tj ET")
        positions = events[0].get_glyph_positions()
        self.assertAlmostEqual(positions[0][0], 97)
        self.assertAlmostEqual(positions[0][1], 200)
        self.assertAlmostEqual(positions[1][0], 97)
        self.assertAlmostEqual(positions[1][1], 213.34)

    def test_text_scaling(self) -> None:
        """Apply horizontal scaling to glyph widths and advances."""
        events = self.__get_events(b"BT /F1 20 Tf 50 Tz 1 0 0 1 100 200 Tm (AB) Tj ET")
        positions = events[0].get_glyph_positions()
        self.assertAlmostEqual(positions[0][0], 100)
        self.assertAlmostEqual(positions[1][0], 106.67)
        self.assertAlmostEqual(events[0].get_width(), 13.34)
        self.assertAlmostEqual(events[0].get_height(), 20)

    def test_type_3_font_advances(self) -> None:
        """Use Type 3 font-space widths and only the horizontal matrix component."""
        font = Type3Font()
        font.update(
            {
                "FontMatrix": [0.002, 0.001, 0, 0.003, 0, 0],
                "FirstChar": 65,
                "LastChar": 66,
                "Widths": [400, 500],
                "Encoding": {"Differences": [65, name("A"), name("B")]},
            }
        )
        events = self.__get_events(
            b"BT /F1 10 Tf 50 Tz 2 Tc 1 0 0 1 100 200 Tm (AB) Tj (A) Tj ET", font
        )
        self.assertEqual(events[0].get_text(), "AB")
        self.assertEqual(events[0].get_glyph_positions(), [(100, 200), (105, 200)])
        self.assertEqual(events[1].get_glyph_positions(), [(111, 200)])
        self.assertAlmostEqual(events[0].get_width(), 10)
