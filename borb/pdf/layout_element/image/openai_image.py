#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Image element backed by an OpenAI image-generation request."""

from __future__ import annotations

import base64
import typing

from borb.pdf.layout_element.image.image import Image
from borb.pdf.layout_element.layout_element import LayoutElement

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color


class OpenAIImage(Image):
    """Generate an image using OpenAI's GPT Image API."""

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        prompt: str,
        background_color: typing.Optional[Color] = None,
        border_color: typing.Optional[Color] = None,
        border_dash_pattern: typing.Optional[typing.List[int]] = None,
        border_dash_phase: int = 0,
        border_radius_bottom_left: int = 0,
        border_radius_bottom_right: int = 0,
        border_radius_top_left: int = 0,
        border_radius_top_right: int = 0,
        border_width_bottom: int = 0,
        border_width_left: int = 0,
        border_width_right: int = 0,
        border_width_top: int = 0,
        horizontal_alignment: LayoutElement.HorizontalAlignment = LayoutElement.HorizontalAlignment.LEFT,
        margin_bottom: int = 0,
        margin_left: int = 0,
        margin_right: int = 0,
        margin_top: int = 0,
        padding_bottom: int = 0,
        padding_left: int = 0,
        padding_right: int = 0,
        padding_top: int = 0,
        size: typing.Optional[typing.Tuple[int, int]] = None,
        vertical_alignment: LayoutElement.VerticalAlignment = LayoutElement.VerticalAlignment.TOP,
    ):
        """Initialize an image generated from a text prompt.

        This element uses OpenAI's GPT Image API and requires the optional
        OpenAI SDK and an API key.

        :param prompt: Textual description of the image to generate.
        :param background_color: Optional color for the background of the image. Default is None.
        :param border_color: Optional color for the border surrounding the image. Default is None.
        :param border_dash_pattern: A list defining the dash pattern for the border. Default is an empty list.
        :param border_dash_phase: The phase offset for the dash pattern. Default is 0.
        :param border_radius_bottom_left: Radius of the bottom left border of the element.
        :param border_radius_bottom_right: Radius of the bottom right border of the element.
        :param border_radius_top_left: Radius of the top left border of the element.
        :param border_radius_top_right: Radius of the top right border of the element.
        :param border_width_bottom: Width of the border at the bottom of the image. Default is 0.
        :param border_width_left: Width of the border on the left side of the image. Default is 0.
        :param border_width_right: Width of the border on the right side of the image. Default is 0.
        :param border_width_top: Width of the border at the top of the image. Default is 0.
        :param horizontal_alignment: Alignment of the image horizontally within its layout. Default is LayoutElement.HorizontalAlignment.LEFT.
        :param margin_bottom: Bottom margin for spacing around the image. Default is 0.
        :param margin_left: Left margin for spacing around the image. Default is 0.
        :param margin_right: Right margin for spacing around the image. Default is 0.
        :param margin_top: Top margin for spacing around the image. Default is 0.
        :param padding_bottom: Padding at the bottom of the image. Default is 0.
        :param padding_left: Padding on the left side of the image. Default is 0.
        :param padding_right: Padding on the right side of the image. Default is 0.
        :param padding_top: Padding at the top of the image. Default is 0.
        :param size: Optional tuple specifying the dimensions of the image as (width, height). Default is None.
        :param vertical_alignment: Alignment of the image vertically within its layout. Default is LayoutElement.VerticalAlignment.TOP.
        """
        super().__init__(
            bytes_path_pil_image_or_url=OpenAIImage.__get_image(
                prompt=prompt,
                size=size or (512, 512),
            ),
            background_color=background_color,
            border_color=border_color,
            border_dash_pattern=border_dash_pattern,
            border_dash_phase=border_dash_phase,
            border_radius_bottom_left=border_radius_bottom_left,
            border_radius_bottom_right=border_radius_bottom_right,
            border_radius_top_left=border_radius_top_left,
            border_radius_top_right=border_radius_top_right,
            border_width_bottom=border_width_bottom,
            border_width_left=border_width_left,
            border_width_right=border_width_right,
            border_width_top=border_width_top,
            horizontal_alignment=horizontal_alignment,
            margin_bottom=margin_bottom,
            margin_left=margin_left,
            margin_right=margin_right,
            margin_top=margin_top,
            padding_bottom=padding_bottom,
            padding_left=padding_left,
            padding_right=padding_right,
            padding_top=padding_top,
            size=size,
            vertical_alignment=vertical_alignment,
        )

    #
    # PRIVATE
    #

    @staticmethod
    def __get_image(prompt: str, size: typing.Tuple[int, int]) -> bytes:
        """Generate a PNG using the requested prompt and closest supported aspect ratio."""
        # determine the closest supported aspect ratio for the requested size
        # The requested image must have a positive width.
        if size[0] <= 0:
            raise ValueError("The image width and height must be positive.")

        # The requested image must have a positive height.
        if size[1] <= 0:
            raise ValueError("The image width and height must be positive.")
        ratio: float = size[0] / size[1]
        image_sizes: typing.Dict[str, float] = {
            "1024x1536": 2 / 3,
            "1024x1024": 1,
            "1536x1024": 3 / 2,
        }
        image_size: str = min(image_sizes, key=lambda x: abs(image_sizes[x] - ratio))

        # import the optional OpenAI SDK
        try:
            from openai import OpenAI  # type: ignore[import-not-found]
        except ImportError:
            raise ImportError(
                "Generating images requires 'openai'. Install it with 'pip install openai'."
            )

        # OpenAI reads OPENAI_API_KEY from the environment.
        client = OpenAI()
        response = client.images.generate(
            model="gpt-image-2.6-sunburst",
            prompt=prompt,
            size=image_size,
            quality="medium",
            output_format="png",
            n=1,
        )

        # GPT Image returns base64-encoded image data rather than a URL.
        # The response must contain at least one image.
        if not response.data:
            raise ValueError("OpenAI returned no image data.")

        # The first image must contain the actual base64-encoded payload.
        if not response.data[0].b64_json:
            raise ValueError("OpenAI returned no image data.")
        return base64.b64decode(response.data[0].b64_json, validate=True)

    #
    # PUBLIC
    #
