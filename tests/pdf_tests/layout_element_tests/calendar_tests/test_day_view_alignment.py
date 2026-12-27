import datetime

from borb.pdf import HexColor
from borb.pdf.document import Document
from borb.pdf.layout_element.calendar.day_view import DayView
from borb.pdf.layout_element.layout_element import LayoutElement
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestDayViewAlignment(TestCase):

    @staticmethod
    def get_day_view(
        h: LayoutElement.HorizontalAlignment, v: LayoutElement.VerticalAlignment
    ) -> DayView:
        return (
            DayView(
                font_size=8,
                lane_width=100,
                vertical_alignment=v,
                horizontal_alignment=h,
            )
            .push_event(
                color=HexColor("FFB703"),
                from_hour=datetime.datetime(year=2025, month=10, day=2, hour=9),
                until_hour=datetime.datetime(
                    year=2025, month=10, day=2, hour=9, minute=30
                ),
                title="Lorem",
                description="ipsum dolor sit amet, consectetur adipiscing elit",
            )
            .push_event(
                color=HexColor("219EBC"),
                from_hour=datetime.datetime(year=2025, month=10, day=2, hour=10),
                until_hour=datetime.datetime(year=2025, month=10, day=2, hour=12),
                title="Ipsum",
                description="Dolor sit amet, consectetur adipiscing elit",
            )
            .push_event(
                from_hour=datetime.datetime(year=2025, month=10, day=2, hour=9),
                until_hour=datetime.datetime(year=2025, month=10, day=2, hour=10),
                title="Sit",
                description="Amet, consectetur adipiscing elit",
            )
        )

    def test_day_view_alignment_left_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        TestDayViewAlignment.get_day_view(
            h=LayoutElement.HorizontalAlignment.LEFT,
            v=LayoutElement.VerticalAlignment.TOP,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(
            what=d,
            where_to=f"test_day_view_alignment_left_top.pdf",
        )

    def test_day_view_alignment_left_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        TestDayViewAlignment.get_day_view(
            h=LayoutElement.HorizontalAlignment.LEFT,
            v=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(
            what=d,
            where_to=f"test_day_view_alignment_left_middle.pdf",
        )

    def test_day_view_alignment_left_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        TestDayViewAlignment.get_day_view(
            h=LayoutElement.HorizontalAlignment.LEFT,
            v=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(
            what=d,
            where_to=f"test_day_view_alignment_left_bottom.pdf",
        )

    def test_day_view_alignment_middle_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        TestDayViewAlignment.get_day_view(
            h=LayoutElement.HorizontalAlignment.MIDDLE,
            v=LayoutElement.VerticalAlignment.TOP,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(
            what=d,
            where_to=f"test_day_view_alignment_middle_top.pdf",
        )

    def test_day_view_alignment_middle_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        TestDayViewAlignment.get_day_view(
            h=LayoutElement.HorizontalAlignment.MIDDLE,
            v=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(
            what=d,
            where_to=f"test_day_view_alignment_middle_middle.pdf",
        )

    def test_day_view_alignment_middle_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        TestDayViewAlignment.get_day_view(
            h=LayoutElement.HorizontalAlignment.MIDDLE,
            v=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(
            what=d,
            where_to=f"test_day_view_alignment_middle_bottom.pdf",
        )

    def test_day_view_alignment_right_top(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        TestDayViewAlignment.get_day_view(
            h=LayoutElement.HorizontalAlignment.RIGHT,
            v=LayoutElement.VerticalAlignment.TOP,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(
            what=d,
            where_to=f"test_day_view_alignment_right_top.pdf",
        )

    def test_day_view_alignment_right_middle(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        TestDayViewAlignment.get_day_view(
            h=LayoutElement.HorizontalAlignment.RIGHT,
            v=LayoutElement.VerticalAlignment.MIDDLE,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(
            what=d,
            where_to=f"test_day_view_alignment_right_middle.pdf",
        )

    def test_day_view_alignment_right_bottom(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        TestDayViewAlignment.get_day_view(
            h=LayoutElement.HorizontalAlignment.RIGHT,
            v=LayoutElement.VerticalAlignment.BOTTOM,
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(
            what=d,
            where_to=f"test_day_view_alignment_right_bottom.pdf",
        )
