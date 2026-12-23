#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Compare PDF and image fixtures for visual regressions."""

import datetime
import pathlib
import subprocess
import typing

from PIL import Image, ImageChops, ImageStat  # type: ignore[import-not-found]


class VisualAssert:
    """Render and compare visual test fixtures."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __convert_pdf_to_png(pdf: pathlib.Path) -> typing.Tuple[pathlib.Path, int]:
        today: datetime.date = datetime.date.today()
        day: int = today.day
        month: int = today.month
        year: int = today.year
        png: pathlib.Path = pdf.parent / f"{pdf.stem}_{year}_{month}_{day}_tmp.png"
        cmd = [
            "gs",
            "-q",
            "-dSAFER",  # security sandbox
            "-dBATCH",  # exit after processing
            "-dNOPAUSE",  # no pause after each page
            "-sDEVICE=png16m",  # 24-bit RGB PNG
            f"-r{300}",  # resolution
            "-dFirstPage=1",  # first page
            "-dLastPage=1",  # only first page
            f"-sOutputFile={png}",  # output filename
            str(pdf),  # input PDF
        ]
        cmp = subprocess.run(cmd, check=True, capture_output=True)
        return png, cmp.returncode

    #
    # PUBLIC
    #

    @staticmethod
    def assert_equals(
        pdf_or_image_0: typing.Union[str, pathlib.Path],
        pdf_or_image_1: typing.Union[str, pathlib.Path],
        create_ground_truth_if_missing: bool = True,
    ) -> float:
        """Assert visual similarity and return the normalized mean squared error.

        PDF inputs are rasterized on their first page. Both images are resized to
        248 by 351 RGB pixels before comparison. The error is averaged
        over all pixels and color channels and ranges from 0 to 1.

        :param pdf_or_image_0: The reference PDF or image.
        :param pdf_or_image_1: The PDF or image to compare.
        :param create_ground_truth_if_missing: Whether to try creating a missing reference.
        :raises AssertionError: If an input is missing or the mean squared error exceeds tolerance.
        """
        # IF pdf_or_image_0 is a str
        # THEN convert to a pathlib.Path
        if isinstance(pdf_or_image_0, str):
            pdf_or_image_0 = pathlib.Path(pdf_or_image_0)
        assert isinstance(pdf_or_image_0, pathlib.Path)

        # useful for creating the ground truth files
        if not pdf_or_image_0.exists() and create_ground_truth_if_missing:
            tmp_file, err_code = VisualAssert.__convert_pdf_to_png(
                pdf=pathlib.Path(pdf_or_image_1)
            )
            if not pdf_or_image_0.parent.exists():
                pdf_or_image_0.parent.mkdir()
            tmp_file.rename(pdf_or_image_0.parent / (pdf_or_image_0.stem + ".png"))

        assert pdf_or_image_0.exists()

        # IF pdf_or_image_1 is a str
        # THEN convert to a pathlib.Path
        if isinstance(pdf_or_image_1, str):
            pdf_or_image_1 = pathlib.Path(pdf_or_image_1)
        assert isinstance(pdf_or_image_1, pathlib.Path)
        assert pdf_or_image_1.exists()

        # IF pdf_or_image_0 is a PDF
        # THEN convert to an image
        delete_pdf_or_image_0: bool = False
        if pdf_or_image_0.suffix == ".pdf":
            pdf_or_image_0, err_code_0 = VisualAssert.__convert_pdf_to_png(
                pdf=pdf_or_image_0
            )
            delete_pdf_or_image_0 = True

        # IF pdf_or_image_1 is a PDF
        # THEN convert to an image
        delete_pdf_or_image_1: bool = False
        if pdf_or_image_1.suffix == ".pdf":
            pdf_or_image_1, err_code_1 = VisualAssert.__convert_pdf_to_png(
                pdf=pdf_or_image_1
            )
            delete_pdf_or_image_1 = True

        # load and resize both images using the same color mode
        with Image.open(pdf_or_image_0) as image:
            image_0: Image.Image = image.convert("RGB").resize(size=(248, 351))
        with Image.open(pdf_or_image_1) as image:
            image_1: Image.Image = image.convert("RGB").resize(size=(248, 351))

        # compute the normalized mean squared error across every pixel and channel
        difference: Image.Image = ImageChops.difference(image_0, image_1)
        error: float = sum(ImageStat.Stat(difference).sum2) / (
            image_0.width * image_0.height * 3 * 255**2
        )

        # delete tmp files
        if delete_pdf_or_image_0:
            try:
                pdf_or_image_0.unlink()
            except:
                pass
        if delete_pdf_or_image_1:
            try:
                pdf_or_image_1.unlink()
            except:
                pass

        # assert
        max_tolerance: float = 10**-4
        assert (
            error <= max_tolerance
        ), f"maximum tolerance exceeded: {max_tolerance} < {error}"

        # return
        return error
