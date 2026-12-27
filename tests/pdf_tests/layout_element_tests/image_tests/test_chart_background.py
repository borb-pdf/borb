import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.document import Document
from borb.pdf.layout_element.image.chart import Chart
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestChartBackground(TestCase):

    #
    # PRIVATE
    #

    @staticmethod
    def __create_chart_figure() -> typing.Any:
        """Return a fresh sine chart for the layout tests."""
        from matplotlib.figure import Figure  # type: ignore[import-not-found]
        from matplotlib.backends.backend_agg import FigureCanvasAgg  # type: ignore[import-not-found]
        import math

        figure = Figure()
        FigureCanvasAgg(figure)
        axes = figure.add_subplot()
        x = list(range(0, 360, 5))
        y = [math.sin(math.radians(value)) * 10 for value in x]
        axes.plot(x, y, marker="o", linestyle="-", color="b")
        axes.set_xlabel("X-axis")
        axes.set_ylabel("Y-axis")
        axes.set_title("Simple Plot of y = sin(x) * 10")
        return figure

    #
    # PUBLIC
    #

    def test_chart_background(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        Chart(
            matplotlib_plt=TestChartBackground.__create_chart_figure(),
            background_color=X11Color.YELLOW_MUNSELL,
            padding_top=10,
            padding_left=10,
            padding_right=10,
            padding_bottom=10,
            size=(80, 80),
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to="test_chart_background.pdf")
