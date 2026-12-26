#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define image events and their Pillow decoding methods."""

import typing

from borb.pdf.page import Page
from borb.pdf.primitives import PDFType, name, stream
from borb.pdf.toolkit.event import Event
from borb.pdf.visitor.read.compression.decode_stream import decode_stream


class ImageEvent(Event):
    """Image payload and placement emitted while interpreting a PDF page.

    The private decoders each handle a specific variant of image data. They
    return None when their variant does not apply, allowing the next decoder
    to try. All successful decoders return a Pillow RGBA image.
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

    def __get_cal_rgb_jpeg_image(self) -> typing.Any:
        """Decode an ASCII85-wrapped CalRGB JPEG using its calibration."""
        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        source = self.__get_image_xobject()
        # Without an image XObject there are no PDF decoding parameters.
        if source is None:
            return None

        # This decoder handles JPEG data wrapped in ASCII85.
        if source.get("Filter") != ["ASCII85Decode", "DCTDecode"]:
            return None

        # CalRGB conversion here expects eight-bit samples.
        if source.get("BitsPerComponent") != 8:
            return None

        # A stencil describes coverage rather than RGB samples.
        if source.get("ImageMask", False):
            return None

        # Explicit masks require a different decoder.
        if source.get("Mask") is not None:
            return None

        # Soft masks require a different decoder.
        if source.get("SMask") is not None:
            return None

        # Only the default RGB sample ranges are supported here.
        if source.get("Decode") not in (None, [0, 1] * 3):
            return None
        space = source.get("ColorSpace")
        # CalRGB is represented by a two-element color space array.
        if not isinstance(space, list) or len(space) != 2:
            return None

        # Other color spaces require a different conversion.
        if space[0] != "CalRGB":
            return None
        size = self.__get_pixel_dimensions(source=source)
        if size is None:
            return None
        payload = self.__read_ascii85_payload(payload=self.get_image())
        with Image.open(BytesIO(payload), formats=("JPEG",)) as image:
            # The JPEG must yield three color channels for CalRGB conversion.
            if image.mode != "RGB":
                return None

            # Its pixel dimensions must agree with the PDF dictionary.
            if image.size != size:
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
        # Limit the number of tokens in the calculator program.
        if len(tokens) > 1024:
            raise ValueError("Invalid PDF calculator function.")

        # An empty program has no procedure to execute.
        if not tokens:
            raise ValueError("Invalid PDF calculator function.")

        # The outer procedure must be enclosed in braces.
        if tokens[0] != "{" or tokens[-1] != "}":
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
        # All opened procedure blocks must have been closed.
        if len(blocks) != 1:
            raise ValueError("Invalid PDF calculator procedure.")

        # There must be exactly one top-level procedure.
        if len(blocks[0]) != 1:
            raise ValueError("Invalid PDF calculator procedure.")

        # The top-level value must be executable code, not a number.
        if not isinstance(blocks[0][0], tuple):
            raise ValueError("Invalid PDF calculator procedure.")
        procedure = blocks[0][0]

        def evaluate(values: tuple[float, ...]) -> list[float]:
            """Evaluate the parsed procedure with the supplied tint components."""
            stack: list[typing.Any] = list(values)
            remaining = 4096

            def execute(code: tuple) -> None:
                """Execute a procedure on the shared operand stack."""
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
                        # The right-hand operand is on top of the stack.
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
                        # Procedures are literal stack values until a
                        # conditional operator selects one for execution.
                        otherwise = stack.pop() if token == "ifelse" else ()
                        branch = stack.pop()
                        condition = stack.pop()
                        # The conditional operator requires a boolean condition.
                        if not isinstance(condition, bool):
                            raise ValueError("Invalid calculator conditional.")

                        # The true branch must be a procedure.
                        if not isinstance(branch, tuple):
                            raise ValueError("Invalid calculator conditional.")

                        # The false branch must also be a procedure.
                        if not isinstance(otherwise, tuple):
                            raise ValueError("Invalid calculator conditional.")
                        execute(branch if condition else otherwise)
                    elif token in ("true", "false"):
                        stack.append(token == "true")
                    else:
                        raise ValueError("Unsupported PDF calculator operator.")
                    if len(stack) > 128:
                        raise ValueError("PDF calculator stack is too large.")

            def pop_integer() -> int:
                """Read an integer operand for a stack indexing operation."""
                value = pop_number()
                if type(value) is not int:
                    raise ValueError("Expected an integer calculator operand.")
                return int(value)

            def pop_number() -> float:
                """Read a finite numeric operand from the stack."""
                value = stack.pop()
                # Arithmetic operands must be numbers, not booleans or procedures.
                if type(value) not in (int, float):
                    raise ValueError("Invalid calculator operand.")

                # Non-finite values cannot participate in color calculations.
                if not math.isfinite(value):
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
        # Only image XObjects contain fax-compressed pixel data here.
        if xobject.get("Subtype") != "Image":
            return None

        # Group 4 data must use the CCITTFaxDecode filter.
        if xobject.get("Filter") not in ("CCITTFaxDecode", ["CCITTFaxDecode"]):
            return None

        # Fax samples are one bit per pixel.
        if xobject.get("BitsPerComponent") != 1:
            return None

        # Do not confuse stencil coverage with grayscale pixel values.
        if bool(xobject.get("ImageMask", False)) != stencil:
            return None

        # Explicit masks are handled separately.
        if xobject.get("Mask") is not None:
            return None

        # Soft masks are handled separately.
        if xobject.get("SMask") is not None:
            return None

        space = xobject.get("ColorSpace")
        # A stencil has no color space. A fax bitmap must be grayscale,
        # either DeviceGray or a one-component ICCBased color space.
        if not stencil and space != "DeviceGray":
            if not isinstance(space, list):
                return None
            if len(space) != 2:
                return None
            if space[0] != "ICCBased":
                return None
            if not isinstance(space[1], stream):
                return None
            if space[1].get("N") != 1:
                return None

        params = xobject.get("DecodeParms") or {}
        if isinstance(params, list) and len(params) == 1:
            params = params[0] or {}
        if not isinstance(params, dict):
            return None
        k = params.get("K", 0)
        # The fax coding parameter must be an integer.
        if not isinstance(k, int):
            return None

        # Negative K selects Group 4 two-dimensional coding.
        if k >= 0:
            return None

        width, height = xobject.get("Width"), xobject.get("Height")
        # The TIFF wrapper requires integer pixel dimensions.
        if not isinstance(width, int) or not isinstance(height, int):
            return None
        # The TIFF width and height must fit unsigned 32-bit fields.
        if not 0 < width < 2**32 or not 0 < height < 2**32:
            return None

        # The number of encoded columns must match the image width.
        if params.get("Columns", 1728) != width:
            return None

        # An explicit row count must match the image height.
        if params.get("Rows", 0) not in (0, height):
            return None

        # This wrapper expects Group 4 data without end-of-line codes.
        if params.get("EndOfLine", False):
            return None

        # Damaged-row recovery is not supported by this wrapper.
        if params.get("DamagedRowsBeforeError", 0) != 0:
            return None

        decode = xobject.get("Decode", [0, 1])
        if decode not in ([0, 1], [1, 0]):
            return None

        # PDF BlackIs1 and a reversed Decode array each flip polarity.
        photometric = int(bool(params.get("BlackIs1", False)) ^ (decode == [1, 0]))
        # The TIFF strip must contain binary payload data.
        if not isinstance(payload, (bytes, bytearray)):
            return None

        # The strip byte count must fit a nonzero unsigned 32-bit field.
        if not 0 < len(payload) < 2**32:
            return None

        # TIFF Group 4 does not pad each scanline to a byte boundary.
        # Remove PDF-specific alignment bits before wrapping the payload.
        if params.get("EncodedByteAlign", False):
            payload = ImageEvent.__get_unaligned_ccitt_payload(
                payload=bytes(payload), width=width, height=height
            )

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
        # A stencil needs an image XObject dictionary.
        if source is None:
            return None

        # Ordinary grayscale images are handled by the bitmap decoder.
        if not source.get("ImageMask", False):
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
        # All other supported color spaces are represented by arrays.
        if not isinstance(space, list):
            return None

        # Separation has one tint component; DeviceN has one per named colorant.
        if len(space) >= 4:
            if space[0] == "Separation" and isinstance(space[1], str):
                return 1
            if space[0] == "DeviceN":
                components = space[1]
                if not isinstance(components, list):
                    return None
                if not 0 < len(components) <= 16:
                    return None
                if not all(isinstance(component, str) for component in components):
                    return None
                return len(components)
            return None

        # The calibrated and ICCBased variants contain a name and parameters.
        if len(space) != 2:
            return None
        if space[0] == "CalRGB":
            return 3
        if space[0] == "ICCBased" and isinstance(space[1], stream):
            # N declares the number of source components in the ICC profile.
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
            # The white point must contain three XYZ components.
            if not isinstance(white, list) or len(white) != 3:
                return None

            # Color conversion requires finite numeric white-point components.
            if any(
                (not isinstance(v, (int, float)) or not math.isfinite(v) for v in white)
            ):
                return None

            # Only the D65 white point is supported by this conversion.
            if any((abs(v - e) > 0.002 for v, e in zip(white, [0.95047, 1, 1.08883]))):
                return None

            # The calibration assumes a zero black point.
            if params.get("BlackPoint") not in (None, [0, 0, 0]):
                return None

            # The three source channels each need a gamma value.
            if not isinstance(gamma, list) or len(gamma) != 3:
                return None

            # Gamma values must be finite and positive.
            if any(
                (
                    not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0
                    for v in gamma
                )
            ):
                return None

            # CalRGB uses a three-by-three conversion matrix.
            if not isinstance(matrix, list) or len(matrix) != 9:
                return None

            # All nine matrix entries must be finite numbers.
            if any(
                (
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
        """Decode an explicit stencil or a grayscale soft mask."""
        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        mask = source.get("SMask")
        if mask is not None:
            # A soft mask must be an image stream.
            if not isinstance(mask, stream):
                raise ValueError("Unsupported soft mask.")

            # Soft-mask samples represent grayscale opacity.
            if mask.get("ColorSpace") != "DeviceGray":
                raise ValueError("Unsupported soft mask.")

            # Matte correction is not implemented by this mask decoder.
            if mask.get("Matte") is not None:
                raise ValueError("Unsupported soft mask.")

            # A mask with another soft mask is not supported here.
            if mask.get("SMask") is not None:
                raise ValueError("Unsupported soft mask.")

            # A mask with an explicit mask is not supported here.
            if mask.get("Mask") is not None:
                raise ValueError("Unsupported soft mask.")

            # A stencil is not a continuous-opacity soft mask.
            if mask.get("ImageMask", False):
                raise ValueError("Unsupported soft mask.")
            # Decode the mask on its own sample grid before resizing it.
            mask_size = self.__get_pixel_dimensions(source=mask)
            if mask_size is None:
                raise ValueError("Invalid soft mask dimensions.")

            # Only the standard PDF sample depths are supported.
            bits = mask.get("BitsPerComponent")
            if bits not in (1, 2, 4, 8, 16):
                raise ValueError("Unsupported soft mask bit depth.")
            if mask.get("Filter") in ("DCTDecode", ["DCTDecode"]):
                payload = mask.get("Bytes")
                # This JPEG mask decoder requires eight-bit grayscale samples.
                if bits != 8:
                    raise ValueError("Unsupported JPEG soft mask.")

                # Additional JPEG decoding parameters are not supported here.
                if mask.get("DecodeParms") not in (None, {}, [None]):
                    raise ValueError("Unsupported JPEG soft mask.")

                # Pillow needs the compressed bytes.
                if not isinstance(payload, (bytes, bytearray)):
                    raise ValueError("Unsupported JPEG soft mask.")
                with Image.open(BytesIO(payload), formats=("JPEG",)) as jpeg:
                    # The JPEG must contain grayscale samples.
                    if jpeg.mode != "L":
                        raise ValueError(
                            "JPEG soft mask dimensions or mode do not match."
                        )

                    # The decoded JPEG must match the declared mask dimensions.
                    if jpeg.size != mask_size:
                        raise ValueError(
                            "JPEG soft mask dimensions or mode do not match."
                        )
                    samples = jpeg.tobytes()
            else:
                samples = self.__read_soft_mask_samples(
                    bits=bits, size=mask_size, source=mask
                )
            data = self.__scale_samples(
                bits=bits, channels=1, data=samples, decode=mask.get("Decode")
            )
            alpha = Image.frombytes("L", mask_size, data)
            if mask_size == size:
                return alpha

            # PDF soft masks occupy the same image space even when their
            # sample dimensions differ. Resample to the color image's grid.
            resampling = Image.Resampling.NEAREST
            if mask.get("Interpolate", False):
                resampling = Image.Resampling.BILINEAR
            with alpha:
                return alpha.resize(size, resample=resampling)

        mask = source.get("Mask")
        if mask is None:
            return None
        # An explicit image mask must be a stream.
        if not isinstance(mask, stream):
            raise ValueError("Unsupported explicit mask.")

        # This decoder expects the mask and image to share a pixel grid.
        if self.__get_pixel_dimensions(source=mask) != size:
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
        # An indexed image requires its XObject dictionary.
        if source is None:
            return None

        # Stencils use their own coverage decoder.
        if source.get("ImageMask", False):
            return None
        space = source.get("ColorSpace")
        bits = source.get("BitsPerComponent")
        # An Indexed color space must contain four entries.
        if not isinstance(space, list) or len(space) != 4:
            return None

        # This decoder requires an Indexed palette.
        if space[0] != "Indexed":
            return None

        # This decoder supports indices packed into one, two, four or eight bits.
        if bits not in (1, 2, 4, 8):
            return None
        base, hival, lookup = space[1:]
        channels = self.__get_color_channels(base)
        size = self.__get_pixel_dimensions(source=source)
        # The palette base color space must have a known channel count.
        if channels is None:
            return None

        # The image must have valid pixel dimensions.
        if size is None:
            return None

        # The highest palette index must be an integer.
        if not isinstance(hival, int):
            return None

        # PDF Indexed palettes contain at most 256 entries.
        if not 0 <= hival <= 255:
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
        # Sample decoding needs the XObject dictionary.
        if source is None:
            return None

        # Stencils are handled by the separate coverage decoder.
        if source.get("ImageMask", False):
            return None
        space = source.get("ColorSpace")
        bits = source.get("BitsPerComponent")
        size = self.__get_pixel_dimensions(source=source)
        channels = self.__get_color_channels(space)
        # This decoder supports packed samples of up to 16 bits per component.
        if bits not in (1, 2, 4, 8, 16):
            return None

        # Valid pixel dimensions are required to unpack the rows.
        if size is None:
            return None

        # The color space must have a supported channel count.
        if channels is None:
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
        # This variant requires a separate soft mask stream.
        if not isinstance(mask, stream):
            return None

        # Only a black matte is corrected by this decoder.
        if mask.get("Matte") != [0, 0, 0]:
            return None

        size = self.__get_pixel_dimensions(source=obj)
        if size is None:
            return None
        width, height = size
        pixels = width * height

        def read_plane(
            *, channels: int, payload: object, source: stream, space: str
        ) -> bytes | None:
            # Each plane must be an image XObject.
            if source.get("Subtype") != "Image":
                return None

            # This decoder expects Flate compression.
            if source.get("Filter") not in ("FlateDecode", ["FlateDecode"]):
                return None

            # The color space must match the requested plane.
            if source.get("ColorSpace") != space:
                return None

            # Both planes must use eight-bit samples.
            if source.get("BitsPerComponent") != 8:
                return None

            # The two planes must have matching pixel dimensions.
            if (source.get("Width"), source.get("Height")) != size:
                return None

            # Stencil coverage is not a continuous-opacity plane.
            if source.get("ImageMask", False):
                return None

            # Explicit masks are not supported in this path.
            if source.get("Mask") is not None:
                return None

            # Only the default decode ranges are supported.
            if source.get("Decode") not in (None, [0, 1] * channels):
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
        # The RGB plane must be decoded successfully.
        if color is None:
            return None

        # The grayscale opacity plane must be decoded successfully.
        if alpha is None:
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
        # This decoder needs an image XObject dictionary.
        if obj is None:
            return None

        # Only image streams have ICC pixel samples here.
        if obj.get("Subtype") != "Image":
            return None

        # This variant uses Flate compression only.
        if obj.get("Filter") not in ("FlateDecode", ["FlateDecode"]):
            return None

        # The ICC conversion expects eight-bit samples.
        if obj.get("BitsPerComponent") != 8:
            return None

        # Stencil samples represent coverage rather than ICC colors.
        if obj.get("ImageMask", False):
            return None

        # Explicit masks require separate processing.
        if obj.get("Mask") is not None:
            return None

        # Soft masks require separate processing.
        if obj.get("SMask") is not None:
            return None

        # Only default RGB decoding ranges are supported here.
        if obj.get("Decode") not in (None, [0, 1] * 3):
            return None

        space = obj.get("ColorSpace")
        # An ICCBased color space has two entries.
        if not isinstance(space, list) or len(space) != 2:
            return None

        # Only ICC profiles are handled by this decoder.
        if space[0] != "ICCBased":
            return None
        profile = space[1]
        # The ICC profile must be embedded in a stream.
        if not isinstance(profile, stream):
            return None

        # This variant supports three-component ICC profiles.
        if profile.get("N") != 3:
            return None

        # Only the default component ranges are supported here.
        if profile.get("Range") not in (None, [0, 1] * 3):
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
        # The compressed image samples must have been decoded successfully.
        if samples is None:
            return None

        # The ICC profile must also have been decoded successfully.
        if icc is None:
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
            # Sample decoding applies only to image XObjects.
            if xobj.get("Subtype") != "Image":
                return None

            # This path handles Flate compression only.
            if xobj.get("Filter") not in ("FlateDecode", ["FlateDecode"]):
                return None

            # This variant requires eight-bit components.
            if xobj.get("BitsPerComponent") != 8:
                return None

            # Stencil samples require a coverage decoder.
            if xobj.get("ImageMask", False):
                return None

            # Explicit masks require a different decoder.
            if xobj.get("Mask") is not None:
                return None

            # Only default sample ranges are supported in this path.
            if xobj.get("Decode") not in (None, [0, 1] * channels):
                return None

            # The compressed samples must be available as bytes.
            if not isinstance(payload, (bytes, bytearray)):
                return None

            params = xobj.get("DecodeParms")
            if isinstance(params, list) and len(params) == 1:
                params = params[0]
            if params is None:
                params = {}
            if not isinstance(params, dict):
                return None

            predictor = params.get("Predictor", 1)
            # Predictor 1 leaves the samples unchanged. This specialized
            # decoder otherwise requires PNG predictor 15 with matching rows.
            if predictor != 1:
                if predictor != 15:
                    return None
                if read_png is None:
                    return None
                if params.get("BitsPerComponent", 8) != 8:
                    return None
                if params.get("Colors", 1) != channels:
                    return None
                if params.get("Columns", 1) != width:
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
        # Device color spaces are represented by names.
        if not isinstance(space, str):
            return None

        # Pillow must have a matching mode for this device color space.
        if space not in modes:
            return None
        mode, channels = modes[space]
        color = samples(channels=channels, payload=self.get_image(), xobj=obj)
        if color is None:
            return None

        alpha = None
        if mask is not None:
            # The soft mask must be a stream.
            if not isinstance(mask, stream):
                return None

            # The mask must represent grayscale opacity.
            if mask.get("ColorSpace") != "DeviceGray":
                return None

            # This path expects matching image and mask dimensions.
            if (mask.get("Width"), mask.get("Height")) != size:
                return None

            # Matte correction is not handled by this path.
            if mask.get("Matte") is not None:
                return None

            # Nested soft masks are not handled by this path.
            if mask.get("SMask") is not None:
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
        # A stencil requires an image XObject dictionary.
        if source is None:
            return None

        # Ordinary images are handled by the sample decoders.
        if not source.get("ImageMask", False):
            return None

        # This decoder accepts uncompressed or Flate-compressed stencil data.
        if source.get("Filter") not in (None, "FlateDecode", ["FlateDecode"]):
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
        # The wrapped JPEG needs its XObject dictionary.
        if obj is None:
            return None

        # The stream must contain an image.
        if obj.get("Subtype") != "Image":
            return None

        # This path removes Flate compression before reading JPEG data.
        if obj.get("Filter") != ["FlateDecode", "DCTDecode"]:
            return None

        # Only DeviceRGB JPEGs are supported here.
        if obj.get("ColorSpace") != "DeviceRGB":
            return None

        # The expected JPEG sample depth is eight bits.
        if obj.get("BitsPerComponent") != 8:
            return None

        # Stencils use separate decoders.
        if obj.get("ImageMask", False):
            return None

        # Explicit masks must be handled separately.
        if obj.get("Mask") is not None:
            return None

        # Soft masks must be handled separately.
        if obj.get("SMask") is not None:
            return None

        # Only the default RGB decode ranges are supported here.
        if obj.get("Decode") not in (None, [0, 1] * 3):
            return None

        params = obj.get("DecodeParms")
        if params is not None:
            # Each of the two stream filters must have a corresponding parameter entry.
            if not isinstance(params, list) or len(params) != 2:
                return None
            flate, dct = params
            # The outer Flate filter must not transform the JPEG byte stream.
            if flate is not None:
                if not isinstance(flate, dict):
                    return None
                if flate.get("Predictor", 1) != 1:
                    return None

            # The JPEG must not require an extra PDF color transform.
            if dct is not None:
                if not isinstance(dct, dict):
                    return None
                if dct.get("ColorTransform") is not None:
                    return None

        payload = self.get_image()
        if not isinstance(payload, (bytes, bytearray)):
            return None

        # Strip only the outer filter; Pillow decodes the resulting JPEG.
        jpeg = self.__inflate_limited(max_bytes=64 * 1024 * 1024, payload=payload)

        with Image.open(BytesIO(jpeg), formats=("JPEG",)) as image:
            # The JPEG must decode to three RGB channels.
            if image.mode != "RGB":
                raise ValueError(
                    "Wrapped JPEG does not match the PDF image dictionary."
                )

            # The decoded dimensions must agree with the image dictionary.
            if image.size != (obj.get("Width"), obj.get("Height")):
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
        # Only a stream can contain the referenced image bytes.
        if not isinstance(obj, stream):
            return None

        # A form or another XObject subtype is not an image.
        if obj.get("Subtype") != "Image":
            return None
        return obj

    def __get_indexed_cmyk_image(self) -> typing.Optional[typing.Any]:
        """Decode a Flate-compressed Indexed image with a DeviceCMYK palette."""
        from PIL import Image  # type: ignore[import-not-found]

        xobject = self.__get_image_xobject()
        # An Indexed image requires its XObject dictionary.
        if xobject is None:
            return None

        # Other XObject subtypes cannot supply indexed pixels.
        if xobject.get("Subtype") != "Image":
            return None

        space = xobject.get("ColorSpace")
        # This CMYK palette path expects byte-sized indices.
        if xobject.get("BitsPerComponent") != 8:
            return None

        # An Indexed color space has four entries.
        if not isinstance(space, list) or len(space) != 4:
            return None

        # Only a DeviceCMYK base palette belongs to this decoder.
        if space[:2] != ["Indexed", "DeviceCMYK"]:
            return None

        # This path expects the default index range.
        if xobject.get("Decode") not in (None, [0, 255]):
            return None

        # Explicit masks require separate processing.
        if xobject.get("Mask") is not None:
            return None

        # Soft masks require separate processing.
        if xobject.get("SMask") is not None:
            return None

        hival, lookup = space[2:]
        # The largest valid palette index must be an integer.
        if not isinstance(hival, int):
            raise ValueError(f"Invalid indexed palette size: {hival!r}")

        # PDF Indexed palettes have at most 256 entries.
        if not 0 <= hival <= 255:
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
        # There must be one index for every pixel.
        if len(samples) != pixels:
            raise ValueError("Invalid indexed image samples.")

        # No index may refer beyond the last palette entry.
        if max(samples) > hival:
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
        # This decoder requires a separate soft mask stream.
        if not isinstance(mask, stream):
            return None

        # The mask must provide grayscale coverage.
        if mask.get("ColorSpace") != "DeviceGray":
            return None

        # This variant cannot undo matte correction.
        if mask.get("Matte") is not None:
            return None

        # Nested soft masks are not supported here.
        if mask.get("SMask") is not None:
            return None

        # Only the two standard mask polarities are supported.
        if mask.get("Decode") not in (None, [0, 1], [1, 0]):
            return None

        space = obj.get("ColorSpace")
        # The palette requires a four-element Indexed color space.
        if not isinstance(space, list) or len(space) != 4:
            return None

        # This variant contains exactly two DeviceRGB palette entries.
        if space[:3] != ["Indexed", "DeviceRGB", 1]:
            return None

        # Only default index decoding is supported.
        if obj.get("Decode") not in (None, [0, 1]):
            return None

        size = self.__get_pixel_dimensions(source=obj)
        mask_size = self.__get_pixel_dimensions(source=mask)
        # The color tile needs valid pixel dimensions.
        if size is None:
            return None

        # The mask also needs valid pixel dimensions.
        if mask_size is None:
            return None
        if mask_size[0] < size[0] or mask_size[1] < size[1]:
            return None

        def read_plane(
            *, payload: object, size: tuple[int, int], source: stream
        ) -> bytes | None:
            # Each plane must be an image XObject.
            if source.get("Subtype") != "Image":
                return None

            # This variant contains one-bit samples.
            if source.get("BitsPerComponent") != 1:
                return None

            # The color tile and soft mask are not standalone stencils.
            if source.get("ImageMask", False):
                return None

            # This decoder expects no explicit mask on either plane.
            if source.get("Mask") is not None:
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
        # The indexed color plane must be decoded successfully.
        if color is None:
            return None

        # The opacity plane must be decoded successfully.
        if alpha is None:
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
        # The image dictionary is required to interpret the color key.
        if obj is None:
            return None

        # Only image XObjects contain indexed samples.
        if obj.get("Subtype") != "Image":
            return None

        # A stencil cannot use this palette decoder.
        if obj.get("ImageMask", False):
            return None

        # This path handles a color key, not a simultaneous soft mask.
        if obj.get("SMask") is not None:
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
        # The image dictionary is required to load the palette.
        if obj is None:
            return None

        # Only image XObjects contain indexed samples.
        if obj.get("Subtype") != "Image":
            return None

        # This decoder expects byte-sized palette indices.
        if obj.get("BitsPerComponent") != 8:
            return None

        # Stencil coverage is handled separately.
        if obj.get("ImageMask", False):
            return None

        # An explicit mask requires another decoder.
        if obj.get("Mask") is not None:
            return None

        # A soft mask requires another decoder.
        if obj.get("SMask") is not None:
            return None

        # This variant expects the default index range.
        if obj.get("Decode") not in (None, [0, 255]):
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
        # Pixel dimensions must be integer counts.
        if not isinstance(width, int) or not isinstance(height, int):
            return None
        # An image must have nonzero positive pixel dimensions.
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

    def __get_repaired_jpx_image(self) -> typing.Any:
        """Decode JPEG 2000 with a consistent off-by-one tile-part count."""
        from io import BytesIO
        from PIL import Image  # type: ignore[import-not-found]

        source = self.__get_image_xobject()
        payload = self.get_image()
        # Repair requires the JPEG 2000 XObject dictionary.
        if source is None:
            return None

        # Do not attempt to repair data in other image formats.
        if source.get("Filter") not in ("JPXDecode", ["JPXDecode"]):
            return None

        # This decoder does not combine explicit masks with the repaired image.
        if source.get("Mask") is not None:
            return None

        # Soft-mask compositing is not supported on this path either.
        if source.get("SMask") is not None:
            return None

        # The repair operates on compressed binary data.
        if not isinstance(payload, (bytes, bytearray)):
            return None

        # Only use a repaired payload if the known count defect was found.
        repaired = ImageEvent.__get_repaired_jpx_payload(payload=bytes(payload))
        if repaired is None:
            return None
        with Image.open(BytesIO(repaired), formats=("JPEG2000",)) as image:
            image.load()
            # The repaired codestream must match the PDF's pixel dimensions.
            if image.size != self.__get_pixel_dimensions(source=source):
                return None

            # Use Pillow's native color conversion when there is no supported
            # PDF color space to apply to the decoded components.
            space = source.get("ColorSpace")
            if space is None:
                return image.convert("RGBA")
            if image.mode not in ("L", "RGB", "CMYK"):
                return image.convert("RGBA")

            # The color space must describe the same number of components.
            if self.__get_color_channels(space) != len(image.getbands()):
                return None
            return self.__get_color_image(
                data=image.tobytes(),
                intent=source.get("Intent", "RelativeColorimetric"),
                size=image.size,
                space=space,
            )

    @staticmethod
    def __get_repaired_jpx_payload(*, payload: bytes) -> bytes | None:
        """Repair an off-by-one JPEG 2000 tile-part count without changing pixels."""
        from struct import unpack_from

        data = bytearray(payload)
        start, end = 0, len(data)

        # Locate a codestream inside the JP2 container, or use a bare
        # codestream. Box lengths include the header and may extend to EOF.
        if data[:2] != b"\xff\x4f":
            # A container must begin with the JP2 signature box.
            if data[:12] != b"\x00\x00\x00\x0cjP  \x0d\x0a\x87\x0a":
                return None
            offset = 0
            while offset + 8 <= len(data):
                length, box = unpack_from(">I4s", data, offset)
                header = 8
                if length == 1:
                    if offset + 16 > len(data):
                        return None
                    length = int.from_bytes(data[offset + 8 : offset + 16], "big")
                    header = 16
                elif length == 0:
                    length = len(data) - offset
                # Every box length includes its complete header.
                if length < header:
                    return None

                # Do not follow a box beyond the supplied payload.
                if offset + length > len(data):
                    return None

                if box == b"jp2c":
                    start, end = offset + header, offset + length
                    break
                offset += length
            else:
                return None

        # The selected box must start with the Start of Codestream marker.
        if data[start : start + 2] != b"\xff\x4f":
            return None

        # Read the main header and Start Of Tile-part (SOT) markers. Psot
        # supplies the complete tile-part length, so entropy-coded bytes
        # are never mistaken for markers.
        offset = start + 2
        parts: dict[int, list[tuple[int, int, int]]] = {}
        while offset + 2 <= end:
            marker = data[offset : offset + 2]
            if marker == b"\xff\xd9":
                # The end-of-codestream marker must be the final marker.
                if offset + 2 != end:
                    return None
                break
            if marker == b"\xff\x90":
                # Read only complete SOT headers.
                if offset + 12 > end:
                    return None
                length, tile, size, number, count = unpack_from(
                    ">HHIBB", data, offset + 2
                )
                # The SOT marker segment has a fixed length.
                if length != 10:
                    return None

                # A tile-part must contain at least its own SOT header.
                if size < 12:
                    return None

                # The recorded tile-part length must stay in the codestream.
                if offset + size > end:
                    return None
                parts.setdefault(tile, []).append((offset, number, count))
                offset += size
                continue
            # Only other tile-parts and the end marker may follow a tile-part.
            if parts:
                return None

            # Main-header marker segments begin with 0xff.
            if marker[0] != 255:
                return None

            # A marker segment includes a two-byte length field.
            if offset + 4 > end:
                return None
            length = int.from_bytes(data[offset + 2 : offset + 4], "big")
            if length < 2:
                return None

            # The segment must fit inside the codestream.
            if offset + 2 + length > end:
                return None
            offset += 2 + length
        else:
            return None

        changed = False
        for tile_parts in parts.values():
            count = len(tile_parts)
            # The tile-parts must be consecutive and start at index zero.
            if [number for _, number, _ in tile_parts] != list(range(count)):
                return None

            # A count matching the observed parts, or zero (unspecified), is valid.
            declared = {number for _, _, number in tile_parts}
            if declared in ({count}, {0}):
                continue
            # Some encoders write the last zero-based index as TNsot
            # instead of the total count. Repair only that exact pattern.
            if not 2 <= count <= 255:
                return None

            # All tile-parts must declare the same off-by-one count.
            if declared != {count - 1}:
                return None
            for offset, _, _ in tile_parts:
                data[offset + 11] = count
            changed = True
        # Do not report a repair if the original counts were already valid.
        if not changed:
            return None
        return bytes(data)

    def __get_sampled_function(
        self, function: stream, outputs: int
    ) -> typing.Callable[[tuple[float, ...]], list[float]]:
        """Read a one-dimensional linear PDF Type 0 sampled function."""
        import math

        sizes = function.get("Size")
        domain = function.get("Domain")
        ranges = function.get("Range")
        bits = function.get("BitsPerSample")
        # Only one-dimensional sampled functions are supported.
        if not isinstance(sizes, list) or len(sizes) != 1:
            raise ValueError("Unsupported sampled tint function.")

        # The number of sample points must be an integer.
        if not isinstance(sizes[0], int):
            raise ValueError("Unsupported sampled tint function.")

        # Bound the size of the sample table.
        if not 1 <= sizes[0] <= 65536:
            raise ValueError("Unsupported sampled tint function.")

        # One input component requires one domain interval.
        if not isinstance(domain, list) or len(domain) != 2:
            raise ValueError("Unsupported sampled tint function.")

        # The domain must have a positive extent for interpolation.
        if domain[0] >= domain[1]:
            raise ValueError("Unsupported sampled tint function.")

        # Each output component requires one range interval.
        if not isinstance(ranges, list) or len(ranges) != outputs * 2:
            raise ValueError("Unsupported sampled tint function.")

        # This decoder reads eight- or sixteen-bit samples.
        if bits not in (8, 16):
            raise ValueError("Unsupported sampled tint function.")

        # Only linear interpolation is supported.
        if function.get("Order", 1) != 1:
            raise ValueError("Unsupported sampled tint function.")
        count = sizes[0]
        encode = function.get("Encode", [0, count - 1])
        decode = function.get("Decode", ranges)
        # Encode and Decode must be arrays of mapping endpoints.
        if not isinstance(encode, list) or not isinstance(decode, list):
            raise ValueError("Invalid sampled function ranges.")

        # The single input dimension requires two encode endpoints.
        if len(encode) != 2:
            raise ValueError("Invalid sampled function ranges.")

        # Each output requires two decode endpoints.
        if len(decode) != outputs * 2:
            raise ValueError("Invalid sampled function ranges.")

        # Interpolation requires finite numeric endpoints.
        if not all(
            (isinstance(v, (int, float)) and math.isfinite(v) for v in encode + decode)
        ):
            raise ValueError("Invalid sampled function ranges.")
        raw = self.__read_raw_or_flate(
            max_bytes=count * outputs * (bits // 8),
            payload=function.get("Bytes"),
            source=function,
        )
        # The sampled function must provide readable sample bytes.
        if raw is None:
            raise ValueError("Invalid sampled tint data.")

        # The table length must match its sample count, depth and output count.
        if len(raw) != count * outputs * (bits // 8):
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
        # The spot color space must have a known input channel count.
        if channels is None:
            return None

        # The alternate color space must have a supported output channel count.
        if outputs is None:
            return None

        # Do not recursively evaluate additional spot color spaces as alternates.
        if isinstance(alternate, list) and alternate[0] in ("Separation", "DeviceN"):
            return None

        # A tint transform must be represented by a PDF function dictionary.
        if not isinstance(function, dict):
            return None

        # There must be one complete vector of color components per pixel.
        if len(data) != size[0] * size[1] * channels:
            return None
        domain = function.get("Domain")
        ranges = function.get("Range")
        # Every input component needs a domain interval.
        if not isinstance(domain, list) or len(domain) != 2 * channels:
            return None

        # Every alternate component needs a range interval.
        if not isinstance(ranges, list) or len(ranges) != 2 * outputs:
            return None

        # The tint transform requires finite numeric endpoints.
        if not all(
            (isinstance(v, (int, float)) and math.isfinite(v) for v in domain + ranges)
        ):
            return None

        # Each input interval must have a positive extent.
        if any((domain[i] >= domain[i + 1] for i in range(0, len(domain), 2))):
            return None

        # Output intervals must not be reversed.
        if any((ranges[i] > ranges[i + 1] for i in range(0, len(ranges), 2))):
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
            # The transform must return the expected number of color components.
            if len(result) != outputs:
                raise ValueError("Tint function returned an invalid color.")

            # Non-finite results cannot be converted to pixels.
            if not all((math.isfinite(v) for v in result)):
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
        # Unpacking the stencil requires valid dimensions.
        if size is None:
            raise ValueError("Unsupported image stencil.")

        # Only image masks represent stencil coverage.
        if not source.get("ImageMask", False):
            raise ValueError("Unsupported image stencil.")

        # Each coverage sample must be one bit.
        if source.get("BitsPerComponent", 1) != 1:
            raise ValueError("Unsupported image stencil.")

        # A stencil with an additional soft mask is not supported here.
        if source.get("SMask") is not None:
            raise ValueError("Unsupported image stencil.")

        # A stencil with an additional explicit mask is not supported here.
        if source.get("Mask") is not None:
            raise ValueError("Unsupported image stencil.")

        # Only the two standard stencil polarities are supported.
        if source.get("Decode") not in (None, [0, 1], [1, 0]):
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
    def __get_unaligned_ccitt_payload(
        *, height: int, payload: bytes, width: int
    ) -> bytes:
        """Remove zero padding after each Group 4 scanline.

        Use the ITU-T T.4 run-length codewords and T.6 two-dimensional
        modes to locate scanline boundaries. Preserve the compressed runs
        themselves so the existing TIFF/Pillow path still decodes the image.
        """
        from bisect import bisect_right

        # Terminating codes for runs of 0 through 63 pixels.
        white_terminating = (
            "00110101 000111 0111 1000 1011 1100 1110 1111 "
            "10011 10100 00111 01000 001000 000011 110100 110101 "
            "101010 101011 0100111 0001100 0001000 0010111 0000011 0000100 "
            "0101000 0101011 0010011 0100100 0011000 00000010 00000011 00011010 "
            "00011011 00010010 00010011 00010100 00010101 00010110 00010111 00101000 "
            "00101001 00101010 00101011 00101100 00101101 00000100 00000101 00001010 "
            "00001011 01010010 01010011 01010100 01010101 00100100 00100101 01011000 "
            "01011001 01011010 01011011 01001010 01001011 00110010 00110011 00110100 "
        ).split()
        black_terminating = (
            "0000110111 010 11 10 011 0011 0010 00011 "
            "000101 000100 0000100 0000101 0000111 00000100 00000111 000011000 "
            "0000010111 0000011000 0000001000 00001100111 00001101000 00001101100 00000110111 00000101000 "
            "00000010111 00000011000 000011001010 000011001011 000011001100 000011001101 000001101000 000001101001 "
            "000001101010 000001101011 000011010010 000011010011 000011010100 000011010101 000011010110 000011010111 "
            "000001101100 000001101101 000011011010 000011011011 000001010100 000001010101 000001010110 000001010111 "
            "000001100100 000001100101 000001010010 000001010011 000000100100 000000110111 000000111000 000000100111 "
            "000000101000 000001011000 000001011001 000000101011 000000101100 000001011010 000001100110 000001100111 "
        ).split()

        # Makeup codes for runs of 64, 128, ..., 2560 pixels.
        white_makeup = (
            "11011 10010 010111 0110111 00110110 00110111 01100100 01100101 "
            "01101000 01100111 011001100 011001101 011010010 011010011 011010100 011010101 "
            "011010110 011010111 011011000 011011001 011011010 011011011 010011000 010011001 "
            "010011010 011000 010011011 00000001000 00000001100 00000001101 000000010010 000000010011 "
            "000000010100 000000010101 000000010110 000000010111 000000011100 000000011101 000000011110 000000011111 "
        ).split()
        black_makeup = (
            "0000001111 000011001000 000011001001 000001011011 000000110011 000000110100 000000110101 0000001101100 "
            "0000001101101 0000001001010 0000001001011 0000001001100 0000001001101 0000001110010 0000001110011 0000001110100 "
            "0000001110101 0000001110110 0000001110111 0000001010010 0000001010011 0000001010100 0000001010101 0000001011010 "
            "0000001011011 0000001100100 0000001100101 00000001000 00000001100 00000001101 000000010010 000000010011 "
            "000000010100 000000010101 000000010110 000000010111 000000011100 000000011101 000000011110 000000011111 "
        ).split()

        white_codes = {code: i for i, code in enumerate(white_terminating)}
        white_codes.update({code: 64 * (i + 1) for i, code in enumerate(white_makeup)})
        black_codes = {code: i for i, code in enumerate(black_terminating)}
        black_codes.update({code: 64 * (i + 1) for i, code in enumerate(black_makeup)})

        horizontal, pass_mode = 4, 5
        modes = {
            "1": 0,
            "011": 1,
            "010": -1,
            "000011": 2,
            "000010": -2,
            "0000011": 3,
            "0000010": -3,
            "001": horizontal,
            "0001": pass_mode,
        }

        data = "".join(f"{byte:08b}" for byte in payload)
        offset = 0

        def get_code(table: dict[str, int]) -> int:
            """Consume a codeword and return its value from the table."""
            nonlocal offset
            for length in range(1, 14):
                code = data[offset : offset + length]
                if len(code) < length:
                    break
                if code in table:
                    offset += length
                    return table[code]
            raise ValueError("Invalid CCITT codeword.")

        def get_run(white: bool) -> int:
            """Return the number of pixels represented by a complete run."""
            total = 0
            while True:
                codes = black_codes
                if white:
                    codes = white_codes
                count = get_code(codes)
                total += count
                if total > width:
                    raise ValueError("CCITT run exceeds the scanline width.")
                if count < 64:
                    return total

        # The reference line starts entirely white. Store only its
        # black/white transition positions; do not construct pixel rows.
        previous: list[int] = []
        rows: list[str] = []
        for _ in range(height):
            start = offset
            position = -1
            white = True
            transitions: list[int] = []

            while position < width:
                mode = get_code(modes)
                x = max(0, position)
                index = bisect_right(previous, position)
                if index % 2 != int(not white):
                    index += 1
                # At the end of the reference line, the next transition is
                # implicitly at the right edge of the image.
                b1 = width
                if index < len(previous):
                    b1 = previous[index]
                b2 = width
                if index + 1 < len(previous):
                    b2 = previous[index + 1]

                # Horizontal: read two explicit runs of opposite colors.
                if mode == horizontal:
                    a1 = x + get_run(white)
                    a2 = a1 + get_run(not white)
                    if not x < a2 <= width:
                        raise ValueError("Invalid CCITT horizontal run.")
                    transitions.extend((a1, a2))
                    position = a2

                # Pass: skip a pair of transitions in the reference line.
                elif mode == pass_mode:
                    if not x < b2 <= width:
                        raise ValueError("Invalid CCITT pass mode.")
                    position = b2

                # Vertical: one transition relative to the reference line.
                else:
                    a1 = b1 + mode
                    if not x <= a1 <= width:
                        raise ValueError("Invalid CCITT vertical run.")
                    transitions.append(a1)
                    position = a1
                    white = not white

            rows.append(data[start:offset])
            previous = transitions

            # EncodedByteAlign permits only zero fill bits.
            aligned = (offset + 7) // 8 * 8
            if "1" in data[offset:aligned]:
                raise ValueError("Invalid CCITT byte-alignment padding.")
            offset = aligned

        # All rows are accounted for. Supply the standard end-of-facsimile
        # block and pad only the final byte for TIFF.
        eofb = "000000000001000000000001"
        tail = data[offset:]
        if tail.rstrip("0") not in ("", eofb):
            raise ValueError("Unexpected data after CCITT scanlines.")
        encoded = "".join(rows) + eofb
        encoded += "0" * (-len(encoded) % 8)
        return int(encoded, 2).to_bytes(len(encoded) // 8, "big")

    @staticmethod
    def __inflate_limited(*, max_bytes: int, payload: bytes | bytearray) -> bytes:
        """Inflate a complete zlib stream, with a cap on decoded bytes."""
        import zlib

        decoder = zlib.decompressobj()
        data = decoder.decompress(payload, max_bytes + 1)
        # The decoded data may not exceed its expected size limit.
        if len(data) > max_bytes:
            raise ValueError("Truncated or oversized Flate stream.")

        # A truncated zlib stream has not reached its end marker.
        if not decoder.eof:
            raise ValueError("Truncated or oversized Flate stream.")
        return data

    @staticmethod
    def __read_ascii85_payload(*, payload: object) -> bytes:
        """Remove an ASCII85 wrapper from a PDF stream."""
        from borb.pdf.visitor.read.compression.ascii85_decode import ASCII85Decode

        # ASCII85 decoding requires binary data.
        if not isinstance(payload, (bytes, bytearray)):
            raise ValueError("Invalid ASCII85 payload.")

        # An empty payload cannot represent a wrapped image.
        if not payload:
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
        """Read byte-aligned rows and unpack image samples up to 16 bits."""
        if not isinstance(payload, (bytes, bytearray)):
            raise ValueError("Invalid image payload.")
        filters = source.get("Filter")
        # Normalize Filter to a list, preserving the uncompressed case.
        if not isinstance(filters, list):
            if filters:
                filters = [filters]
            else:
                filters = []

        # The final filter supplies the sample decoding parameters.
        params = source.get("DecodeParms") or {}
        if isinstance(params, list):
            if params:
                params = params[-1] or {}
            else:
                params = {}
        if not isinstance(params, dict):
            raise ValueError("Invalid image decode parameters.")
        if filters and filters[0] == "ASCII85Decode":
            payload = self.__read_ascii85_payload(payload=payload)
            filters = filters[1:]
        if filters not in ([], ["FlateDecode"]):
            raise ValueError("Unsupported image sample filter.")
        predictor = params.get("Predictor", 1)
        # A predictor other than 1 transforms rows of a specific layout.
        # Its dimensions must agree with the samples we are about to decode.
        if predictor != 1:
            if params.get("Columns", 1) != width:
                raise ValueError("Image predictor dimensions do not match samples.")
            if params.get("Colors", 1) != channels:
                raise ValueError("Image predictor dimensions do not match samples.")
            if params.get("BitsPerComponent", 8) != bits:
                raise ValueError("Image predictor dimensions do not match samples.")
        stride = (width * channels * bits + 7) // 8
        # Reject predictors that this sample decoder does not implement.
        if predictor not in (1, 2, 10, 11, 12, 13, 14, 15):
            raise ValueError("Unsupported image predictor.")

        # TIFF horizontal differencing here supports only eight-bit samples.
        if predictor == 2 and bits != 8:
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
                # PNG defines only five row filter types.
                if filter_type > 4:
                    raise ValueError("Unexpected PNG row filter.")

                # A fixed PNG predictor must agree with the row's filter byte.
                if predictor != 15 and filter_type != predictor - 10:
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
                            # Paeth chooses the neighboring sample closest
                            # to a + b - c. Ties prefer left, then above.
                            p = a + b - c
                            pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                            if pa <= pb and pa <= pc:
                                factor = a
                            elif pb <= pc:
                                factor = b
                            else:
                                factor = c
                        row_data[i] = (row_data[i] + factor) & 255
                decoded.extend(row_data)
                previous = row_data
            raw = bytes(decoded)

        # Byte-aligned eight- and sixteen-bit samples are already unpacked.
        if bits in (8, 16):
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
        # This helper reads byte streams, not predictor-transformed samples.
        if params is not None:
            if not isinstance(params, dict):
                return None
            if params.get("Predictor", 1) != 1:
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

    def __read_soft_mask_samples(
        self, *, bits: int, size: tuple[int, int], source: stream
    ) -> bytes:
        """Read a grayscale mask, honoring its declared sample dimensions."""
        payload = source.get("Bytes")
        try:
            return self.__read_image_samples(
                bits=bits,
                channels=1,
                height=size[1],
                payload=payload,
                source=source,
                width=size[0],
            )
        except ValueError:
            # Some malformed 8-bit masks contain exactly twice their declared
            # sample count. Honor the declared depth and consume only the
            # samples belonging to the image, as conventional PDF readers do.
            if bits != 8:
                raise

            # This repair is only for a single Flate-compressed mask.
            if source.get("Filter") not in ("FlateDecode", ["FlateDecode"]):
                raise

            # A predictor may change row layout, so do not truncate its data.
            if source.get("DecodeParms") not in (None, {}, [None]):
                raise

            # Reinflate only a valid compressed byte sequence.
            if not isinstance(payload, (bytes, bytearray)):
                raise
            expected = size[0] * size[1]
            data = self.__inflate_limited(max_bytes=2 * expected, payload=payload)
            # Reject other size mismatches rather than guessing how to repair them.
            if len(data) != 2 * expected:
                raise
            return data[:expected]

    @staticmethod
    def __scale_samples(
        *, bits: int, channels: int, data: bytes, decode: object
    ) -> bytes:
        """Apply component Decode ranges and normalize samples to eight bits."""
        if decode is None:
            decode = [0, 1] * channels
        # Each component requires a pair of decode endpoints.
        if not isinstance(decode, list) or len(decode) != 2 * channels:
            raise ValueError("Unsupported image Decode range.")

        # This conversion supports only finite numeric values in the unit interval.
        if any((not isinstance(x, (int, float)) or not 0 <= x <= 1 for x in decode)):
            raise ValueError("Unsupported image Decode range.")
        if bits == 8 and decode == [0, 1] * channels:
            return data
        if bits == 16:
            if len(data) % 2:
                raise ValueError("Incomplete 16-bit image sample.")
            # PDF 16-bit components are big-endian. Apply Decode before
            # reducing their precision to the Pillow eight-bit channel.
            result = bytearray()
            for offset in range(0, len(data), 2):
                c = (offset // 2) % channels
                value = int.from_bytes(data[offset : offset + 2], "big") / 65535
                result.append(
                    round(
                        255
                        * (decode[2 * c] + (decode[2 * c + 1] - decode[2 * c]) * value)
                    )
                )
            return bytes(result)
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

        # Try the standalone format first, followed by PDF-specific variants.
        # Decoder order matters: a specialized decoder can handle metadata
        # that a more general sample decoder does not support.
        for decode in (
            self.__get_image_directly,
            self.__get_repaired_jpx_image,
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
                # This variant could not decode the payload. Try the next one.
                continue

            # None means the image dictionary did not match this variant.
            if decoded is None:
                continue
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
