"""Test the pixel comparison used by visual regression tests."""

import os
from unittest.mock import patch

from PIL import Image  # type: ignore[import-not-found]

from tests.test_case import TestCase
from tests.visual_assert import VisualAssert


class TestVisualAssert(TestCase):
    """Verify that the comparison measures the entire image consistently."""

    def test_cpu_count_does_not_change_result(self) -> None:
        """Accept the same small difference on machines with different CPU counts."""
        reference = TestCase.get_assets_dir() / "test_visual_assert_cpu_reference.png"
        actual = TestCase.get_assets_dir() / "test_visual_assert_cpu_actual.png"
        Image.new("RGB", (248, 351), (255, 255, 255)).save(reference)
        Image.new("RGB", (248, 351), (253, 253, 253)).save(actual)

        for cpu_count in (1, 2, 7, 16):
            with self.subTest(cpu_count=cpu_count):
                with patch.object(os, "cpu_count", return_value=cpu_count):
                    self.assertAlmostEqual(
                        VisualAssert.assert_equals(reference, actual),
                        4 / 255**2,
                    )

    def test_pixel_difference_is_weighted_by_image_size(self) -> None:
        """Measure the difference of a single pixel over the entire image."""
        reference = TestCase.get_assets_dir() / "test_visual_assert_pixel_reference.png"
        actual = TestCase.get_assets_dir() / "test_visual_assert_pixel_actual.png"
        image = Image.new("RGB", (248, 351), "white")
        image.save(reference)
        image.putpixel((247, 350), (0, 0, 0))
        image.save(actual)

        with patch.object(os, "cpu_count", return_value=7):
            self.assertAlmostEqual(
                VisualAssert.assert_equals(reference, actual),
                1 / (248 * 351),
                places=12,
            )

    def test_significant_difference_fails(self) -> None:
        """Reject a difference above the existing tolerance."""
        reference = (
            TestCase.get_assets_dir() / "test_visual_assert_difference_reference.png"
        )
        actual = TestCase.get_assets_dir() / "test_visual_assert_difference_actual.png"
        Image.new("RGB", (248, 351), "white").save(reference)
        Image.new("RGB", (248, 351), "black").save(actual)

        with self.assertRaises(AssertionError):
            VisualAssert.assert_equals(reference, actual)

    def test_identical_images_pass(self) -> None:
        """Return zero for matching images."""
        reference = (
            TestCase.get_assets_dir() / "test_visual_assert_identical_reference.png"
        )
        Image.new("RGB", (248, 351), "white").save(reference)
        self.assertEqual(VisualAssert.assert_equals(reference, reference), 0.0)
