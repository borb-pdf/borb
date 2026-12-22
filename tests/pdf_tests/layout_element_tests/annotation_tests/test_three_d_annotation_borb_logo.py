#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Test the 3D borb mascot on an A4 page."""

import pathlib

from borb.pdf import Document, Page, PageSize, ThreeDAnnotation
from tests.test_case import TestCase


class TestThreeDAnnotationBorbLogo(TestCase):

    def test_three_d_annotation_borb_logo(self) -> None:
        fixtures: pathlib.Path = pathlib.Path(__file__).with_name("fixtures") / "u3d"
        model_path: pathlib.Path = fixtures / "borb-logo.u3d"

        # create an A4 portrait page
        width, height = PageSize.A4_PORTRAIT
        d: Document = Document()
        p: Page = Page(height_in_points=height, width_in_points=width)
        d.append_page(p)

        # center the model using whole-point dimensions
        w, h = 321, 320
        x: int = (width - w) // 2
        y: int = (height - h) // 2

        ThreeDAnnotation(
            model=model_path,
            poster=fixtures / "borb-logo-poster.png",
            contents="The borb logo in 3D.",
            size=(w, h),
        ).paint(available_space=(x, y, w, h), page=p)

        # write the PDF and compare the inactive poster to the ground truth
        TestCase.write(what=d, where_to="test_three_d_annotation_borb_logo.pdf")

        # verify that the annotation and the original model survived writing
        loaded = TestCase.read(where_from="test_three_d_annotation_borb_logo.pdf")
        assert loaded is not None
        self.assertEqual(loaded.get_number_of_pages(), 1)
        saved_page = loaded.get_page(0)
        self.assertEqual(saved_page["MediaBox"], [0, 0, width, height])
        (annotation,) = saved_page["Annots"]
        self.assertEqual(annotation["Subtype"], "3D")
        self.assertEqual(annotation["Rect"], [x, y, x + w, y + h])
        self.assertEqual(annotation["3DD"]["Subtype"], "U3D")
        self.assertEqual(annotation["3DD"]["DecodedBytes"], model_path.read_bytes())
        self.assertEqual(annotation["AP"]["N"]["BBox"], [0, 0, w, h])
