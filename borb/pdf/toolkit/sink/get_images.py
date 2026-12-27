#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Collect image events and decode them with Pillow."""

from __future__ import annotations

import io
import typing

from borb.pdf.toolkit.sink.sink import Sink
from borb.pdf.toolkit.source.event.image_event import ImageEvent

if typing.TYPE_CHECKING:
    from borb.pdf.toolkit.event import Event


class GetImages(Sink):
    """Collect image events and decode them with Pillow."""

    #
    # CONSTRUCTOR
    #

    def __init__(self):
        """Initialize the per-page image collection."""
        super().__init__()
        self.__events_per_page: typing.Dict[int, typing.List[ImageEvent]] = {}  # type: ignore[annotation-unchecked]

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_output(self) -> typing.Any:
        """Return decoded Pillow RGBA images keyed by zero-based page index.

        :raises ImportError: If Pillow is not installed.
        :raises PIL.UnidentifiedImageError: If an image cannot be decoded.
        """
        # PIL.Image
        try:
            import PIL.Image  # type: ignore[import-untyped, import-not-found]
        except ImportError:
            raise ImportError(
                "Extracting images requires 'Pillow'. Install it with 'pip install Pillow'."
            )
        return {
            k: [i.get_image_as_pil_image() for i in v]  # type: ignore[arg-type]
            for k, v in self.__events_per_page.items()
        }

    def process(self, event: Event) -> None:
        """Collect image events by page and ignore other events."""
        if not isinstance(event, ImageEvent):
            return

        # append ImageEvent
        self.__events_per_page[event.get_page_nr()] = self.__events_per_page.get(
            event.get_page_nr(), []
        ) + [event]
