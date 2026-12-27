#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Evaluate sampled and calculator tint functions."""

from __future__ import annotations

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import stream


class ImageTintFunction:
    """Evaluate sampled and calculator tint functions."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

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
            data = ImageTintFunction.__inflate_limited(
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
    def get_calculator_function(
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

    @staticmethod
    def get_exponential_function(
        function: dict, outputs: int
    ) -> typing.Callable[[tuple[float, ...]], list[float]]:
        """Evaluate a one-input PDF Type 2 exponential interpolation function."""
        import math

        c0 = function.get("C0", [0])
        c1 = function.get("C1", [1])
        exponent = function.get("N")
        # Each endpoint array must contain one entry per output component.
        if not isinstance(c0, list) or len(c0) != outputs:
            raise ValueError("Invalid exponential tint function.")
        if not isinstance(c1, list) or len(c1) != outputs:
            raise ValueError("Invalid exponential tint function.")

        # The interpolation endpoints must be finite numbers.
        if not all(
            isinstance(value, (int, float)) and math.isfinite(value)
            for value in c0 + c1
        ):
            raise ValueError("Invalid exponential tint function.")

        # Tint inputs lie in the unit interval; a negative exponent would
        # be undefined at a tint of zero.
        if not isinstance(exponent, (int, float)):
            raise ValueError("Invalid exponential tint function.")
        if not math.isfinite(exponent) or exponent < 0:
            raise ValueError("Unsupported exponential tint exponent.")

        def evaluate(values: tuple[float, ...]) -> list[float]:
            factor = values[0] ** exponent
            return [start + factor * (end - start) for start, end in zip(c0, c1)]

        return evaluate

    @staticmethod
    def get_sampled_function(
        function: stream, outputs: int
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
        raw = ImageTintFunction.__read_raw_or_flate(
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
