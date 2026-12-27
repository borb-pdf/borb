#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Convert PDF color components into RGBA pixels."""

import typing
from borb.pdf.primitives import stream
from borb.pdf.visitor.read.image_decoder.image_tint_function import ImageTintFunction


class ImageColorSpace:
    """Convert PDF color components into RGBA pixels."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __get_spot_color_image(
        *, data: bytes, intent: str, size: tuple[int, int], space: list
    ) -> typing.Any:
        """Evaluate a Separation or DeviceN tint transform into its alternate space."""
        import functools
        import math

        channels = ImageColorSpace.get_color_channels(space)
        alternate = space[2]
        outputs = ImageColorSpace.get_color_channels(alternate)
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
        function_type = function.get("FunctionType")
        ranges = function.get("Range")
        # A Type 2 function may omit Range. The supported alternate color
        # space uses normalized component values.
        if function_type == 2 and ranges is None:
            ranges = [0, 1] * outputs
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
        if function_type == 0 and channels == 1 and isinstance(function, stream):
            evaluate = ImageTintFunction.get_sampled_function(function, outputs)
        elif function_type == 2 and channels == 1:
            evaluate = ImageTintFunction.get_exponential_function(function, outputs)
        elif function_type == 4 and isinstance(function, stream):
            program = ImageColorSpace.__read_raw_or_flate(
                max_bytes=65536, payload=function.get("Bytes"), source=function
            )
            if program is None:
                return None
            evaluate = ImageTintFunction.get_calculator_function(program)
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
        return ImageColorSpace.get_color_image(
            data=bytes(converted), intent=intent, size=size, space=alternate
        )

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
    def __read_raw_or_flate(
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
            data = ImageColorSpace.__inflate_limited(
                max_bytes=max_bytes, payload=payload
            )
        else:
            return None
        if exact_bytes is not None and len(data) != exact_bytes:
            raise ValueError("Unexpected decoded stream length.")
        return data

    #
    # PUBLIC
    #

    @staticmethod
    def get_color_channels(space: object) -> int | None:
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

    @staticmethod
    def get_color_image(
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

        channels = ImageColorSpace.get_color_channels(space)
        if channels is None:
            return None
        if isinstance(space, list) and space[0] in ("Separation", "DeviceN"):
            return ImageColorSpace.__get_spot_color_image(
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
                icc = ImageColorSpace.__read_raw_or_flate(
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
            def encode(linear_component: float) -> int:
                v = min(1.0, max(0.0, linear_component))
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
