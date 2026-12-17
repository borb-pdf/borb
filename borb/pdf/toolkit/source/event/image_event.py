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
from borb.pdf.primitives import PDFType, name, stream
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

    def __get_ccitt_group4_image(self) -> typing.Any:
        """Decode a standalone, unmasked, grayscale Group 4 XObject."""
        from PIL import Image  # type: ignore[import-not-found]
        from struct import pack
        import io

        xobject = self.__get_image_xobject()
        if (
            xobject is None
            or xobject.get("Subtype") != "Image"
            or xobject.get("Filter") not in ("CCITTFaxDecode", ["CCITTFaxDecode"])
            or xobject.get("BitsPerComponent") != 1
            or xobject.get("ImageMask", False)
            or xobject.get("Mask") is not None
            or xobject.get("SMask") is not None
        ):
            return None

        space = xobject.get("ColorSpace")
        if space != "DeviceGray" and not (
            isinstance(space, list)
            and len(space) == 2
            and space[0] == "ICCBased"
            and isinstance(space[1], stream)
            and space[1].get("N") == 1
        ):
            return None

        params = xobject.get("DecodeParms") or {}
        if isinstance(params, list) and len(params) == 1:
            params = params[0] or {}
        if not isinstance(params, dict):
            return None
        k = params.get("K", 0)
        if not isinstance(k, int) or k >= 0:
            return None

        width, height = xobject.get("Width"), xobject.get("Height")
        if not isinstance(width, int) or not isinstance(height, int):
            return None
        if (
            not 0 < width < 2**32
            or not 0 < height < 2**32
            or params.get("Columns", 1728) != width
            or params.get("Rows", 0) not in (0, height)
            or params.get("EncodedByteAlign", False)
            or params.get("EndOfLine", False)
            or params.get("DamagedRowsBeforeError", 0) != 0
        ):
            return None

        decode = xobject.get("Decode", [0, 1])
        if decode not in ([0, 1], [1, 0]):
            return None

        # PDF BlackIs1 and a reversed Decode array each flip polarity.
        photometric = int(bool(params.get("BlackIs1", False)) ^ (decode == [1, 0]))
        payload = self.get_image()
        if not isinstance(payload, (bytes, bytearray)) or not 0 < len(payload) < 2**32:
            return None

        # Wrap the fax bytes in a single-strip TIFF so Pillow can decode them.
        short, long = 3, 4
        tags = (
            (256, long, width),  # ImageWidth
            (257, long, height),  # ImageLength
            (258, short, 1),  # BitsPerSample
            (259, short, 4),  # Compression: CCITT Group 4
            (262, short, photometric),  # PhotometricInterpretation
            (266, short, 1),  # FillOrder: most significant bit first
            (273, long, 0),  # StripOffsets (filled below)
            (277, short, 1),  # SamplesPerPixel
            (278, long, height),  # RowsPerStrip
            (279, long, len(payload)),  # StripByteCounts
            (293, long, 0),  # T6Options: no extensions
        )
        strip_offset = 8 + 2 + 12 * len(tags) + 4
        header = (
            b"II"
            + pack("<HIH", 42, 8, len(tags))
            + b"".join(
                pack("<HHII", tag, field_type, 1, strip_offset if tag == 273 else value)
                for tag, field_type, value in tags
            )
            + pack("<I", 0)  # No next image directory.
        )
        with Image.open(io.BytesIO(header + payload), formats=("TIFF",)) as image:
            image.load()
            return image.convert("RGBA")

    def __get_flate_black_matte_image(self) -> typing.Any:
        """Decode 8-bit Flate RGB preblended against a black matte."""

        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = self.__get_image_xobject()
        if obj is None:
            return None
        mask = obj.get("SMask")
        if not isinstance(mask, stream) or mask.get("Matte") != [0, 0, 0]:
            return None

        size = self.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size
        pixels = width * height

        def read_plane(
            *, channels: int, payload: object, source: stream, space: str
        ) -> bytes | None:
            if (
                source.get("Subtype") != "Image"
                or source.get("Filter") not in ("FlateDecode", ["FlateDecode"])
                or source.get("ColorSpace") != space
                or source.get("BitsPerComponent") != 8
                or (source.get("Width"), source.get("Height")) != size
                or source.get("ImageMask", False)
                or source.get("Mask") is not None
                or source.get("Decode") not in (None, [0, 1] * channels)
            ):
                return None
            expected = pixels * channels
            return self.__read_raw_or_flate(
                exact_bytes=expected, max_bytes=expected, payload=payload, source=source
            )

        if mask.get("SMask") is not None:
            return None
        color = read_plane(
            channels=3, payload=self.get_image(), source=obj, space="DeviceRGB"
        )
        alpha = read_plane(
            channels=1, payload=mask.get("Bytes"), source=mask, space="DeviceGray"
        )
        if color is None or alpha is None:
            return None

        # A black matte stores RGB already multiplied by alpha.
        # RGBa -> RGBA undoes that multiplication before the sink composites.
        with Image.frombytes("RGB", size, color) as rgb:
            with Image.frombytes("L", size, alpha) as opacity:
                with Image.merge("RGBa", (*rgb.split(), opacity)) as premultiplied:
                    rgba = premultiplied.convert("RGBA")
                # RGB is undefined for alpha=0. Clear hidden colors before resizing.
                rgba.paste((0, 0, 0, 0), mask=opacity.point([255] + [0] * 255))
                return rgba

    def __get_flate_icc_rgb_image(self) -> typing.Any:
        """Decode an unmasked, 8-bit ICCBased RGB image to sRGB."""
        from io import BytesIO

        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = self.__get_image_xobject()
        if (
            obj is None
            or obj.get("Subtype") != "Image"
            or obj.get("Filter") not in ("FlateDecode", ["FlateDecode"])
            or obj.get("BitsPerComponent") != 8
            or obj.get("ImageMask", False)
            or obj.get("Mask") is not None
            or obj.get("SMask") is not None
            or obj.get("Decode") not in (None, [0, 1] * 3)
        ):
            return None

        space = obj.get("ColorSpace")
        if not isinstance(space, list) or len(space) != 2 or space[0] != "ICCBased":
            return None
        profile = space[1]
        if (
            not isinstance(profile, stream)
            or profile.get("N") != 3
            or profile.get("Range") not in (None, [0, 1] * 3)
        ):
            return None

        size = self.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size
        pixels = width * height

        expected = pixels * 3
        samples = self.__read_raw_or_flate(
            max_bytes=expected + 1, payload=self.get_image(), source=obj
        )
        icc = self.__read_raw_or_flate(
            max_bytes=4 * 1024 * 1024, payload=profile.get("Bytes"), source=profile
        )
        if samples is None or icc is None:
            return None
        # Some corpus strips have one LF after the complete pixel data.
        if len(samples) == expected + 1 and samples[-1] == 0x0A:
            samples = samples[:-1]
        if len(samples) != expected:
            raise ValueError("Unexpected RGB sample count")

        try:
            from PIL import ImageCms  # type: ignore[import-not-found]
        except ImportError:
            return None

        intents = {
            "RelativeColorimetric": ImageCms.Intent.RELATIVE_COLORIMETRIC,
            "AbsoluteColorimetric": ImageCms.Intent.ABSOLUTE_COLORIMETRIC,
            "Perceptual": ImageCms.Intent.PERCEPTUAL,
            "Saturation": ImageCms.Intent.SATURATION,
        }
        intent = intents.get(obj.get("Intent", "RelativeColorimetric"))
        if intent is None:
            return None

        try:
            with Image.frombytes("RGB", (width, height), samples) as image:
                with BytesIO(icc) as profile_file:
                    converted = ImageCms.profileToProfile(
                        image,
                        ImageCms.getOpenProfile(profile_file),
                        ImageCms.createProfile("sRGB"),
                        outputMode="RGB",
                        renderingIntent=intent,
                    )
                if converted is None:
                    return None
                with converted:
                    return converted.convert("RGBA")
        except ImageCms.PyCMSError as exc:
            raise ValueError("Could not apply the embedded RGB profile") from exc

    def __get_flate_image(self) -> typing.Any:
        """Decode plain Flate samples with no soft mask."""
        return self.__get_flate_image_with_optional_softmask(masked=False)

    def __get_flate_image_with_optional_softmask(
        self, *, masked: bool | None, read_png=None
    ) -> typing.Any:
        """Validate streams and assemble RGBA for the Flate fallbacks."""

        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = self.__get_image_xobject()
        if obj is None:
            return None

        mask = obj.get("SMask")
        if masked is not None and (mask is not None) != masked:
            return None

        size = self.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size

        used_png = False

        def samples(*, channels: int, payload: object, xobj: stream) -> bytes | None:
            nonlocal used_png
            if (
                xobj.get("Subtype") != "Image"
                or xobj.get("Filter") not in ("FlateDecode", ["FlateDecode"])
                or xobj.get("BitsPerComponent") != 8
                or xobj.get("ImageMask", False)
                or xobj.get("Mask") is not None
                or xobj.get("Decode") not in (None, [0, 1] * channels)
                or not isinstance(payload, (bytes, bytearray))
            ):
                return None

            params = xobj.get("DecodeParms")
            if isinstance(params, list) and len(params) == 1:
                params = params[0]
            if params is None:
                params = {}
            if not isinstance(params, dict):
                return None

            predictor = params.get("Predictor", 1)
            if predictor != 1 and not (
                predictor == 15
                and read_png is not None
                and params.get("BitsPerComponent", 8) == 8
                and params.get("Colors", 1) == channels
                and params.get("Columns", 1) == width
            ):
                return None

            stride = width * channels + int(predictor == 15)
            expected = stride * height
            raw = self.__inflate_limited(max_bytes=expected, payload=payload)
            if len(raw) != expected:
                raise ValueError("Invalid Flate image sample data")
            if predictor == 1:
                return raw
            if any(raw[row] > 4 for row in range(0, expected, stride)):
                raise ValueError("Invalid PNG row filter")
            assert read_png is not None
            used_png = True
            return read_png(
                channels=channels, height=height, idat=bytes(payload), width=width
            )

        space = obj.get("ColorSpace")
        modes = {
            "DeviceGray": ("L", 1),
            "DeviceRGB": ("RGB", 3),
            "DeviceCMYK": ("CMYK", 4),
        }
        if not isinstance(space, str) or space not in modes:
            return None
        mode, channels = modes[space]
        color = samples(channels=channels, payload=self.get_image(), xobj=obj)
        if color is None:
            return None

        alpha = None
        if mask is not None:
            if (
                not isinstance(mask, stream)
                or mask.get("ColorSpace") != "DeviceGray"
                or (mask.get("Width"), mask.get("Height")) != size
                or mask.get("Matte") is not None
                or mask.get("SMask") is not None
            ):
                return None
            alpha = samples(channels=1, payload=mask.get("Bytes"), xobj=mask)
            if alpha is None:
                return None

        if read_png is not None and not used_png:
            return None
        with Image.frombytes(mode, size, color) as image:
            rgba = image.convert("RGBA")
        if alpha is not None:
            with Image.frombytes("L", size, alpha) as mask_image:
                rgba.putalpha(mask_image)
        return rgba

    def __get_flate_image_with_soft_mask(self) -> typing.Any:
        """Decode plain Flate samples with a grayscale soft mask."""
        return self.__get_flate_image_with_optional_softmask(masked=True)

    def __get_flate_wrapped_jpeg_image(self) -> typing.Any:
        """Decode an unmasked RGB JPEG wrapped in Flate."""
        from io import BytesIO

        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = self.__get_image_xobject()
        if (
            obj is None
            or obj.get("Subtype") != "Image"
            or obj.get("Filter") != ["FlateDecode", "DCTDecode"]
            or obj.get("ColorSpace") != "DeviceRGB"
            or obj.get("BitsPerComponent") != 8
            or obj.get("ImageMask", False)
            or obj.get("Mask") is not None
            or obj.get("SMask") is not None
            or obj.get("Decode") not in (None, [0, 1] * 3)
        ):
            return None

        params = obj.get("DecodeParms")
        if params is not None:
            if not isinstance(params, list) or len(params) != 2:
                return None
            flate, dct = params
            if flate is not None and (
                not isinstance(flate, dict) or flate.get("Predictor", 1) != 1
            ):
                return None
            if dct is not None and (
                not isinstance(dct, dict) or dct.get("ColorTransform") is not None
            ):
                return None

        payload = self.get_image()
        if not isinstance(payload, (bytes, bytearray)):
            return None

        # Strip only the outer filter; Pillow decodes the resulting JPEG.
        jpeg = self.__inflate_limited(max_bytes=64 * 1024 * 1024, payload=payload)

        with Image.open(BytesIO(jpeg), formats=("JPEG",)) as image:
            if image.mode != "RGB" or image.size != (
                obj.get("Width"),
                obj.get("Height"),
            ):
                raise ValueError("Wrapped JPEG does not match the PDF image dictionary")
            image.load()
            return image.convert("RGBA")

    def __get_image_directly(self) -> typing.Any:
        """Open a payload that Pillow recognizes as a standalone image."""
        import io

        from PIL import Image  # type: ignore[import-not-found]

        with Image.open(io.BytesIO(self.get_image())) as image:
            image.load()
            return image.convert("RGBA")

    def __get_image_xobject(self) -> stream | None:
        """Resolve this event's image XObject from its page resources."""
        resources = self.get_page().get("Resources")
        if not isinstance(resources, dict):
            return None
        xobjects = resources.get("XObject")
        if not isinstance(xobjects, dict):
            return None
        obj = xobjects.get(self.get_xobject_resource())
        if not isinstance(obj, stream) or obj.get("Subtype") != "Image":
            return None
        return obj

    def __get_indexed_cmyk_image(self) -> typing.Optional[typing.Any]:
        """Return RGBA for a supported top-level image, or None for other formats."""
        from PIL import Image  # type: ignore[import-not-found]

        xobject = self.__get_image_xobject()
        if xobject is None or xobject.get("Subtype") != "Image":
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
        count = hival + 1
        palette_cmyk = self.__read_indexed_palette(
            allow_other_filters=True, expected_bytes=4 * count, lookup=lookup
        )
        if palette_cmyk is None:
            return None
        palette_rgb = Image.frombytes("CMYK", (count, 1), palette_cmyk).convert("RGB")

        size = self.__get_pixel_dimensions(source=xobject)
        if size is None:
            return None
        width, height = size
        pixels = width * height

        samples = self.__read_raw_or_flate(
            exact_bytes=pixels,
            max_bytes=pixels,
            payload=self.get_image(),
            source=xobject,
        )
        if samples is None:
            # Preserve the legacy decoder's other supported filter chains.
            samples = decode_stream(xobject)["DecodedBytes"]
        if len(samples) != pixels or max(samples) > hival:
            raise ValueError("Invalid indexed image samples")
        indexed = Image.frombytes("P", (width, height), samples)
        indexed.putpalette(palette_rgb.tobytes())
        return indexed.convert("RGBA")

    def __get_indexed_rgb_1bit_soft_mask_image(self) -> typing.Any:
        """Decode a 1-bit Indexed RGB tile with a larger 1-bit soft mask."""

        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = self.__get_image_xobject()
        if obj is None:
            return None
        mask = obj.get("SMask")
        if (
            not isinstance(mask, stream)
            or mask.get("ColorSpace") != "DeviceGray"
            or mask.get("Matte") is not None
            or mask.get("SMask") is not None
            or mask.get("Decode") not in (None, [0, 1], [1, 0])
        ):
            return None

        space = obj.get("ColorSpace")
        if (
            not isinstance(space, list)
            or len(space) != 4
            or space[:3] != ["Indexed", "DeviceRGB", 1]
            or obj.get("Decode") not in (None, [0, 1])
        ):
            return None

        size = self.__get_pixel_dimensions(source=obj)
        mask_size = self.__get_pixel_dimensions(source=mask)
        if size is None or mask_size is None:
            return None
        if mask_size[0] < size[0] or mask_size[1] < size[1]:
            return None

        def read_plane(
            *, payload: object, size: tuple[int, int], source: stream
        ) -> bytes | None:
            if (
                source.get("Subtype") != "Image"
                or source.get("BitsPerComponent") != 1
                or source.get("ImageMask", False)
                or source.get("Mask") is not None
            ):
                return None
            width, height = size
            count = ((width + 7) // 8) * height
            return self.__read_raw_or_flate(
                exact_bytes=count, max_bytes=count, payload=payload, source=source
            )

        lookup = space[3]
        palette = self.__read_indexed_palette(expected_bytes=6, lookup=lookup)
        if palette is None:
            return None

        color = read_plane(payload=self.get_image(), size=size, source=obj)
        alpha = read_plane(payload=mask.get("Bytes"), size=mask_size, source=mask)
        if color is None or alpha is None:
            return None

        with Image.frombytes("P", size, color, "raw", "P;1") as indexed:
            indexed.putpalette(palette, rawmode="RGB")
            with indexed.convert("RGB") as rgb:
                resample = (
                    Image.Resampling.BILINEAR
                    if obj.get("Interpolate", False)
                    else Image.Resampling.NEAREST
                )
                with rgb.resize(mask_size, resample=resample) as resized:
                    rgba = resized.convert("RGBA")

        with Image.frombytes("1", mask_size, alpha) as binary:
            with binary.convert("L") as opacity:
                if mask.get("Decode") == [1, 0]:
                    with opacity.point(list(range(255, -1, -1))) as inverted:
                        rgba.putalpha(inverted)
                else:
                    rgba.putalpha(opacity)
        return rgba

    def __get_indexed_rgb_color_key_image(self) -> typing.Any:
        """Decode a packed Indexed RGB image with a color-key /Mask."""

        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = self.__get_image_xobject()
        if (
            obj is None
            or obj.get("Subtype") != "Image"
            or obj.get("ImageMask", False)
            or obj.get("SMask") is not None
        ):
            return None

        bits = obj.get("BitsPerComponent")
        if not isinstance(bits, int) or bits not in (1, 2, 4, 8):
            return None
        max_sample = (1 << bits) - 1
        mask = obj.get("Mask")
        if not isinstance(mask, list) or len(mask) != 2:
            return None
        lo, hi = mask
        if not isinstance(lo, int) or not isinstance(hi, int):
            return None
        if not 0 <= lo <= hi <= max_sample:
            return None
        if obj.get("Decode") not in (None, [0, max_sample]):
            return None

        space = obj.get("ColorSpace")
        if not isinstance(space, list) or len(space) != 4:
            return None
        if space[:2] != ["Indexed", "DeviceRGB"]:
            return None
        hival, lookup = space[2:]
        if not isinstance(hival, int) or not 0 <= hival <= 255:
            return None

        size = self.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size

        palette_length = 3 * (hival + 1)
        palette = self.__read_indexed_palette(
            expected_bytes=palette_length, lookup=lookup
        )
        if palette is None:
            return None

        row_bytes = (width * bits + 7) // 8
        packed_size = row_bytes * height
        packed = self.__read_raw_or_flate(
            exact_bytes=packed_size,
            max_bytes=packed_size,
            payload=self.get_image(),
            source=obj,
        )
        if packed is None:
            return None
        raw_mode = "P" if bits == 8 else f"P;{bits}"
        with Image.frombytes("P", size, packed, "raw", raw_mode, row_bytes) as unpacked:
            indices = unpacked.tobytes()

        # Compare original sample indices, not the colors they map to.
        alpha = indices.translate(
            bytes(0 if lo <= i <= hi else 255 for i in range(256))
        )
        colors = indices.translate(bytes(min(i, hival) for i in range(256)))
        with Image.frombytes("P", size, colors) as indexed:
            indexed.putpalette(palette, rawmode="RGB")
            rgba = indexed.convert("RGBA")
        with Image.frombytes("L", size, alpha) as opacity:
            rgba.putalpha(opacity)
        return rgba

    def __get_indexed_rgb_image(self) -> typing.Any:
        """Decode an unmasked, 8-bit Indexed image with a DeviceRGB palette."""

        from borb.pdf.primitives import stream
        from PIL import Image  # type: ignore[import-not-found]

        obj = self.__get_image_xobject()
        if (
            obj is None
            or obj.get("Subtype") != "Image"
            or obj.get("BitsPerComponent") != 8
            or obj.get("ImageMask", False)
            or obj.get("Mask") is not None
            or obj.get("SMask") is not None
            or obj.get("Decode") not in (None, [0, 255])
        ):
            return None

        space = obj.get("ColorSpace")
        if not isinstance(space, list) or len(space) != 4:
            return None
        if space[:2] != ["Indexed", "DeviceRGB"]:
            return None
        hival, lookup = space[2:]
        if not isinstance(hival, int) or not 0 <= hival <= 255:
            return None

        size = self.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size
        pixels = width * height

        palette_size = 3 * (hival + 1)
        palette = self.__read_indexed_palette(
            expected_bytes=palette_size, lookup=lookup
        )
        if palette is None:
            return None

        indices = self.__read_raw_or_flate(
            exact_bytes=pixels, max_bytes=pixels, payload=self.get_image(), source=obj
        )
        if indices is None:
            return None
        if hival < 255:
            indices = indices.translate(bytes(min(i, hival) for i in range(256)))

        with Image.frombytes("P", (width, height), indices) as image:
            image.putpalette(palette, rawmode="RGB")
            return image.convert("RGBA")

    @staticmethod
    def __get_pixel_dimensions(*, source: stream) -> tuple[int, int] | None:
        """Return positive pixel dimensions within Pillow's pixel limit."""
        from PIL import Image  # type: ignore[import-not-found]

        width, height = source.get("Width"), source.get("Height")
        if not isinstance(width, int) or not isinstance(height, int):
            return None
        if width <= 0 or height <= 0:
            return None
        if (
            Image.MAX_IMAGE_PIXELS is not None
            and width * height > Image.MAX_IMAGE_PIXELS
        ):
            raise ValueError("Image exceeds the Pillow pixel limit")
        return width, height

    def __get_png_predictor_image(self) -> "Image.Image | None":
        """Decode Predictor 15 in the color stream, soft mask, or both."""
        import zlib
        from io import BytesIO
        from struct import pack

        from PIL import Image  # type: ignore[import-not-found]

        def read_png(*, channels: int, height: int, idat: bytes, width: int) -> bytes:
            def chunk(*, body: bytes, kind: bytes) -> bytes:
                return (
                    pack(">I", len(body))
                    + kind
                    + body
                    + pack(">I", zlib.crc32(kind + body))
                )

            # Four-channel PNG is only a byte carrier for CMYK here.
            color_type = {1: 0, 3: 2, 4: 6}[channels]
            png = (
                b"\x89PNG\r\n\x1a\n"
                + chunk(
                    body=pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0),
                    kind=b"IHDR",
                )
                + chunk(body=idat, kind=b"IDAT")
                + chunk(body=b"", kind=b"IEND")
            )
            with Image.open(BytesIO(png), formats=("PNG",)) as image:
                return image.tobytes()

        return self.__get_flate_image_with_optional_softmask(
            masked=None, read_png=read_png
        )

    @staticmethod
    def __inflate_limited(*, max_bytes: int, payload: bytes | bytearray) -> bytes:
        """Inflate a complete zlib stream, with a cap on decoded bytes."""
        import zlib

        decoder = zlib.decompressobj()
        data = decoder.decompress(payload, max_bytes + 1)
        if len(data) > max_bytes or not decoder.eof:
            raise ValueError("Truncated or oversized Flate stream")
        return data

    def __read_indexed_palette(
        self, *, allow_other_filters: bool = False, expected_bytes: int, lookup: object
    ) -> bytes | None:
        """Read a palette from a stream, binary string, or hex string."""
        if isinstance(lookup, stream):
            data = self.__read_raw_or_flate(
                exact_bytes=expected_bytes,
                max_bytes=expected_bytes,
                payload=lookup.get("Bytes"),
                source=lookup,
            )
            if data is None and allow_other_filters:
                # The older Indexed CMYK path accepts other borb stream filters.
                data = decode_stream(lookup)["DecodedBytes"]
        elif isinstance(lookup, bytes):
            data = lookup
        elif isinstance(lookup, str):
            data = (
                lookup.encode("latin-1")
                if len(lookup) == expected_bytes
                else bytes.fromhex(lookup)
            )
        else:
            return None

        if data is not None and len(data) != expected_bytes:
            raise ValueError("Unexpected Indexed palette length")
        return data

    def __read_raw_or_flate(
        self,
        *,
        exact_bytes: int | None = None,
        max_bytes: int,
        payload: object,
        source: stream,
    ) -> bytes | None:
        """Read an unfiltered or single-Flate stream without a predictor."""
        if not isinstance(payload, (bytes, bytearray)):
            return None
        params = source.get("DecodeParms")
        if isinstance(params, list) and len(params) == 1:
            params = params[0]
        if params is not None and (
            not isinstance(params, dict) or params.get("Predictor", 1) != 1
        ):
            return None

        filter_name = source.get("Filter")
        if filter_name is None:
            if len(payload) > max_bytes:
                raise ValueError("Oversized raw stream")
            data = bytes(payload)
        elif filter_name in ("FlateDecode", ["FlateDecode"]):
            data = self.__inflate_limited(max_bytes=max_bytes, payload=payload)
        else:
            return None
        if exact_bytes is not None and len(data) != exact_bytes:
            raise ValueError("Unexpected decoded stream length")
        return data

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

        import zlib

        from PIL import UnidentifiedImageError  # type: ignore[import-not-found]

        payload = self.get_image()
        if not isinstance(payload, (bytes, bytearray)):
            raise UnidentifiedImageError("ImageEvent payload is not bytes")

        for decode in (
            self.__get_image_directly,
            self.__get_flate_image,
            self.__get_flate_black_matte_image,
            self.__get_png_predictor_image,
            self.__get_flate_image_with_soft_mask,
            self.__get_indexed_cmyk_image,
            self.__get_ccitt_group4_image,
            self.__get_indexed_rgb_image,
            self.__get_flate_icc_rgb_image,
            self.__get_flate_wrapped_jpeg_image,
            self.__get_indexed_rgb_color_key_image,
            self.__get_indexed_rgb_1bit_soft_mask_image,
        ):
            try:
                decoded = decode()
            except (OSError, ValueError, zlib.error):
                continue

            if decoded is not None:
                return decoded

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
