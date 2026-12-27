#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define image events and their placement metadata."""

from __future__ import annotations

import typing

from borb.pdf.primitives import stream
from borb.pdf.toolkit.event import Event
from borb.pdf.visitor.read.image_decoder.decode_image_stream import decode_image_stream

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]
    from borb.pdf.page import Page
    from borb.pdf.primitives import PDFType, name


class ImageEvent(Event):
    """Image payload and placement emitted while interpreting a PDF page.

    Image decoding is delegated to the independent image stream decoders.
    """

    #
    # CONSTRUCTOR
    #

    def __init__(
        self,
        height: float,
        image: typing.Union[PDFType, bytes, bytearray],
        page: Page,
        width: float,
        x: float,
        xobject_resource: name,
        y: float,
        resources: typing.Optional[dict] = None,
    ):
        """Store the image payload, placement, and resource name.

        :param height: The height of the image in user space.
        :param image: The image (of type PDFType) to be placed on the page.
        :param page: The page on which the image will be placed.
        :param width: The width of the image in user space.
        :param x: The x-coordinate where the image will be placed.
        :param xobject_resource: The name of the XObject resource representing the
            image.
        :param y: The y-coordinate where the image will be placed.
        :param resources: Resource dictionary of the content stream that emitted the image.
        """
        self.__height: float = height
        self.__image: typing.Union[PDFType, bytes, bytearray] = image
        self.__page: Page = page
        # Retain the resource dictionary that emitted the image. A form's
        # resource names can differ from (or shadow) names on its page.
        if resources is None:
            self.__resources = page.get("Resources", {})
        else:
            self.__resources = resources
        self.__width: float = width
        self.__x: float = x
        self.__xobject_resource: name = xobject_resource
        self.__y: float = y

    #
    # PRIVATE
    #

    def __get_image_xobject(self) -> stream | None:
        """Resolve this event's image XObject from its original resource scope."""
        resources = self.__resources
        if not isinstance(resources, dict):
            return None
        xobjects = resources.get("XObject")
        if not isinstance(xobjects, dict):
            return None
        obj = xobjects.get(self.get_xobject_resource_name())
        # Only a stream can contain the referenced image bytes.
        if not isinstance(obj, stream):
            return None

        # A form or another XObject subtype is not an image.
        if obj.get("Subtype") != "Image":
            return None
        return obj

    #
    # PUBLIC
    #

    def get_height(self) -> float:
        """Return the displayed image height in user space."""
        return self.__height

    def get_image(self) -> typing.Union[PDFType, bytes, bytearray]:
        """Return the stored image payload without decoding it."""
        return self.__image

    def get_image_as_pil_image(self) -> PILImage:
        """Decode the stored payload into a new Pillow RGBA image.

        A standalone stencil is returned as black pixels with its coverage
        represented by alpha; the event does not contain its paint color.
        """
        # Inline ICCBased images retain their own stream and profile.
        if isinstance(self.__image, stream):
            return decode_image_stream(self.__image)

        # Use the image dictionary from the event's original resource scope.
        source = self.__get_image_xobject()
        if source is None:
            # Inline images can already contain a standalone image payload.
            return decode_image_stream(stream({"Bytes": self.__image}))

        # Normally the event refers to the original XObject's encoded bytes.
        if source.get("Bytes") is self.__image:
            return decode_image_stream(source)

        # Keep the event payload authoritative without modifying its XObject.
        image_stream = stream()
        image_stream.clear()
        image_stream.update(source)
        image_stream["Bytes"] = self.__image
        return decode_image_stream(image_stream)

    def get_page(self) -> Page:
        """Return the page associated with the image event."""
        return self.__page

    def get_width(self) -> float:
        """Return the displayed image width in user space."""
        return self.__width

    def get_x(self) -> float:
        """Return the horizontal image position in user space."""
        return self.__x

    def get_xobject_resource_name(self) -> name:
        """Return the resource name of the image XObject."""
        return self.__xobject_resource

    def get_y(self) -> float:
        """Return the vertical image position in user space."""
        return self.__y
