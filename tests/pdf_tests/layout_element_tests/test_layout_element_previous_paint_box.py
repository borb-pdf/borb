import typing

from PIL import Image as PILImage

from borb.pdf.document import Document
from borb.pdf.layout_element.image.image import Image
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.layout_element.shape.shape import Shape
from borb.pdf.layout_element.space.space import Space
from borb.pdf.layout_element.table.table import Table
from borb.pdf.layout_element.text.chunk_with_url import ChunkWithURL
from borb.pdf.layout_element.text.heterogeneous_paragraph import HeterogeneousParagraph
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestLayoutElementPreviousPaintBox(TestCase):

    def test_image_records_aligned_paint_box(self) -> None:
        p = Page()
        image = Image(
            bytes_path_pil_image_or_url=PILImage.new("RGB", (10, 5), (10, 50, 80)),
            size=(40, 20),
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.MIDDLE,
        )
        self.assertIsNone(image.get_previous_paint_box())
        image.paint(available_space=(10, 20, 100, 80), page=p)
        self.assertEqual(image.get_previous_paint_box(), (70, 50, 40, 20))

    def test_paint_records_a_box_through_the_setter(self) -> None:
        class Example(LayoutElement):
            def paint(
                self, available_space: typing.Tuple[int, int, int, int], page: Page
            ) -> None:
                if available_space[2] == 0:
                    self._set_previous_paint_box(None)
                    return
                self._set_previous_paint_box(
                    (available_space[0] + 1, available_space[1] + 2, 3, 4)
                )

        p = Page()
        element = Example()
        self.assertIsNone(element.get_previous_paint_box())
        element.paint(available_space=(10, 20, 100, 100), page=p)
        self.assertEqual(element.get_previous_paint_box(), (11, 22, 3, 4))
        element.get_size((200, 200))
        self.assertEqual(element.get_previous_paint_box(), (11, 22, 3, 4))
        element.paint(available_space=(30, 40, 100, 100), page=p)
        self.assertEqual(element.get_previous_paint_box(), (31, 42, 3, 4))
        element.paint(available_space=(0, 0, 0, 0), page=p)
        self.assertIsNone(element.get_previous_paint_box())

    def test_space_records_alignment_without_drawing(self) -> None:
        p = Page()
        space = Space(
            size=(20, 30),
            horizontal_alignment=LayoutElement.HorizontalAlignment.RIGHT,
            vertical_alignment=LayoutElement.VerticalAlignment.TOP,
        )
        self.assertIsNone(space.get_previous_paint_box())
        space.paint(available_space=(10, 20, 100, 80), page=p)
        self.assertEqual(space.get_previous_paint_box(), (90, 70, 20, 30))
        self.assertEqual(p["Contents"]["Bytes"], b"")

    def test_empty_shape_does_not_record_a_box(self) -> None:
        p = Page()
        shape = Shape(coordinates=[])
        shape.paint(available_space=(10, 20, 100, 100), page=p)
        self.assertIsNone(shape.get_previous_paint_box())

    def test_table_cell_records_its_child_bounds_with_padding(self) -> None:
        p = Page()
        space = Space(size=(20, 30))
        cell = Table.TableCell(
            space, padding_bottom=4, padding_left=3, padding_right=5, padding_top=4
        )
        cell.paint(available_space=(10, 20, 100, 100), page=p)
        child_box = space.get_previous_paint_box()
        assert child_box is not None
        self.assertEqual(
            cell.get_previous_paint_box(),
            (child_box[0] - 3, child_box[1] - 4, child_box[2] + 8, child_box[3] + 8),
        )

    def test_wrapped_link_records_union_on_each_paint(self) -> None:
        link = ChunkWithURL(
            "Some text that wraps over several lines", "https://example.com"
        )
        paragraph = HeterogeneousParagraph(chunks=[link])
        for x in (10, 70):
            p = Page()
            Document().append_page(p)
            paragraph.paint(available_space=(x, 20, 100, 500), page=p)
            rectangles = [a["Rect"] for a in p["Annots"]]
            self.assertGreater(len(rectangles), 1)
            min_x = min(r[0] for r in rectangles)
            min_y = min(r[1] for r in rectangles)
            max_x = max(r[2] for r in rectangles)
            max_y = max(r[3] for r in rectangles)
            self.assertEqual(
                link.get_previous_paint_box(),
                (min_x, min_y, max_x - min_x, max_y - min_y),
            )
