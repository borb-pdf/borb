#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Event triggered when an image is placed on a page.

This event encapsulates the details of an image being placed on a page, including its
dimensions, position, the PDF image object, and other related information. It allows
the event to be processed or handled by other components in the PDF generation pipeline.
"""

import typing

from borb.pdf.page import Page
from borb.pdf.primitives import name, PDFType, stream
from borb.pdf.toolkit.event import Event
from borb.pdf.visitor.read.compression.decode_stream import decode_stream


class ImageEvent(Event):
    """
    Event triggered when an image is placed on a page.

    This event encapsulates the details of an image being placed on a page, including its
    dimensions, position, the PDF image object, and other related information. It allows
    the event to be processed or handled by other components in the PDF generation pipeline.
    """

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        height: float,
        image: PDFType,
        page: Page,
        width: float,
        x: float,
        xobject_resource: name,
        y: float,
    ):
        """
        Initialize an ImageEvent instance.

        :param height:              The height of the image in user space.
        :param image:               The image (of type PDFType) to be placed on the page.
        :param page:                The page on which the image will be placed.
        :param width:               The width of the image in user space.
        :param x:                   The x-coordinate where the image will be placed.
        :param xobject_resource:    The name of the XObject resource representing the image.
        :param y:                   The y-coordinate where the image will be placed.
        """
        self.__height: float = height
        self.__image: PDFType = image
        self.__page: Page = page
        self.__width: float = width
        self.__x: float = x
        self.__xobject_resource: name = xobject_resource
        self.__y: float = y

    #
    # PRIVATE
    #

    def __get_indexed_cmyk_image(self) -> typing.Optional[typing.Any]:
        """Return RGBA for a supported top-level image, or None for other formats."""
        from PIL import Image  # type: ignore[import-not-found]

        xobject = (
            self.get_page()
            .get("Resources", {})
            .get("XObject", {})
            .get(self.get_xobject_resource())
        )
        if not isinstance(xobject, stream) or xobject.get("Subtype") != "Image":
            return None

        space = xobject.get("ColorSpace")
        if (
            xobject.get("BitsPerComponent") != 8
            or not isinstance(space, list)
            or len(space) != 4
            or space[:2] != ["Indexed", "DeviceCMYK"]
            or xobject.get("Decode") not in (None, [0, 255])
            or xobject.get("Mask") is not None
            or xobject.get("SMask") is not None
        ):
            return None

        hival, lookup = space[2:]
        if not isinstance(hival, int) or not 0 <= hival <= 255:
            raise ValueError(f"Invalid indexed palette size: {hival!r}")
        if isinstance(lookup, stream):
            palette_cmyk = decode_stream(lookup)["DecodedBytes"]
        elif isinstance(lookup, bytes):
            palette_cmyk = lookup
        elif isinstance(lookup, str):
            # borb 3.0.9 represents a hexadecimal PDF string as plain text.
            palette_cmyk = bytes.fromhex(lookup)
        else:
            return None

        count = hival + 1
        if len(palette_cmyk) != 4 * count:
            raise ValueError("Invalid DeviceCMYK palette length")
        palette_rgb = Image.frombytes("CMYK", (count, 1), palette_cmyk).convert("RGB")

        width, height = xobject.get("Width"), xobject.get("Height")
        if (
            not isinstance(width, int)
            or not isinstance(height, int)
            or min(width, height) < 1
        ):
            raise ValueError("Invalid indexed image dimensions")
        pixels = width * height
        if Image.MAX_IMAGE_PIXELS is not None and pixels > Image.MAX_IMAGE_PIXELS:
            raise ValueError("Indexed image exceeds Pillow's pixel limit")

        samples = decode_stream(xobject)["DecodedBytes"]
        if len(samples) != pixels or max(samples) > hival:
            raise ValueError("Invalid indexed image samples")
        indexed = Image.frombytes("P", (width, height), samples)
        indexed.putpalette(palette_rgb.tobytes())
        return indexed.convert("RGBA")

    #
    # PUBLIC
    #

    def get_height(self) -> float:
        """
        Return the height of the image.

        :return: The height of the image.
        """
        return self.__height

    def get_image(self) -> PDFType:
        """
        Return the image associated with this event.

        :return: The image content or object associated with the event.
        """
        return self.__image

    def get_image_as_pil_image(self) -> typing.Any:
        """Return a new RGBA image; raise if no decoder succeeds."""
        from PIL import UnidentifiedImageError  # type: ignore[import-not-found]
        from PIL import Image  # type: ignore[import-not-found]
        import io
        import zlib

        # IF the payload is not bytes
        # THEN raise error
        payload: typing.Any = self.get_image()
        if not isinstance(payload, (bytes, bytearray)):
            raise UnidentifiedImageError("ImageEvent payload is not bytes")

        # TRY to open the payload as is
        try:
            with Image.open(io.BytesIO(payload)) as image:
                image.load()
                return image.convert("RGBA")
        except (OSError, ValueError):
            pass

        # TRY to open as indexed cmyk image
        try:
            decoded = self.__get_indexed_cmyk_image()
            if decoded is not None:
                return decoded
        except (OSError, ValueError, zlib.error):
            pass

        raise UnidentifiedImageError("No decoder could decode the ImageEvent payload")

    def get_page(self) -> Page:
        """
        Return the page where the image is placed.

        :return: The page in the document where the image appears.
        """
        return self.__page

    def get_width(self) -> float:
        """
        Return the width of the image.

        :return: The width of the image.
        """
        return self.__width

    def get_x(self) -> float:
        """
        Return the x-coordinate (horizontal position) of the image.

        :return: The x-coordinate of the image.
        """
        return self.__x

    def get_xobject_resource(self) -> name:
        """
        Return the XObject resource name associated with the image.

        :return: The XObject resource name associated with the image.
        """
        return self.__xobject_resource

    def get_y(self) -> float:
        """
        Return the y-coordinate (vertical position) of the image.

        :return: The y-coordinate of the image.
        """
        return self.__y
