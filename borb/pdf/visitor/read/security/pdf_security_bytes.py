#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Convert PDF byte strings and decrypt AES string and stream payloads."""

import typing

from borb.pdf.primitives import hexstr

#
# CONSTRUCTOR
#

#
# PRIVATE
#

#
# PUBLIC
#

def read_pdf_bytes(
    key: str, value: typing.Any, length: typing.Optional[int] = None
) -> bytes:
    """Read a literal or hexadecimal PDF byte string with an optional fixed length."""
    if isinstance(value, hexstr):
        data = value.to_bytes()
    elif type(value) is str:
        data = value.encode("latin-1")
    else:
        raise ValueError(f"Missing or invalid PDF encryption entry /{key}.")
    if length is not None and len(data) != length:
        raise ValueError(f"Invalid length for PDF encryption entry /{key}.")
    return data
