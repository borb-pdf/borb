import unittest

from borb.pdf.color.hex_color import HexColor


class TestHexColor(unittest.TestCase):

    def test_parses_short_and_full_rgb(self) -> None:
        """Expand shorthand and accept either case with or without a prefix."""
        for code in ("#aB3", "aabb33", "#AABB33"):
            with self.subTest(code=code):
                color = HexColor(code)
                self.assertEqual(
                    (color.get_red(), color.get_green(), color.get_blue()),
                    (170, 187, 51),
                )

    def test_rejects_invalid_codes(self) -> None:
        """Reject invalid lengths and non-hexadecimal characters."""
        for code in ("#12", "#abcd", "12ZZ34"):
            with self.subTest(code=code), self.assertRaises(AssertionError):
                HexColor(code)
