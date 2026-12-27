from borb.pdf import SmartArt, X11Color, PageSize
from borb.pdf.document import Document
from borb.pdf.page import Page
from borb.pdf.page_layout.page_layout import PageLayout
from borb.pdf.page_layout.single_column_layout import SingleColumnLayout
from tests.test_case import TestCase


class TestHorizontalPieProcessColor(TestCase):

    def test_horizontal_pie_process_color_red(self) -> None:
        d: Document = Document()

        p: Page = Page(
            width_in_points=PageSize.A4_LANDSCAPE[0],
            height_in_points=PageSize.A4_LANDSCAPE[1],
        )
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            SmartArt.horizontal_pie_process(
                level_1_items=["Cherries", "Papaya", "Avocado"],
                level_2_items=[
                    ["Vitamin C", "Potassium"],
                    ["Vitamin C", "Vitamin A"],
                    ["Potassium", "Healthy Fats", "Fiber"],
                ],
                background_color=X11Color.RED,
                level_1_font_color=X11Color.BLACK,
                level_2_font_color=X11Color.DARK_GRAY,
            )
        )

        TestCase.write(what=d, where_to="test_horizontal_pie_process_color_red.pdf")

    def test_horizontal_pie_process_color_orange(self) -> None:
        d: Document = Document()

        p: Page = Page(
            width_in_points=PageSize.A4_LANDSCAPE[0],
            height_in_points=PageSize.A4_LANDSCAPE[1],
        )
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            SmartArt.horizontal_pie_process(
                level_1_items=["Cherries", "Papaya", "Avocado"],
                level_2_items=[
                    ["Vitamin C", "Potassium"],
                    ["Vitamin C", "Vitamin A"],
                    ["Potassium", "Healthy Fats", "Fiber"],
                ],
                background_color=X11Color.ORANGE,
                level_1_font_color=X11Color.BLACK,
                level_2_font_color=X11Color.DARK_GRAY,
            )
        )

        TestCase.write(what=d, where_to="test_horizontal_pie_process_color_orange.pdf")

    def test_horizontal_pie_process_color_yellow(self) -> None:
        d: Document = Document()

        p: Page = Page(
            width_in_points=PageSize.A4_LANDSCAPE[0],
            height_in_points=PageSize.A4_LANDSCAPE[1],
        )
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            SmartArt.horizontal_pie_process(
                level_1_items=["Cherries", "Papaya", "Avocado"],
                level_2_items=[
                    ["Vitamin C", "Potassium"],
                    ["Vitamin C", "Vitamin A"],
                    ["Potassium", "Healthy Fats", "Fiber"],
                ],
                background_color=X11Color.YELLOW_MUNSELL,
                level_1_font_color=X11Color.BLACK,
                level_2_font_color=X11Color.DARK_GRAY,
            )
        )

        TestCase.write(what=d, where_to="test_horizontal_pie_process_color_yellow.pdf")

    def test_horizontal_pie_process_color_green(self) -> None:
        d: Document = Document()

        p: Page = Page(
            width_in_points=PageSize.A4_LANDSCAPE[0],
            height_in_points=PageSize.A4_LANDSCAPE[1],
        )
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            SmartArt.horizontal_pie_process(
                level_1_items=["Cherries", "Papaya", "Avocado"],
                level_2_items=[
                    ["Vitamin C", "Potassium"],
                    ["Vitamin C", "Vitamin A"],
                    ["Potassium", "Healthy Fats", "Fiber"],
                ],
                background_color=X11Color.GREEN_YELLOW,
                level_1_font_color=X11Color.BLACK,
                level_2_font_color=X11Color.DARK_GRAY,
            )
        )

        TestCase.write(what=d, where_to="test_horizontal_pie_process_color_green.pdf")

    def test_horizontal_pie_process_color_blue(self) -> None:
        d: Document = Document()

        p: Page = Page(
            width_in_points=PageSize.A4_LANDSCAPE[0],
            height_in_points=PageSize.A4_LANDSCAPE[1],
        )
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            SmartArt.horizontal_pie_process(
                level_1_items=["Cherries", "Papaya", "Avocado"],
                level_2_items=[
                    ["Vitamin C", "Potassium"],
                    ["Vitamin C", "Vitamin A"],
                    ["Potassium", "Healthy Fats", "Fiber"],
                ],
                background_color=X11Color.BLUE,
                level_1_font_color=X11Color.WHITE,
                level_2_font_color=X11Color.WHITE,
            )
        )

        TestCase.write(what=d, where_to="test_horizontal_pie_process_color_blue.pdf")

    def test_horizontal_pie_process_color_indigo(self) -> None:
        d: Document = Document()

        p: Page = Page(
            width_in_points=PageSize.A4_LANDSCAPE[0],
            height_in_points=PageSize.A4_LANDSCAPE[1],
        )
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            SmartArt.horizontal_pie_process(
                level_1_items=["Cherries", "Papaya", "Avocado"],
                level_2_items=[
                    ["Vitamin C", "Potassium"],
                    ["Vitamin C", "Vitamin A"],
                    ["Potassium", "Healthy Fats", "Fiber"],
                ],
                background_color=X11Color.INDIGO,
                level_1_font_color=X11Color.WHITE,
                level_2_font_color=X11Color.WHITE,
            )
        )

        TestCase.write(what=d, where_to="test_horizontal_pie_process_color_indigo.pdf")

    def test_horizontal_pie_process_color_violet(self) -> None:
        d: Document = Document()

        p: Page = Page(
            width_in_points=PageSize.A4_LANDSCAPE[0],
            height_in_points=PageSize.A4_LANDSCAPE[1],
        )
        d.append_page(p)

        l: PageLayout = SingleColumnLayout(p)
        l.append_layout_element(
            SmartArt.horizontal_pie_process(
                level_1_items=["Cherries", "Papaya", "Avocado"],
                level_2_items=[
                    ["Vitamin C", "Potassium"],
                    ["Vitamin C", "Vitamin A"],
                    ["Potassium", "Healthy Fats", "Fiber"],
                ],
                background_color=X11Color.VIOLET,
                level_1_font_color=X11Color.WHITE,
                level_2_font_color=X11Color.WHITE,
            )
        )

        TestCase.write(what=d, where_to="test_horizontal_pie_process_color_violet.pdf")
