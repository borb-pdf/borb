from borb.pdf.color.x11_color import X11Color
from tests.test_case import TestCase


class TestColorConversion(TestCase):

    def test_color_conversion(self) -> None:
        c0 = X11Color.YELLOW_MUNSELL

        # --> RGB
        c1 = c0.to_rgb_color()

        # --> HSV
        c2 = c1.to_hsv_color()

        # --> RGB
        c3 = c2.to_rgb_color()

        print(f"{c0.to_hex_str()} --> {c3.to_hex_str()}")
