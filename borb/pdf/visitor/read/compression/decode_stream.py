#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""Decode PDF stream bytes and cache the result."""

import typing

from borb.pdf.primitives import stream, name
from borb.pdf.visitor.read.compression.ascii85_decode import ASCII85Decode
from borb.pdf.visitor.read.compression.flate_decode import FlateDecode
from borb.pdf.visitor.read.compression.lzw_decode import LZWDecode
from borb.pdf.visitor.read.compression.run_length_decode import RunLengthDecode

#
# CONSTRUCTOR
#

#
# PRIVATE
#

#
# PUBLIC
#


def decode_stream(stream_to_decode: stream) -> stream:
    """Decode a PDF stream in place and return it.

    Apply the declared filters in order to Bytes and cache the result in
    DecodedBytes. Return an already decoded stream without reapplying filters.

    :param stream_to_decode: A PDF stream containing a Bytes entry.
    """
    # fmt: off
    assert isinstance(stream_to_decode, stream), "decode_stream only works on Stream objects"
    assert ("Bytes" in stream_to_decode), "decode_stream only works on Stream objects with a `Bytes` key."
    # fmt: on

    # IF stream already has /DecodedBytes
    # THEN return stream
    if "DecodedBytes" in stream_to_decode:
        return stream_to_decode

    # determine filter(s) to apply
    filters: typing.List[str] = []
    if "Filter" in stream_to_decode:
        if isinstance(stream_to_decode["Filter"], list):
            filters = stream_to_decode["Filter"]
        else:
            filters = [stream_to_decode["Filter"]]

    decode_params: typing.List[typing.Dict] = []
    if "DecodeParms" in stream_to_decode:
        if (
            isinstance(stream_to_decode["DecodeParms"], list)
            and stream_to_decode["DecodeParms"] is not None
        ):
            decode_params = stream_to_decode["DecodeParms"]
            decode_params = [x or dict() for x in decode_params]
        if (
            isinstance(stream_to_decode["DecodeParms"], dict)
            and stream_to_decode["DecodeParms"] is not None
        ):
            decode_params = [stream_to_decode["DecodeParms"]]
    else:
        decode_params = [{} for x in range(0, len(filters))]

    # apply filter(s)
    transformed_bytes = stream_to_decode["Bytes"]
    for filter_index, filter_name in enumerate(filters):
        # FLATE
        if filter_name in ["FlateDecode", "Fl"]:
            transformed_bytes = FlateDecode.decode(
                bytes_in=transformed_bytes,
                columns=int(decode_params[filter_index].get("Columns", 1)),
                predictor=int(decode_params[filter_index].get("Predictor", 1)),
                bits_per_component=int(
                    decode_params[filter_index].get("BitsPerComponent", 8)
                ),
            )
            continue

        # ASCII85
        if filter_name in ["ASCII85Decode"]:
            transformed_bytes = ASCII85Decode.decode(transformed_bytes)
            continue

        # LZW
        if filter_name in ["LZWDecode"]:
            transformed_bytes = LZWDecode().decode(transformed_bytes)
            continue

        # RunLengthDecode
        if filter_name in ["RunLengthDecode"]:
            transformed_bytes = RunLengthDecode.decode(transformed_bytes)
            continue

        # unknown filter
        assert False, "Unknown /Filter %s" % filter_name

    # set DecodedBytes
    stream_to_decode[name("DecodedBytes")] = transformed_bytes

    # return
    return stream_to_decode
