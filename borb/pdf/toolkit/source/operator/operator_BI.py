#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
The 'BI' operator: Begin an inline image object.

The 'BI' operator is used to start an inline image object in a PDF content stream.
It marks the beginning of the data for an inline image that will be embedded directly
in the content stream. The inline image data is typically followed by an associated
dictionary describing the image's properties, such as width, height, color space, etc.

The inline image data is terminated by the 'EI' operator, which marks the end of the inline image.

Note:
    This operator is used in cases where the image data is included directly within
    the content stream, as opposed to being referenced externally.
"""

import typing

from borb.pdf.page import Page
from borb.pdf.primitives import PDFType, name
from borb.pdf.toolkit.source.operator.operator import Operator
from borb.pdf.toolkit.source.operator.source import (
    Source,
)


class OperatorBI(Operator):
    """
    The 'BI' operator: Begin an inline image object.

    The 'BI' operator is used to start an inline image object in a PDF content stream.
    It marks the beginning of the data for an inline image that will be embedded directly
    in the content stream. The inline image data is typically followed by an associated
    dictionary describing the image's properties, such as width, height, color space, etc.

    The inline image data is terminated by the 'EI' operator, which marks the end of the inline image.

    Note:
        This operator is used in cases where the image data is included directly within
        the content stream, as opposed to being referenced externally.
    """

    #
    # CONSTRUCTOR
    #

    def __init__(self):
        super().__init__()
        self.__content_stream_bytes: typing.Optional[bytes] = None
        self.__content_stream_bytes_position: typing.Optional[int] = None

    #
    # PRIVATE
    #

    @staticmethod
    def __apply_EI(
        page: Page,
        source: Source,
    ):
        EI_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "EI"]),
            None,
        )
        assert EI_operator is not None
        EI_operator.apply(
            operands=[],
            page=page,
            source=source,
        )

    @staticmethod
    def __apply_ID(
        page: Page,
        source: Source,
    ):
        ID_operator: typing.Optional[Operator] = next(
            iter([x for x in source.operators if x.get_name() == "ID"]),
            None,
        )
        assert ID_operator is not None
        ID_operator.apply(
            operands=[],
            page=page,
            source=source,
        )

    def __read_image_bytes(self, page: Page, source: Source) -> bytes:
        #
        assert self.__content_stream_bytes is not None
        assert self.__content_stream_bytes_position is not None

        i: int = self.__content_stream_bytes_position
        j: bytes = b""
        while i < len(self.__content_stream_bytes):
            # EI
            if self.__content_stream_bytes[i : i + 2] == b"EI":
                self.__apply_EI(page=page, source=source)
                i += 2
                break
            # default
            j += self.__content_stream_bytes[i : i + 1]
            i += 1

        # return
        return j

    def __read_image_dictionary(self, page: Page, source: Source) -> typing.Dict:

        assert self.__content_stream_bytes is not None
        assert self.__content_stream_bytes_position is not None

        from borb.pdf.visitor.read.facade_visitor import FacadeVisitor
        from borb.pdf.visitor.read.dict_visitor import DictVisitor
        from borb.pdf.visitor.read.str_visitor import StrVisitor
        from borb.pdf.visitor.read.bool_visitor import BoolVisitor
        from borb.pdf.visitor.read.float_visitor import FloatVisitor
        from borb.pdf.visitor.read.hex_str_visitor import HexStrVisitor
        from borb.pdf.visitor.read.int_visitor import IntVisitor
        from borb.pdf.visitor.read.list_visitor import ListVisitor
        from borb.pdf.visitor.read.name_visitor import NameVisitor

        bi_image_dictionary_items: typing.List[typing.Tuple[name, typing.Any]] = []
        operand_visitor: FacadeVisitor = FacadeVisitor()
        operand_visitor._FacadeVisitor__visitors = [  # type: ignore [attr-defined]
            # aggregation types
            DictVisitor(root=operand_visitor),
            ListVisitor(root=operand_visitor),
            # primitive types
            StrVisitor(root=operand_visitor),
            HexStrVisitor(root=operand_visitor),
            NameVisitor(root=operand_visitor),
            BoolVisitor(root=operand_visitor),
            FloatVisitor(root=operand_visitor),
            IntVisitor(root=operand_visitor),
        ]

        i: int = self.__content_stream_bytes_position
        while i < len(self.__content_stream_bytes):

            # process things using FacadeVisitor
            operand_visitor._FacadeVisitor__source = b""  # type: ignore [attr-defined]
            operand_and_pos = operand_visitor.visit(self.__content_stream_bytes[i:])
            if operand_and_pos is not None:
                obj = operand_and_pos[0]

                # KEY
                if len(bi_image_dictionary_items) == 0:
                    bi_image_dictionary_items.append((obj, None))
                # KEY
                elif bi_image_dictionary_items[-1][1] is not None:
                    bi_image_dictionary_items.append((obj, None))
                # VALUE
                else:
                    bi_image_dictionary_items[-1] = (
                        bi_image_dictionary_items[-1][0],
                        obj,
                    )
                i += operand_and_pos[1]
                continue

            # space
            if self.__content_stream_bytes[i : i + 1] == b" ":
                i += 1
                continue

            # newline
            if self.__content_stream_bytes[i : i + 2] == b"\n\r":
                i += 2
                continue
            if self.__content_stream_bytes[i : i + 2] == b"\r\n":
                i += 2
                continue
            if self.__content_stream_bytes[i : i + 1] == b"\n":
                i += 1
                continue
            if self.__content_stream_bytes[i : i + 1] == b"\r":
                i += 1
                continue

            # ID
            if self.__content_stream_bytes[i : i + 2] == b"ID":
                OperatorBI.__apply_ID(page=page, source=source)
                i += 2
                break

        # move
        self.__content_stream_bytes_position = i

        # return
        return {k: v for k, v in bi_image_dictionary_items}

    #
    # PUBLIC
    #

    def apply(
        self,
        operands: typing.List[PDFType],
        page: Page,
        source: Source,
    ) -> None:
        """
        Apply the operator's logic to the given `Page`.

        This method executes the operator using the provided operands, applying its
        effects to the specified `Page` via the `Source` processor. Subclasses should
        override this method to implement specific operator behavior.

        :param page: The `Page` object to which the operator is applied.
        :param source: The `Source` object managing the content stream.
        :param operands: A list of `PDFType` objects representing the operator's operands.
        """

        # ensure we're at BI
        assert self.__content_stream_bytes is not None
        assert self.__content_stream_bytes_position is not None
        assert (
            self.__content_stream_bytes[
                self.__content_stream_bytes_position : self.__content_stream_bytes_position
                + 2
            ]
            == b"BI"
        )
        self.__content_stream_bytes_position += 2

        # read image_properties and nof_bytes_read
        image_properties = self.__read_image_dictionary(page=page, source=source)

        # read image_bytes and nof_bytes_read
        image_bytes = self.__read_image_bytes(page=page, source=source)

        # TODO: build a normal Image object
        # TODO: call the Do operator

    def get_content_stream_bytes_position(self) -> typing.Optional[int]:
        return self.__content_stream_bytes_position

    def get_name(self) -> str:
        """
        Retrieve the name of the operator.

        The name is a string identifier that corresponds to the operator
        in a PDF content stream (e.g., "BT" for Begin Text or "q" for Save Graphics State).

        :return: The name of the operator as a string.
        """
        return "BI"

    def get_number_of_operands(self) -> int:
        """
        Retrieve the expected number of operands for this operator.

        The number of operands varies depending on the operator's purpose. For example,
        some operators might require no operands, while others may require multiple.

        :return: The number of operands expected by this operator as an integer.
        """
        return 0

    def set_content_stream_bytes(self, content_bytes: bytes) -> "OperatorBI":
        self.__content_stream_bytes = content_bytes
        return self

    def set_content_stream_bytes_position(self, position: int) -> "OperatorBI":
        self.__content_stream_bytes_position = position
        return self
