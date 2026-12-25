#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define image events and their Pillow decoding methods."""

import typing

from borb.pdf.page import Page
from borb.pdf.primitives import PDFType, name, stream
from borb.pdf.toolkit.event import Event
from borb.pdf.visitor.read.compression.decode_stream import decode_stream


class ImageEvent(Event):
    """Image payload and placement emitted while interpreting a PDF page."""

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
        self.__image: PDFType = image
        self.__page: Page = page
        self.__resources = (
            resources if resources is not None else page.get("Resources", {})
        )
        self.__width: float = width
        self.__x: float = x
        self.__xobject_resource: name = xobject_resource
        self.__y: float = y

    #
    # PRIVATE
    #

    def __get_cal_rgb_jpeg_image(self) -> typing.Any:
        """Decode an ASCII85-wrapped CalRGB JPEG using its calibration."""
        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        source = self.__get_image_xobject()
        if (
            source is None
            or source.get("Filter") != ["ASCII85Decode", "DCTDecode"]
            or source.get("BitsPerComponent") != 8
            or source.get("ImageMask", False)
            or source.get("Mask") is not None
            or source.get("SMask") is not None
            or source.get("Decode") not in (None, [0, 1] * 3)
        ):
            return None
        space = source.get("ColorSpace")
        if not isinstance(space, list) or len(space) != 2 or space[0] != "CalRGB":
            return None
        size = self.__get_pixel_dimensions(source=source)
        if size is None:
            return None
        payload = self.__read_ascii85_payload(payload=self.get_image())
        with Image.open(BytesIO(payload), formats=("JPEG",)) as image:
            if image.mode != "RGB" or image.size != size:
                return None
            return self.__get_color_image(data=image.tobytes(), size=size, space=space)

    @staticmethod
    def __get_calculator_function(
        program: bytes,
    ) -> typing.Callable[[tuple[float, ...]], list[float]]:
        """Parse the bounded arithmetic and stack subset of PDF Type 4 functions.

        This is a PDF calculator, not a general PostScript interpreter. No
        external commands, variables, file access or loops are evaluated.
        """
        import math
        import re

        tokens = re.findall(
            r"\{|\}|[^\s{}]+", re.sub(r"%[^\r\n]*", "", program.decode("ascii"))
        )
        if len(tokens) > 1024 or not tokens or tokens[0] != "{" or tokens[-1] != "}":
            raise ValueError("Invalid PDF calculator function.")
        blocks: list[list] = [[]]
        for token in tokens:
            if token == "{":
                if len(blocks) > 8:
                    raise ValueError("PDF calculator nesting is too deep.")
                blocks.append([])
            elif token == "}":
                if len(blocks) < 2:
                    raise ValueError("Unbalanced PDF calculator function.")
                block = blocks.pop()
                blocks[-1].append(tuple(block))
            else:
                try:
                    value: typing.Any = int(token)
                except ValueError:
                    try:
                        value = float(token)
                        if not math.isfinite(value):
                            raise ValueError("Invalid calculator number.")
                    except ValueError:
                        value = token
                blocks[-1].append(value)
        if (
            len(blocks) != 1
            or len(blocks[0]) != 1
            or not isinstance(blocks[0][0], tuple)
        ):
            raise ValueError("Invalid PDF calculator procedure.")
        procedure = blocks[0][0]

        def evaluate(values: tuple[float, ...]) -> list[float]:
            stack: list[typing.Any] = list(values)
            remaining = 4096

            def execute(code: tuple) -> None:
                import operator

                nonlocal remaining
                arithmetic = {
                    "add": operator.add,
                    "sub": operator.sub,
                    "mul": operator.mul,
                    "div": operator.truediv,
                }
                comparisons = {
                    "eq": operator.eq,
                    "ne": operator.ne,
                    "lt": operator.lt,
                    "le": operator.le,
                    "gt": operator.gt,
                    "ge": operator.ge,
                }
                for token in code:
                    remaining -= 1
                    if remaining < 0:
                        raise ValueError("PDF calculator execution limit exceeded.")
                    if isinstance(token, (int, float, tuple)):
                        stack.append(token)
                    elif token in arithmetic:
                        b, a = pop_number(), pop_number()
                        stack.append(arithmetic[token](a, b))
                    elif token in comparisons:
                        b, a = pop_number(), pop_number()
                        stack.append(comparisons[token](a, b))
                    elif token == "cvr":
                        stack.append(float(pop_number()))
                    elif token == "cvi":
                        stack.append(int(pop_number()))
                    elif token == "neg":
                        stack.append(-pop_number())
                    elif token == "abs":
                        stack.append(abs(pop_number()))
                    elif token == "dup":
                        stack.append(stack[-1])
                    elif token == "exch":
                        stack[-1], stack[-2] = stack[-2], stack[-1]
                    elif token == "pop":
                        stack.pop()
                    elif token == "index":
                        index = pop_integer()
                        if not 0 <= index < len(stack):
                            raise ValueError("Invalid calculator stack index.")
                        stack.append(stack[-1 - index])
                    elif token == "copy":
                        count = pop_integer()
                        if not 0 <= count <= len(stack):
                            raise ValueError("Invalid calculator copy count.")
                        if count:
                            stack.extend(stack[-count:])
                    elif token == "roll":
                        shift, count = pop_integer(), pop_integer()
                        if not 0 <= count <= len(stack):
                            raise ValueError("Invalid calculator roll count.")
                        if count:
                            shift %= count
                            if shift:
                                stack[-count:] = stack[-shift:] + stack[-count:-shift]
                    elif token in ("if", "ifelse"):
                        otherwise = stack.pop() if token == "ifelse" else ()
                        branch = stack.pop()
                        condition = stack.pop()
                        if (
                            not isinstance(condition, bool)
                            or not isinstance(branch, tuple)
                            or not isinstance(otherwise, tuple)
                        ):
                            raise ValueError("Invalid calculator conditional.")
                        execute(branch if condition else otherwise)
                    elif token in ("true", "false"):
                        stack.append(token == "true")
                    else:
                        raise ValueError("Unsupported PDF calculator operator.")
                    if len(stack) > 128:
                        raise ValueError("PDF calculator stack is too large.")

            def pop_integer() -> int:
                value = pop_number()
                if type(value) is not int:
                    raise ValueError("Expected an integer calculator operand.")
                return int(value)

            def pop_number() -> float:
                value = stack.pop()
                if type(value) not in (int, float) or not math.isfinite(value):
                    raise ValueError("Invalid calculator operand.")
                return value

            try:
                execute(procedure)
                if not all(
                    type(value) in (int, float) and math.isfinite(value)
                    for value in stack
                ):
                    raise ValueError("Invalid PDF calculator result.")
                return [float(value) for value in stack]
            except (ArithmeticError, IndexError, TypeError) as error:
                raise ValueError("Invalid PDF calculator operation.") from error

        return evaluate

    def __get_ccitt_group4_bitmap(
        self, *, payload: object, source: stream, stencil: bool = False
    ) -> typing.Any:
        """Decode a Group 4 image or stencil to opaque black and white pixels."""
        from PIL import Image  # type: ignore[import-not-found]
        from struct import pack
        import io

        xobject = source
        if (
            xobject.get("Subtype") != "Image"
            or xobject.get("Filter") not in ("CCITTFaxDecode", ["CCITTFaxDecode"])
            or xobject.get("BitsPerComponent") != 1
            or bool(xobject.get("ImageMask", False)) != stencil
            or xobject.get("Mask") is not None
            or xobject.get("SMask") is not None
        ):
            return None

        space = xobject.get("ColorSpace")
        if (
            not stencil
            and space != "DeviceGray"
            and not (
                isinstance(space, list)
                and len(space) == 2
                and space[0] == "ICCBased"
                and isinstance(space[1], stream)
                and space[1].get("N") == 1
            )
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

    def __get_ccitt_group4_image(self) -> typing.Any:
        """Decode a standalone, unmasked, grayscale Group 4 XObject."""
        source = self.__get_image_xobject()
        if source is None:
            return None
        return self.__get_ccitt_group4_bitmap(payload=self.get_image(), source=source)

    def __get_ccitt_group4_stencil(self) -> typing.Any:
        """Decode a Group 4 stencil as a black silhouette with transparent cutouts.

        The rendering color is not part of ImageEvent; the opaque black pixels
        represent the stencil coverage rather than the original paint color.
        """
        from PIL import Image  # type: ignore[import-not-found]

        source = self.__get_image_xobject()
        if source is None or not source.get("ImageMask", False):
            return None
        bitmap = self.__get_ccitt_group4_bitmap(
            payload=self.get_image(), source=source, stencil=True
        )
        if bitmap is None:
            return None
        with bitmap:
            with bitmap.convert("L") as gray:
                with gray.point(list(range(255, -1, -1))) as alpha:
                    image = Image.new("RGBA", bitmap.size, (0, 0, 0, 0))
                    image.putalpha(alpha)
                    return image

    @staticmethod
    def __get_color_channels(space: object) -> int | None:
        """Return the number of components for supported base color spaces."""
        if space == "DeviceGray":
            return 1
        if space == "DeviceRGB":
            return 3
        if space == "DeviceCMYK":
            return 4
        if isinstance(space, list) and len(space) >= 4:
            if space[0] == "Separation" and isinstance(space[1], str):
                return 1
            if (
                space[0] == "DeviceN"
                and isinstance(space[1], list)
                and 0 < len(space[1]) <= 16
                and all(isinstance(component, str) for component in space[1])
            ):
                return len(space[1])
        if isinstance(space, list) and len(space) == 2:
            if space[0] == "CalRGB":
                return 3
            if space[0] == "ICCBased" and isinstance(space[1], stream):
                n = space[1].get("N")
                if isinstance(n, int) and n in (1, 3, 4):
                    return n
        return None

    def __get_color_image(
        self,
        *,
        data: bytes,
        intent: str = "RelativeColorimetric",
        size: tuple[int, int],
        space: object,
    ) -> typing.Any:
        """Convert device, ICCBased, or D65 CalRGB samples into RGBA."""
        from io import BytesIO
        import math
        from PIL import Image  # type: ignore[import-not-found]

        channels = self.__get_color_channels(space)
        if channels is None:
            return None
        if isinstance(space, list) and space[0] in ("Separation", "DeviceN"):
            return self.__get_spot_color_image(
                data=data, intent=intent, size=size, space=space
            )
        mode = {1: "L", 3: "RGB", 4: "CMYK"}[channels]
        with Image.frombytes(mode, size, data) as image:
            if isinstance(space, str):
                return image.convert("RGBA")
            assert isinstance(space, list)
            if space[0] == "ICCBased":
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
                if intent not in intents:
                    return None
                profile = space[1]
                if profile.get("Range") not in (None, [0, 1] * channels):
                    return None
                icc = self.__read_raw_or_flate(
                    max_bytes=4 * 1024 * 1024,
                    payload=profile.get("Bytes"),
                    source=profile,
                )
                if icc is None:
                    return None
                try:
                    with BytesIO(icc) as profile_file:
                        converted = ImageCms.profileToProfile(
                            image,
                            ImageCms.getOpenProfile(profile_file),
                            ImageCms.createProfile("sRGB"),
                            outputMode="RGB",
                            renderingIntent=intents[intent],
                        )
                    if converted is None:
                        return None
                    with converted:
                        return converted.convert("RGBA")
                except ImageCms.PyCMSError:
                    return None

            # CalRGB's samples are raised to Gamma, then transformed to XYZ.
            # Only D65 (sRGB's white point) and a zero black point are supported.
            params = space[1]
            if not isinstance(params, dict):
                return None
            white = params.get("WhitePoint")
            gamma = params.get("Gamma", [1, 1, 1])
            matrix = params.get("Matrix", [1, 0, 0, 0, 1, 0, 0, 0, 1])
            if (
                not isinstance(white, list)
                or len(white) != 3
                or any(
                    not isinstance(v, (int, float)) or not math.isfinite(v)
                    for v in white
                )
                or any(abs(v - e) > 0.002 for v, e in zip(white, [0.95047, 1, 1.08883]))
                or params.get("BlackPoint") not in (None, [0, 0, 0])
                or not isinstance(gamma, list)
                or len(gamma) != 3
                or any(
                    not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0
                    for v in gamma
                )
                or not isinstance(matrix, list)
                or len(matrix) != 9
                or any(
                    not isinstance(v, (int, float)) or not math.isfinite(v)
                    for v in matrix
                )
            ):
                return None

            # XYZ to linear sRGB; then apply the standard sRGB transfer curve.
            def encode(v: float) -> int:
                v = min(1.0, max(0.0, v))
                return round(
                    255
                    * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)
                )

            # Precompute the gamma curves for the three source channels.
            curves = [[(i / 255) ** g for i in range(256)] for g in gamma]
            rgb = bytearray()
            for offset in range(0, len(data), 3):
                a, b, c = (curves[i][data[offset + i]] for i in range(3))
                x = matrix[0] * a + matrix[3] * b + matrix[6] * c
                y = matrix[1] * a + matrix[4] * b + matrix[7] * c
                z = matrix[2] * a + matrix[5] * b + matrix[8] * c
                rgb.extend(
                    (
                        encode(3.2404542 * x - 1.5371385 * y - 0.4985314 * z),
                        encode(-0.9692660 * x + 1.8760108 * y + 0.0415560 * z),
                        encode(0.0556434 * x - 0.2040259 * y + 1.0572252 * z),
                    )
                )
            with Image.frombytes("RGB", size, bytes(rgb)) as converted:
                return converted.convert("RGBA")

    def __get_extended_alpha(
        self, *, source: stream, size: tuple[int, int]
    ) -> typing.Any:
        """Decode an explicit stencil or a same-sized grayscale soft mask."""
        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        mask = source.get("SMask")
        if mask is not None:
            if (
                not isinstance(mask, stream)
                or mask.get("ColorSpace") != "DeviceGray"
                or self.__get_pixel_dimensions(source=mask) != size
                or mask.get("Matte") is not None
                or mask.get("SMask") is not None
                or mask.get("Mask") is not None
                or mask.get("ImageMask", False)
            ):
                raise ValueError("Unsupported soft mask.")
            bits = mask.get("BitsPerComponent")
            if bits not in (1, 2, 4, 8):
                raise ValueError("Unsupported soft mask bit depth.")
            if mask.get("Filter") in ("DCTDecode", ["DCTDecode"]):
                payload = mask.get("Bytes")
                if (
                    bits != 8
                    or mask.get("DecodeParms") not in (None, {}, [None])
                    or not isinstance(payload, (bytes, bytearray))
                ):
                    raise ValueError("Unsupported JPEG soft mask.")
                with Image.open(BytesIO(payload), formats=("JPEG",)) as jpeg:
                    if jpeg.mode != "L" or jpeg.size != size:
                        raise ValueError(
                            "JPEG soft mask dimensions or mode do not match."
                        )
                    samples = jpeg.tobytes()
            else:
                samples = self.__read_image_samples(
                    bits=bits,
                    channels=1,
                    height=size[1],
                    payload=mask.get("Bytes"),
                    source=mask,
                    width=size[0],
                )
            data = self.__scale_samples(
                bits=bits, channels=1, data=samples, decode=mask.get("Decode")
            )
            return Image.frombytes("L", size, data)

        mask = source.get("Mask")
        if mask is None:
            return None
        if (
            not isinstance(mask, stream)
            or self.__get_pixel_dimensions(source=mask) != size
        ):
            raise ValueError("Unsupported explicit mask.")
        if mask.get("Filter") in (None, "FlateDecode", ["FlateDecode"]):
            return self.__get_stencil_alpha(source=mask, payload=mask.get("Bytes"))
        bitmap = self.__get_ccitt_group4_bitmap(
            payload=mask.get("Bytes"), source=mask, stencil=True
        )
        if bitmap is None:
            raise ValueError("Unsupported explicit mask.")
        with bitmap:
            with bitmap.convert("L") as gray:
                return gray.point(list(range(255, -1, -1)))

    def __get_extended_indexed_image(self) -> typing.Any:
        """Decode packed Indexed samples, including ICCBased and CalRGB palettes."""
        from PIL import Image  # type: ignore[import-not-found]
        from borb.pdf.primitives import hexstr

        source = self.__get_image_xobject()
        if source is None or source.get("ImageMask", False):
            return None
        space = source.get("ColorSpace")
        bits = source.get("BitsPerComponent")
        if (
            not isinstance(space, list)
            or len(space) != 4
            or space[0] != "Indexed"
            or bits not in (1, 2, 4, 8)
        ):
            return None
        base, hival, lookup = space[1:]
        channels = self.__get_color_channels(base)
        size = self.__get_pixel_dimensions(source=source)
        if (
            channels is None
            or size is None
            or not isinstance(hival, int)
            or not 0 <= hival <= 255
        ):
            return None
        max_value = (1 << bits) - 1
        decode = source.get("Decode", [0, max_value])
        if decode not in ([0, max_value], [max_value, 0]):
            return None
        if isinstance(lookup, stream):
            palette = self.__read_image_samples(
                allow_trailing_eol=True,
                bits=8,
                channels=channels,
                height=1,
                payload=lookup.get("Bytes"),
                source=lookup,
                width=hival + 1,
            )
        elif isinstance(lookup, hexstr):
            palette = lookup.to_bytes()
        elif isinstance(lookup, str):
            palette = lookup.encode("latin-1")
        elif isinstance(lookup, (bytes, bytearray)):
            palette = bytes(lookup)
        else:
            return None
        if len(palette) != (hival + 1) * channels:
            return None
        palette_image = self.__get_color_image(
            data=palette,
            intent=source.get("Intent", "RelativeColorimetric"),
            size=(hival + 1, 1),
            space=base,
        )
        if palette_image is None:
            return None
        with palette_image:
            with palette_image.convert("RGB") as rgb:
                colors = rgb.tobytes()

        indices = self.__read_image_samples(
            bits=bits,
            channels=1,
            height=size[1],
            payload=self.get_image(),
            source=source,
            width=size[0],
        )
        if decode == [max_value, 0]:
            indices = bytes(max_value - i for i in indices)
        indices = indices.translate(bytes(min(i, hival) for i in range(256)))

        with Image.frombytes("P", size, indices) as indexed:
            indexed.putpalette(colors, rawmode="RGB")
            result = indexed.convert("RGBA")
        alpha = self.__get_extended_alpha(source=source, size=size)
        if alpha is not None:
            with alpha:
                result.putalpha(alpha)
        return result

    def __get_extended_sample_image(self) -> typing.Any:
        """Decode packed device samples and ICC images with predictors or masks."""
        source = self.__get_image_xobject()
        if source is None or source.get("ImageMask", False):
            return None
        space = source.get("ColorSpace")
        bits = source.get("BitsPerComponent")
        size = self.__get_pixel_dimensions(source=source)
        channels = self.__get_color_channels(space)
        if bits not in (1, 2, 4, 8) or size is None or channels is None:
            return None
        samples = self.__read_image_samples(
            bits=bits,
            channels=channels,
            height=size[1],
            payload=self.get_image(),
            source=source,
            width=size[0],
        )
        data = self.__scale_samples(
            bits=bits, channels=channels, data=samples, decode=source.get("Decode")
        )
        result = self.__get_color_image(
            data=data,
            intent=source.get("Intent", "RelativeColorimetric"),
            size=size,
            space=space,
        )
        if result is None:
            return None
        alpha = self.__get_extended_alpha(source=source, size=size)
        if alpha is not None:
            with alpha:
                result.putalpha(alpha)
        return result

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
            raise ValueError("Unexpected RGB sample count.")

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
            raise ValueError("Could not apply the embedded RGB profile.") from exc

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
                raise ValueError("Invalid Flate image sample data.")
            if predictor == 1:
                return raw
            if any(raw[row] > 4 for row in range(0, expected, stride)):
                raise ValueError("Invalid PNG row filter.")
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

    def __get_flate_stencil(self) -> typing.Any:
        """Decode a raw or Flate stencil to black pixels and coverage alpha."""
        from PIL import Image  # type: ignore[import-not-found]

        source = self.__get_image_xobject()
        if (
            source is None
            or not source.get("ImageMask", False)
            or source.get("Filter") not in (None, "FlateDecode", ["FlateDecode"])
        ):
            return None
        with self.__get_stencil_alpha(source=source, payload=self.get_image()) as alpha:
            image = Image.new("RGBA", alpha.size, (0, 0, 0, 0))
            image.putalpha(alpha)
            return image

    def __get_flate_wrapped_jpeg_image(self) -> typing.Any:
        """Decode an unmasked RGB JPEG wrapped in Flate."""
        from io import BytesIO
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
                raise ValueError(
                    "Wrapped JPEG does not match the PDF image dictionary."
                )
            image.load()
            return image.convert("RGBA")

    def __get_image_directly(self) -> typing.Any:
        """Open a payload that Pillow recognizes as a standalone image."""
        import io
        from PIL import Image  # type: ignore[import-not-found]

        with Image.open(io.BytesIO(self.get_image())) as image:  # type: ignore[arg-type]
            image.load()
            return image.convert("RGBA")

    def __get_image_xobject(self) -> stream | None:
        """Resolve this event's image XObject from its original resource scope."""
        resources = self.__resources
        if not isinstance(resources, dict):
            return None
        xobjects = resources.get("XObject")
        if not isinstance(xobjects, dict):
            return None
        obj = xobjects.get(self.get_xobject_resource_name())
        if not isinstance(obj, stream) or obj.get("Subtype") != "Image":
            return None
        return obj

    def __get_indexed_cmyk_image(self) -> typing.Optional[typing.Any]:
        """Decode a Flate-compressed Indexed image with a DeviceCMYK palette."""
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
            raise ValueError("Invalid indexed image samples.")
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
            raise ValueError("Image exceeds the Pillow pixel limit.")
        return width, height

    def __get_png_predictor_image(self) -> typing.Any:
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

    def __get_sampled_function(
        self, function: stream, outputs: int
    ) -> typing.Callable[[tuple[float, ...]], list[float]]:
        """Read a one-dimensional linear PDF Type 0 sampled function."""
        import math

        sizes = function.get("Size")
        domain = function.get("Domain")
        ranges = function.get("Range")
        bits = function.get("BitsPerSample")
        if (
            not isinstance(sizes, list)
            or len(sizes) != 1
            or not isinstance(sizes[0], int)
            or not 1 <= sizes[0] <= 65536
            or not isinstance(domain, list)
            or len(domain) != 2
            or domain[0] >= domain[1]
            or not isinstance(ranges, list)
            or len(ranges) != outputs * 2
            or bits not in (8, 16)
            or function.get("Order", 1) != 1
        ):
            raise ValueError("Unsupported sampled tint function.")
        count = sizes[0]
        encode = function.get("Encode", [0, count - 1])
        decode = function.get("Decode", ranges)
        if (
            not isinstance(encode, list)
            or not isinstance(decode, list)
            or len(encode) != 2
            or len(decode) != outputs * 2
            or not all(
                isinstance(v, (int, float)) and math.isfinite(v)
                for v in encode + decode
            )
        ):
            raise ValueError("Invalid sampled function ranges.")
        raw = self.__read_raw_or_flate(
            max_bytes=count * outputs * (bits // 8),
            payload=function.get("Bytes"),
            source=function,
        )
        if raw is None or len(raw) != count * outputs * (bits // 8):
            raise ValueError("Invalid sampled tint data.")
        step = bits // 8
        samples = [
            int.from_bytes(raw[i : i + step], "big") / ((1 << bits) - 1)
            for i in range(0, len(raw), step)
        ]

        def evaluate(values: tuple[float, ...]) -> list[float]:
            x = (values[0] - domain[0]) / (domain[1] - domain[0])
            position = min(count - 1, max(0.0, encode[0] + x * (encode[1] - encode[0])))
            low, high = math.floor(position), math.ceil(position)
            fraction = position - low
            return [
                decode[2 * i]
                + (
                    samples[low * outputs + i] * (1 - fraction)
                    + samples[high * outputs + i] * fraction
                )
                * (decode[2 * i + 1] - decode[2 * i])
                for i in range(outputs)
            ]

        return evaluate

    def __get_spot_color_image(
        self, *, data: bytes, intent: str, size: tuple[int, int], space: list
    ) -> typing.Any:
        """Evaluate a Separation or DeviceN tint transform into its alternate space."""
        import functools
        import math

        channels = self.__get_color_channels(space)
        alternate = space[2]
        outputs = self.__get_color_channels(alternate)
        function = space[3]
        if (
            channels is None
            or outputs is None
            or (
                isinstance(alternate, list)
                and alternate[0] in ("Separation", "DeviceN")
            )
            or not isinstance(function, dict)
            or len(data) != size[0] * size[1] * channels
        ):
            return None
        domain = function.get("Domain")
        ranges = function.get("Range")
        if (
            not isinstance(domain, list)
            or len(domain) != 2 * channels
            or not isinstance(ranges, list)
            or len(ranges) != 2 * outputs
            or not all(
                isinstance(v, (int, float)) and math.isfinite(v)
                for v in domain + ranges
            )
            or any(domain[i] >= domain[i + 1] for i in range(0, len(domain), 2))
            or any(ranges[i] > ranges[i + 1] for i in range(0, len(ranges), 2))
        ):
            return None
        function_type = function.get("FunctionType")
        if function_type == 0 and channels == 1 and isinstance(function, stream):
            evaluate = self.__get_sampled_function(function, outputs)
        elif function_type == 4 and isinstance(function, stream):
            program = self.__read_raw_or_flate(
                max_bytes=65536, payload=function.get("Bytes"), source=function
            )
            if program is None:
                return None
            evaluate = self.__get_calculator_function(program)
        else:
            return None

        @functools.lru_cache(maxsize=4096)
        def convert(tints: bytes) -> bytes:
            values = tuple(
                min(domain[2 * i + 1], max(domain[2 * i], tint / 255))
                for i, tint in enumerate(tints)
            )
            result = evaluate(values)
            if len(result) != outputs or not all(math.isfinite(v) for v in result):
                raise ValueError("Tint function returned an invalid color.")
            return bytes(
                round(
                    255
                    * min(1.0, max(0.0, min(ranges[2 * i + 1], max(ranges[2 * i], v))))
                )
                for i, v in enumerate(result)
            )

        converted = bytearray()
        for offset in range(0, len(data), channels):
            converted.extend(convert(data[offset : offset + channels]))
        return self.__get_color_image(
            data=bytes(converted), intent=intent, size=size, space=alternate
        )

    def __get_stencil_alpha(self, *, source: stream, payload: object) -> typing.Any:
        """Decode a packed one-bit stencil into an alpha mask."""
        from PIL import Image  # type: ignore[import-not-found]

        size = self.__get_pixel_dimensions(source=source)
        if (
            size is None
            or not source.get("ImageMask", False)
            or source.get("BitsPerComponent", 1) != 1
            or source.get("SMask") is not None
            or source.get("Mask") is not None
            or source.get("Decode") not in (None, [0, 1], [1, 0])
        ):
            raise ValueError("Unsupported image stencil.")
        # Some writers append a line ending after the packed stencil rows.
        # Accept that exact padding, but not additional sample data.
        samples = self.__read_image_samples(
            allow_trailing_eol=True,
            bits=1,
            channels=1,
            height=size[1],
            payload=payload,
            source=source,
            width=size[0],
        )
        data = self.__scale_samples(
            bits=1, channels=1, data=samples, decode=source.get("Decode")
        )
        return Image.frombytes("L", size, data.translate(bytes(range(255, -1, -1))))

    @staticmethod
    def __inflate_limited(*, max_bytes: int, payload: bytes | bytearray) -> bytes:
        """Inflate a complete zlib stream, with a cap on decoded bytes."""
        import zlib

        decoder = zlib.decompressobj()
        data = decoder.decompress(payload, max_bytes + 1)
        if len(data) > max_bytes or not decoder.eof:
            raise ValueError("Truncated or oversized Flate stream.")
        return data

    @staticmethod
    def __read_ascii85_payload(*, payload: object) -> bytes:
        """Remove an ASCII85 wrapper from a PDF stream."""
        from borb.pdf.visitor.read.compression.ascii85_decode import ASCII85Decode

        if not isinstance(payload, (bytes, bytearray)) or not payload:
            raise ValueError("Invalid ASCII85 payload.")
        try:
            return ASCII85Decode.decode(bytes(payload))
        except (ValueError, IndexError) as error:
            raise ValueError("Invalid ASCII85 payload.") from error

    def __read_image_samples(
        self,
        *,
        allow_trailing_eol: bool = False,
        bits: int,
        channels: int,
        height: int,
        payload: object,
        source: stream,
        width: int,
    ) -> bytes:
        """Read byte-aligned rows and unpack 1-, 2-, 4- or 8-bit image samples."""
        if not isinstance(payload, (bytes, bytearray)):
            raise ValueError("Invalid image payload.")
        filters = source.get("Filter")
        filters = filters if isinstance(filters, list) else [filters] if filters else []
        params = source.get("DecodeParms") or {}
        if isinstance(params, list):
            params = params[-1] or {} if params else {}
        if not isinstance(params, dict):
            raise ValueError("Invalid image decode parameters.")
        if filters and filters[0] == "ASCII85Decode":
            payload = self.__read_ascii85_payload(payload=payload)
            filters = filters[1:]
        if filters not in ([], ["FlateDecode"]):
            raise ValueError("Unsupported image sample filter.")
        predictor = params.get("Predictor", 1)
        if predictor != 1 and (
            params.get("Columns", 1) != width
            or params.get("Colors", 1) != channels
            or params.get("BitsPerComponent", 8) != bits
        ):
            raise ValueError("Image predictor dimensions do not match samples.")
        stride = (width * channels * bits + 7) // 8
        if predictor not in (1, 2, 10, 11, 12, 13, 14, 15) or (
            predictor == 2 and bits != 8
        ):
            raise ValueError("Unsupported image predictor.")
        expected = (stride + int(predictor >= 10)) * height
        # Some Indexed lookup streams include a final CR or LF. Accept only
        # that exact surplus; never truncate arbitrary oversized pixel data.
        max_bytes = expected + (2 if allow_trailing_eol and predictor == 1 else 0)
        raw = (
            self.__inflate_limited(max_bytes=max_bytes, payload=payload)
            if filters
            else bytes(payload)
        )
        if (
            allow_trailing_eol
            and predictor == 1
            and raw[expected:] in (b"\r", b"\n", b"\r\n")
        ):
            raw = raw[:expected]
        if len(raw) != expected:
            raise ValueError("Unexpected image sample count.")

        # TIFF predictor 2 stores differences between neighboring samples.
        if predictor == 2:
            decoded = bytearray(raw)
            for row in range(0, expected, stride):
                for i in range(row + channels, row + stride):
                    decoded[i] = (decoded[i] + decoded[i - channels]) & 255
            raw = bytes(decoded)

        # PNG predictors prepend one filter byte to each scanline.
        if predictor >= 10:
            bpp = max(1, (channels * bits + 7) // 8)
            previous = bytearray(stride)
            decoded = bytearray()
            for offset in range(0, expected, stride + 1):
                filter_type = raw[offset]
                if filter_type > 4 or (
                    predictor != 15 and filter_type != predictor - 10
                ):
                    raise ValueError("Unexpected PNG row filter.")
                row_data = bytearray(raw[offset + 1 : offset + 1 + stride])
                if filter_type:
                    for i in range(stride):
                        a = row_data[i - bpp] if i >= bpp else 0
                        b = previous[i]
                        c = previous[i - bpp] if i >= bpp else 0
                        if filter_type == 1:
                            factor = a
                        elif filter_type == 2:
                            factor = b
                        elif filter_type == 3:
                            factor = (a + b) // 2
                        else:
                            p = a + b - c
                            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                            factor = (
                                a if pa <= pb and pa <= pc else b if pb <= pc else c
                            )
                        row_data[i] = (row_data[i] + factor) & 255
                decoded.extend(row_data)
                previous = row_data
            raw = bytes(decoded)

        if bits == 8:
            return raw
        # The final byte of a row may contain padding bits; never treat them
        # as pixels. Map each input byte to its unpacked samples.
        max_value = (1 << bits) - 1
        table = [
            bytes((b >> shift) & max_value for shift in range(8 - bits, -1, -bits))
            for b in range(256)
        ]
        return b"".join(
            b"".join(table[b] for b in raw[offset : offset + stride])[
                : width * channels
            ]
            for offset in range(0, len(raw), stride)
        )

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
            raise ValueError("Unexpected Indexed palette length.")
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
                raise ValueError("Oversized raw stream.")
            data = bytes(payload)
        elif filter_name in ("FlateDecode", ["FlateDecode"]):
            data = self.__inflate_limited(max_bytes=max_bytes, payload=payload)
        else:
            return None
        if exact_bytes is not None and len(data) != exact_bytes:
            raise ValueError("Unexpected decoded stream length.")
        return data

    @staticmethod
    def __scale_samples(
        *, bits: int, channels: int, data: bytes, decode: object
    ) -> bytes:
        """Apply component Decode ranges and normalize samples to eight bits."""
        if decode is None:
            decode = [0, 1] * channels
        if (
            not isinstance(decode, list)
            or len(decode) != 2 * channels
            or any(not isinstance(x, (int, float)) or not 0 <= x <= 1 for x in decode)
        ):
            raise ValueError("Unsupported image Decode range.")
        if bits == 8 and decode == [0, 1] * channels:
            return data
        scale = (1 << bits) - 1
        tables = [
            bytes(
                round(
                    255
                    * (decode[c * 2] + (decode[c * 2 + 1] - decode[c * 2]) * i / scale)
                )
                for i in range(scale + 1)
            )
            for c in range(channels)
        ]
        if channels == 1:
            return data.translate(tables[0] + bytes(256 - len(tables[0])))
        return bytes(tables[i % channels][v] for i, v in enumerate(data))

    #
    # PUBLIC
    #

    def get_height(self) -> float:
        """Return the displayed image height in user space."""
        return self.__height

    def get_image(self) -> PDFType:
        """Return the stored image payload without decoding it."""
        return self.__image

    def get_image_as_pil_image(self) -> typing.Any:
        """Decode the stored payload into a new Pillow RGBA image.

        A standalone stencil is returned as black pixels with its coverage
        represented by alpha; the event does not contain its paint color.

        :raises ImportError: If Pillow is not installed.
        :raises PIL.UnidentifiedImageError: If no decoder accepts the payload.
        """
        import zlib

        from PIL import UnidentifiedImageError  # type: ignore[import-not-found]

        payload = self.get_image()
        if not isinstance(payload, (bytes, bytearray)):
            raise UnidentifiedImageError(
                "The image payload must be bytes or a bytearray."
            )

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
            self.__get_extended_indexed_image,
            self.__get_extended_sample_image,
            self.__get_cal_rgb_jpeg_image,
            self.__get_ccitt_group4_stencil,
            self.__get_flate_stencil,
        ):
            try:
                decoded = decode()
            except (OSError, ValueError, zlib.error):
                continue

            if decoded is not None:
                return decoded

        raise UnidentifiedImageError(
            "Could not decode the PDF image with the available decoders."
        )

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
