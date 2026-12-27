#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Open a payload that Pillow recognizes as a standalone image."""

from __future__ import annotations

import typing

if typing.TYPE_CHECKING:
    from PIL.Image import Image as PILImage  # type: ignore[import-not-found]
    from borb.pdf.primitives import stream


class StandaloneImageDecoder:
    """Open a payload that Pillow recognizes as a standalone image."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    @staticmethod
    def decode(source: stream) -> typing.Optional[PILImage]:
        """Open a payload that Pillow recognizes as a standalone image."""
        import io
        from PIL import Image  # type: ignore[import-not-found]

        payload = source.get("Bytes")
        # A standalone image still needs its encoded byte sequence.
        if not isinstance(payload, (bytes, bytearray)):
            return None
        with Image.open(io.BytesIO(payload)) as image:
            image.load()
            return image.convert("RGBA")
