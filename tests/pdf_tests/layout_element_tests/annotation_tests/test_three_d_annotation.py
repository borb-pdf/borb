#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test generation and round-tripping of U3D annotations."""

import io
import pathlib

from PIL import Image  # type: ignore[import-not-found]

from borb.pdf import Document, Page, ThreeDAnnotation
from borb.pdf.primitives import name, stream
from tests.test_case import TestCase
from tests.visual_assert import VisualAssert


class TestThreeDAnnotation(TestCase):

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __get_model_path() -> pathlib.Path:
        return pathlib.Path(__file__).with_name("fixtures") / "u3d" / "box.u3d"

    @staticmethod
    def __get_poster() -> bytes:
        poster = io.BytesIO()
        Image.new("RGB", (16, 12), (32, 64, 200)).save(poster, format="PNG")
        return poster.getvalue()

    #
    # PUBLIC
    #

    def test_reject_invalid_model(self) -> None:
        with self.assertRaisesRegex(ValueError, "must be a U3D file"):
            ThreeDAnnotation(model=b"not a U3D model", poster=self.__get_poster())

    def test_three_d_annotation(self) -> None:
        d: Document = Document()
        p: Page = Page(height_in_points=200, width_in_points=200)
        d.append_page(p)

        model: bytes = self.__get_model_path().read_bytes()

        # add the 3D annotation and its inactive poster
        annotation = ThreeDAnnotation(
            model=model,
            poster=self.__get_poster(),
            contents="Box model",
            size=(80, 60),
        )
        annotation.paint(available_space=(30, 40, 80, 60), page=p)
        original_rect = list(annotation["Rect"])

        # write and compare the rendered poster to the ground truth
        TestCase.write(what=d, where_to="test_three_d_annotation.pdf")

        # ensure the poster is visible, including when creating the ground truth
        with Image.open(
            TestCase.get_ground_truth_dir() / "test_three_d_annotation.png"
        ) as rendered:
            rgb = rendered.convert("RGB")
            pixel = rgb.getpixel((rgb.width // 4, rgb.height * 65 // 100))
            assert isinstance(pixel, tuple)
            red, green, blue = pixel
            self.assertLess(red, 70)
            self.assertLess(green, 100)
            self.assertGreater(blue, 160)

        # read and write the document again
        loaded = TestCase.read(where_from="test_three_d_annotation.pdf")
        assert loaded is not None
        TestCase.write(what=loaded, where_to="test_three_d_annotation_roundtrip.pdf")

        # compare the original and round-tripped PDF visually
        VisualAssert.assert_equals(
            TestCase.get_assets_dir() / "test_three_d_annotation.pdf",
            TestCase.get_assets_dir() / "test_three_d_annotation_roundtrip.pdf",
        )

        # verify that both files preserve the model and annotation dictionary
        for file_name in (
            "test_three_d_annotation.pdf",
            "test_three_d_annotation_roundtrip.pdf",
        ):
            actual = TestCase.read(where_from=file_name)
            assert actual is not None
            (annot,) = actual.get_page(0)["Annots"]
            self.assertIsInstance(annot["Subtype"], name)
            self.assertEqual(annot["Subtype"], "3D")
            self.assertEqual(annot["Rect"], original_rect)
            self.assertEqual(annot["Contents"], "Box model")
            self.assertEqual(annot["3DA"], {"A": "XA"})
            self.assertIsInstance(annot["3DD"], stream)
            self.assertEqual(annot["3DD"]["Subtype"], "U3D")
            self.assertEqual(annot["3DD"]["DecodedBytes"], model)
            self.assertNotIn("OnInstantiate", annot["3DD"])
            self.assertEqual(annot["AP"]["N"]["Subtype"], "Form")
            self.assertEqual(annot["AP"]["N"]["BBox"], [0, 0, 80, 60])
            self.assertEqual(
                annot["AP"]["N"]["Resources"]["XObject"]["Im1"]["Subtype"], "Image"
            )
