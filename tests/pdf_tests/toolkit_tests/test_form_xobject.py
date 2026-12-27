"""Verify recursive Form XObject interpretation through the PDF pipeline."""

import typing
import zlib

from borb.pdf import Document, Event, Page, Pipeline, Sink, Source, X11Color
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.primitives import PDFType, name, stream
from borb.pdf.toolkit.sink.get_images import GetImages
from borb.pdf.toolkit.source.event.end_page_event import EndPageEvent
from borb.pdf.toolkit.source.event.image_event import ImageEvent
from borb.pdf.toolkit.source.event.shape_fill_event import ShapeFillEvent
from borb.pdf.toolkit.source.event.text_event import TextEvent
from borb.pdf.toolkit.source.operator.operator_Tj import OperatorTj
from borb.pdf.toolkit.source.operator.source import ResourceStackType
from tests.test_case import TestCase


class _CollectEvents(Sink):
    """Retain events in content-stream order."""

    def __init__(self) -> None:
        super().__init__()
        self.__events: typing.List[Event] = []

    def get_output(self) -> typing.List[Event]:
        return self.__events

    def process(self, event: Event) -> None:
        self.__events.append(event)


class TestFormXObject(TestCase):
    """Check form resources, transformations, and state isolation."""

    @staticmethod
    def _get_form(
        content: bytes,
        matrix: typing.Optional[list] = None,
        resources: typing.Optional[dict] = None,
    ) -> stream:
        form = stream(
            {
                "Type": name("XObject"),
                "Subtype": name("Form"),
                "BBox": [0, 0, 100, 100],
                "Bytes": zlib.compress(content),
            }
        )
        if matrix is not None:
            form["Matrix"] = matrix
        if resources is not None:
            form["Resources"] = resources
        return form

    @staticmethod
    def _get_image(rgb: bytes) -> stream:
        return stream(
            {
                "Type": name("XObject"),
                "Subtype": name("Image"),
                "Width": 1,
                "Height": 1,
                "BitsPerComponent": 8,
                "ColorSpace": name("DeviceRGB"),
                "Bytes": zlib.compress(rgb),
            }
        )

    @staticmethod
    def _get_page(content: bytes, resources: dict) -> Page:
        document = Document()
        page = Page()
        document.append_page(page)
        page["Contents"]["DecodedBytes"] = content
        page["Resources"] = resources
        return page

    def test_nested_forms_with_local_fonts_and_matrices(self) -> None:
        helvetica = Standard14Fonts.get("Helvetica")
        courier = Standard14Fonts.get("Courier")
        times = Standard14Fonts.get("Times-Roman")
        inner = self._get_form(
            b"BT /F1 10 Tf 2 3 Td (A) Tj ET",
            matrix=[1, 0, 0, 1, 5, 7],
            resources={"Font": {"F1": courier}},
        )
        outer = self._get_form(
            b"BT /F1 10 Tf 1 2 Td (B) Tj ET /Inner Do BT 0 0 Td (C) Tj ET",
            matrix=[1, 0, 0, 1, 10, 20],
            resources={"Font": {"F1": times}, "XObject": {"Inner": inner}},
        )
        page = self._get_page(
            b"2 0 0 3 100 200 cm /F1 12 Tf /Outer Do BT 0 0 Td (D) Tj ET",
            {"Font": {"F1": helvetica}, "XObject": {"Outer": outer}},
        )
        events = Pipeline([Source(), _CollectEvents()]).process(page)
        text = [event for event in events if isinstance(event, TextEvent)]
        self.assertEqual([event.get_text() for event in text], ["B", "A", "C", "D"])
        self.assertEqual(
            [event.get_glyph_positions()[0] for event in text],
            [(122, 266), (134, 290), (120, 260), (100, 200)],
        )
        self.assertIs(text[0].get_font(), times)
        self.assertIs(text[1].get_font(), courier)
        self.assertIs(text[2].get_font(), times)
        self.assertIs(text[3].get_font(), helvetica)
        self.assertTrue(all(event.get_page() is page for event in events))
        self.assertEqual(sum(isinstance(event, EndPageEvent) for event in events), 1)

    def test_repeated_form_and_existing_operator(self) -> None:
        class RecordingOperator(OperatorTj):
            def apply(
                self, operands: typing.List[PDFType], page: Page, source: Source
            ) -> None:
                assert isinstance(operands[0], str)
                observed.append(operands[0])
                super().apply(operands=operands, page=page, source=source)

        observed: typing.List[str] = []
        form = self._get_form(
            b"BT /F1 10 Tf (X) Tj ET",
            resources={"Font": {"F1": Standard14Fonts.get("Helvetica")}},
        )
        page = self._get_page(
            b"q 1 0 0 1 30 40 cm /Form Do Q q 1 0 0 1 70 80 cm /Form Do Q",
            {"XObject": {"Form": form}},
        )
        source = Source()
        source.operators = [
            RecordingOperator() if isinstance(operator, OperatorTj) else operator
            for operator in source.operators
        ]
        events = Pipeline([source, _CollectEvents()]).process(page)
        text = [event for event in events if isinstance(event, TextEvent)]
        self.assertEqual(observed, ["X", "X"])
        self.assertEqual(
            [event.get_glyph_positions()[0] for event in text], [(30, 40), (70, 80)]
        )
        self.assertEqual(source.graphics_state_stack, [])

    def test_missing_form_resources_inherit_page(self) -> None:
        font = Standard14Fonts.get("Helvetica")
        nested = self._get_form(b"BT /F1 10 Tf (X) Tj ET")
        outer = self._get_form(
            b"/Inner Do",
            resources={
                "Font": {"F1": Standard14Fonts.get("Courier")},
                "XObject": {"Inner": nested},
            },
        )
        page = self._get_page(
            b"/Outer Do", {"Font": {"F1": font}, "XObject": {"Outer": outer}}
        )
        events = Pipeline([Source(), _CollectEvents()]).process(page)
        self.assertIs(events[0].get_font(), font)

    def test_form_image_resources_are_retained_until_decoding(self) -> None:
        red = self._get_image(b"\xff\x00\x00")
        green = self._get_image(b"\x00\xff\x00")
        blue = self._get_image(b"\x00\x00\xff")
        inner = self._get_form(b"/I Do", resources={"XObject": {"I": blue}})
        outer = self._get_form(
            b"/I Do /Inner Do /I Do", resources={"XObject": {"I": red, "Inner": inner}}
        )
        page = self._get_page(
            b"/I Do /Outer Do /I Do", {"XObject": {"I": green, "Outer": outer}}
        )
        images = Pipeline([Source(), GetImages()]).process(page)[0]
        self.assertEqual(
            [image.getpixel((0, 0)) for image in images],
            [
                (0, 255, 0, 255),
                (255, 0, 0, 255),
                (0, 0, 255, 255),
                (255, 0, 0, 255),
                (0, 255, 0, 255),
            ],
        )
        self.assertIs(page["Resources"]["XObject"]["I"], green)

    def test_form_inline_image_uses_local_color_space(self) -> None:
        form = self._get_form(
            b"BI /W 1 /H 1 /BPC 8 /CS /Local ID \x7f EI",
            resources={"ColorSpace": {"Local": name("DeviceGray")}},
        )
        page = self._get_page(
            b"/Form Do",
            {"ColorSpace": {"Local": name("DeviceRGB")}, "XObject": {"Form": form}},
        )
        images = Pipeline([Source(), GetImages()]).process(page)[0]
        self.assertEqual(len(images), 1)
        self.assertEqual(images[0].getpixel((0, 0)), (127, 127, 127, 255))

    def test_form_graphics_state_restored(self) -> None:
        form = self._get_form(
            b"1 0 0 rg 9 w [3 4] 1 d /AbsoluteColorimetric ri q 0 0 10 5 re f",
            resources={},
        )
        page = self._get_page(
            b"0 0 1 rg 2 w [1 2] 0 d /RelativeColorimetric ri /Form Do 20 30 10 5 re f",
            {"XObject": {"Form": form}},
        )
        source = Source()
        events = Pipeline([source, _CollectEvents()]).process(page)
        fills = [event for event in events if isinstance(event, ShapeFillEvent)]
        self.assertEqual(len(fills), 2)
        self.assertEqual(fills[0].get_fill_color(), X11Color.RED)
        self.assertEqual(fills[1].get_fill_color(), X11Color.BLUE)
        self.assertEqual(source.line_width, 2)
        self.assertEqual(source.dash_array, [1, 2])
        self.assertEqual(source.dash_phase, 0)
        self.assertEqual(source.color_rendering_intent, "RelativeColorimetric")
        self.assertEqual(source.graphics_state_stack, [])

    def test_recursive_form_restores_caller_state(self) -> None:
        form = self._get_form(b"1 0 0 rg /Self Do")
        form["Resources"] = {"XObject": {"Self": form}}
        page = self._get_page(b"0 0 1 rg q /Form Do Q", {"XObject": {"Form": form}})
        source = Source()
        with self.assertRaisesRegex(ValueError, "recursive reference"):
            source.process(what=page)
        self.assertEqual(source.non_stroke_color, X11Color.BLUE)
        self.assertEqual(len(source.graphics_state_stack), 1)
        self.assertEqual(source.resource_stack, [])
        source.graphics_state_stack.clear()
        form["DecodedBytes"] = b"0 0 1 1 re f"
        page["Contents"]["DecodedBytes"] = b"/Form Do"
        events = Pipeline([source, _CollectEvents()]).process(page)
        self.assertEqual(
            len([event for event in events if isinstance(event, ShapeFillEvent)]), 1
        )

    def test_rotated_form_image_bounds(self) -> None:
        form = self._get_form(
            b"/I Do",
            matrix=[1, 1, -1, 1, 30, 40],
            resources={"XObject": {"I": self._get_image(b"\xff\x00\x00")}},
        )
        page = self._get_page(
            b"2 0 0 3 100 200 cm /Form Do", {"XObject": {"Form": form}}
        )
        events = Pipeline([Source(), _CollectEvents()]).process(page)
        image = next(event for event in events if isinstance(event, ImageEvent))
        self.assertEqual(
            (image.get_x(), image.get_y(), image.get_width(), image.get_height()),
            (158, 320, 4, 6),
        )

    def test_document_page_and_form_resource_stack(self) -> None:
        document = Document()
        pages = [Page(), Page()]
        forms = []
        for page in pages:
            document.append_page(page)
            form = self._get_form(
                b"BT /F1 10 Tf (X) Tj ET",
                resources={"Font": {"F1": Standard14Fonts.get("Helvetica")}},
            )
            forms.append(form)
            page["Resources"] = {"XObject": {"Form": form}}
            page["Contents"]["DecodedBytes"] = b"/Form Do"
        source = Source()
        initial_stack = source.resource_stack
        observed: typing.List[typing.Tuple[Event, list]] = []

        class RecordingSink(_CollectEvents):
            def process(self, event: Event) -> None:
                observed.append((event, list(source.resource_stack)))
                super().process(event)

        events = Pipeline([source, RecordingSink()]).process(document)
        self.assertEqual(len(events), 4)
        for i, page in enumerate(pages):
            text, text_stack = observed[2 * i]
            end, end_stack = observed[2 * i + 1]
            self.assertIsInstance(text, TextEvent)
            self.assertIsInstance(end, EndPageEvent)
            self.assertEqual(len(text_stack), 3)
            self.assertIs(text_stack[0], document)
            self.assertIs(text_stack[1], page)
            self.assertIs(text_stack[2], forms[i])
            self.assertEqual(len(end_stack), 2)
            self.assertIs(end_stack[0], document)
            self.assertIs(end_stack[1], page)
        self.assertIs(source.resource_stack, initial_stack)
        self.assertEqual(source.resource_stack, [])

    def test_bytes_with_explicit_resource_stack(self) -> None:
        document = Document()
        page = Page()
        document.append_page(page)
        page["Resources"] = {"Font": {"F1": Standard14Fonts.get("Helvetica")}}
        font = Standard14Fonts.get("Courier")
        form = self._get_form(b"", resources={"Font": {"F1": font}})
        source = Source()
        sink = _CollectEvents()
        source.set_next(sink)
        stack: ResourceStackType = [document, page, form]
        source.process(what=b"BT /F1 10 Tf (X) Tj ET", resource_stack=stack)
        events = sink.get_output()
        self.assertEqual(len(events), 1)
        self.assertIsInstance(events[0], TextEvent)
        event = events[0]
        assert isinstance(event, TextEvent)
        self.assertIs(event.get_font(), font)
        self.assertIs(event.get_page(), page)
        self.assertEqual(source.resource_stack, [])
        self.assertEqual(len(stack), 3)

    def test_explicit_empty_resources_do_not_inherit(self) -> None:
        page = Page()
        font = Standard14Fonts.get("Helvetica")
        page["Resources"] = {"Font": {"F1": font}}
        source = Source()
        source.resource_stack = [page, self._get_form(b"", resources={})]
        self.assertIsNone(
            source.get_resource(resource_name=name("F1"), resource_type="Font")
        )
        source.resource_stack = [page, self._get_form(b"")]
        self.assertIs(
            source.get_resource(resource_name=name("F1"), resource_type="Font"), font
        )

    def test_standalone_bytes(self) -> None:
        source = Source()
        source.process(what=b"1 0 0 1 10 20 cm")
        self.assertEqual(source.transformation_matrix[2], [10, 20, 1])
        self.assertEqual(source.resource_stack, [])
