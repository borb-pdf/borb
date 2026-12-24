#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Interpret PDF page content streams and emit processing events."""

import typing

from borb.pdf.color.color import Color
from borb.pdf.color.x11_color import X11Color
from borb.pdf.font.font import Font
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.page import Page
from borb.pdf.primitives import PDFType, name, stream
from borb.pdf.toolkit.event import Event
from borb.pdf.toolkit.pipe import Pipe
from borb.pdf.visitor.read.compression.decode_stream import decode_stream
from borb.pdf.visitor.read.facade.content_stream_level_facade_visitor import (
    ContentStreamLevelFacadeVisitor,
)

PointType: typing.TypeAlias = typing.Tuple[float, float]  # x, y
LineType: typing.TypeAlias = typing.Tuple[PointType, PointType]  # from_point, to_point
ShapeType: typing.TypeAlias = typing.List[LineType]  # lines making up the shape
GlyphType: typing.TypeAlias = typing.Tuple[bytes, str, float]  # bytes, text, width


class Source(Pipe):
    """Content-stream interpreter and event source for the PDF pipeline."""

    #
    # CONSTRUCTOR
    #

    def __init__(self):
        """Register the supported operators and initialize the source state."""
        super().__init__()
        from borb.pdf.toolkit.source.operator.operator import Operator
        from borb.pdf.toolkit.source.operator.operator_BDC import OperatorBDC
        from borb.pdf.toolkit.source.operator.operator_BI import OperatorBI
        from borb.pdf.toolkit.source.operator.operator_ucase_b import OperatorB
        from borb.pdf.toolkit.source.operator.operator_b import Operatorb
        from borb.pdf.toolkit.source.operator.operator_BMC import OperatorBMC
        from borb.pdf.toolkit.source.operator.operator_BT import OperatorBT
        from borb.pdf.toolkit.source.operator.operator_BX import OperatorBX
        from borb.pdf.toolkit.source.operator.operator_ucase_b_star import OperatorBStar
        from borb.pdf.toolkit.source.operator.operator_b_star import OperatorbStar
        from borb.pdf.toolkit.source.operator.operator_c import Operatorc
        from borb.pdf.toolkit.source.operator.operator_cm import Operatorcm
        from borb.pdf.toolkit.source.operator.operator_ucase_cs import OperatorCS
        from borb.pdf.toolkit.source.operator.operator_cs import Operatorcs
        from borb.pdf.toolkit.source.operator.operator_d0 import Operatord0
        from borb.pdf.toolkit.source.operator.operator_d1 import Operatord1
        from borb.pdf.toolkit.source.operator.operator_d import Operatord
        from borb.pdf.toolkit.source.operator.operator_Do import OperatorDo
        from borb.pdf.toolkit.source.operator.operator_DP import OperatorDP
        from borb.pdf.toolkit.source.operator.operator_EI import OperatorEI
        from borb.pdf.toolkit.source.operator.operator_EMC import OperatorEMC
        from borb.pdf.toolkit.source.operator.operator_ET import OperatorET
        from borb.pdf.toolkit.source.operator.operator_EX import OperatorEX
        from borb.pdf.toolkit.source.operator.operator_f import Operatorf
        from borb.pdf.toolkit.source.operator.operator_ucase_f import OperatorF
        from borb.pdf.toolkit.source.operator.operator_f_star import OperatorfStar
        from borb.pdf.toolkit.source.operator.operator_ucase_g import OperatorG
        from borb.pdf.toolkit.source.operator.operator_g import Operatorg
        from borb.pdf.toolkit.source.operator.operator_gs import Operatorgs
        from borb.pdf.toolkit.source.operator.operator_h import Operatorh
        from borb.pdf.toolkit.source.operator.operator_ID import OperatorID
        from borb.pdf.toolkit.source.operator.operator_i import Operatori
        from borb.pdf.toolkit.source.operator.operator_ucase_j import OperatorJ
        from borb.pdf.toolkit.source.operator.operator_j import Operatorj
        from borb.pdf.toolkit.source.operator.operator_ucase_k import OperatorK
        from borb.pdf.toolkit.source.operator.operator_k import Operatork
        from borb.pdf.toolkit.source.operator.operator_l import Operatorl
        from borb.pdf.toolkit.source.operator.operator_m import Operatorm
        from borb.pdf.toolkit.source.operator.operator_ucase_m import OperatorM
        from borb.pdf.toolkit.source.operator.operator_MP import OperatorMP
        from borb.pdf.toolkit.source.operator.operator_n import Operatorn
        from borb.pdf.toolkit.source.operator.operator_ucase_q import OperatorQ
        from borb.pdf.toolkit.source.operator.operator_q import Operatorq
        from borb.pdf.toolkit.source.operator.operator_re import Operatorre
        from borb.pdf.toolkit.source.operator.operator_rg import Operatorrg
        from borb.pdf.toolkit.source.operator.operator_ucase_rg import OperatorRG
        from borb.pdf.toolkit.source.operator.operator_ri import Operatorri
        from borb.pdf.toolkit.source.operator.operator_ucase_sc import OperatorSC
        from borb.pdf.toolkit.source.operator.operator_sc import Operatorsc
        from borb.pdf.toolkit.source.operator.operator_ucase_scn import OperatorSCN
        from borb.pdf.toolkit.source.operator.operator_scn import Operatorscn
        from borb.pdf.toolkit.source.operator.operator_sh import Operatorsh
        from borb.pdf.toolkit.source.operator.operator_ucase_s import OperatorS
        from borb.pdf.toolkit.source.operator.operator_Tc import OperatorTc
        from borb.pdf.toolkit.source.operator.operator_Td import OperatorTd
        from borb.pdf.toolkit.source.operator.operator_ucase_td import OperatorTD
        from borb.pdf.toolkit.source.operator.operator_Tf import OperatorTf
        from borb.pdf.toolkit.source.operator.operator_ucase_tj import OperatorTJ
        from borb.pdf.toolkit.source.operator.operator_Tj import OperatorTj
        from borb.pdf.toolkit.source.operator.operator_TL import OperatorTL
        from borb.pdf.toolkit.source.operator.operator_Tm import OperatorTm
        from borb.pdf.toolkit.source.operator.operator_Tr import OperatorTr
        from borb.pdf.toolkit.source.operator.operator_Ts import OperatorTs
        from borb.pdf.toolkit.source.operator.operator_Tw import OperatorTw
        from borb.pdf.toolkit.source.operator.operator_Tz import OperatorTz
        from borb.pdf.toolkit.source.operator.operator_T_star import OperatorTStar
        from borb.pdf.toolkit.source.operator.operator_v import Operatorv
        from borb.pdf.toolkit.source.operator.operator_w import Operatorw
        from borb.pdf.toolkit.source.operator.operator_ucase_w import OperatorW
        from borb.pdf.toolkit.source.operator.operator_W_star import OperatorWStar
        from borb.pdf.toolkit.source.operator.operator_y import Operatory
        from borb.pdf.toolkit.source.operator.operator_double_quote import (
            OperatorDoubleQuote,
        )
        from borb.pdf.toolkit.source.operator.operator_single_quote import (
            OperatorSingleQuote,
        )

        self.operators: typing.List[Operator] = [  # type: ignore[annotation-unchecked]
            OperatorB(),
            Operatorb(),
            OperatorBStar(),
            OperatorbStar(),
            OperatorBDC(),
            OperatorBI(),
            OperatorBMC(),
            OperatorBT(),
            OperatorBX(),
            Operatorc(),
            Operatorcm(),
            OperatorCS(),
            Operatorcs(),
            Operatord(),
            Operatord0(),
            Operatord1(),
            OperatorDo(),
            OperatorDP(),
            OperatorEI(),
            OperatorEMC(),
            OperatorET(),
            OperatorEX(),
            OperatorF(),
            Operatorf(),
            OperatorfStar(),
            OperatorG(),
            Operatorg(),
            Operatorgs(),
            Operatorh(),
            Operatori(),
            OperatorID(),
            OperatorJ(),
            Operatorj(),
            OperatorK(),
            Operatork(),
            Operatorl(),
            OperatorM(),
            Operatorm(),
            OperatorMP(),
            Operatorn(),
            OperatorQ(),
            Operatorq(),
            Operatorre(),
            OperatorRG(),
            Operatorrg(),
            Operatorri(),
            OperatorS(),
            OperatorSC(self),
            Operatorsc(self),
            OperatorSCN(self),
            Operatorscn(self),
            Operatorsh(),
            OperatorTStar(),
            OperatorTc(),
            OperatorTD(),
            OperatorTd(),
            OperatorTf(),
            OperatorTJ(),
            OperatorTj(),
            OperatorTL(),
            OperatorTm(),
            OperatorTr(),
            OperatorTs(),
            OperatorTw(),
            OperatorTz(),
            Operatorv(),
            OperatorW(),
            Operatorw(),
            OperatorWStar(),
            Operatory(),
            OperatorSingleQuote(),
            OperatorDoubleQuote(),
        ]
        self.color_rendering_intent: name = name("DeviceRGB")  # type: ignore[annotation-unchecked]
        self.dash_array: typing.List[int] = []  # type: ignore[annotation-unchecked]
        self.dash_phase: int = 0  # type: ignore[annotation-unchecked]
        self.font_size: float = 0  # type: ignore[annotation-unchecked]
        self.line_width: float = 0  # type: ignore[annotation-unchecked]
        self.horizontal_scaling: float = 100  # type: ignore[annotation-unchecked]
        self.word_spacing: float = 0  # type: ignore[annotation-unchecked]
        self.character_spacing: float = 0  # type: ignore[annotation-unchecked]
        self.flatness_tolerance: float = 0  # type: ignore[annotation-unchecked]
        self.graphics_state_stack: typing.List[dict] = []  # type: ignore[annotation-unchecked]
        self.is_in_compatibility_section: bool = False  # type: ignore[annotation-unchecked]
        self.leading: float = 0  # type: ignore[annotation-unchecked]
        self.line_cap_style: int = 0  # type: ignore[annotation-unchecked]
        self.line_join_style: int = 0  # type: ignore[annotation-unchecked]
        self.miter_limit: float = 0  # type: ignore[annotation-unchecked]
        self.non_stroke_color: Color = X11Color.BLACK  # type: ignore[annotation-unchecked]
        self.non_stroke_color_space: name = name("DeviceRGB")  # type: ignore[annotation-unchecked]
        self.path: typing.List[ShapeType] = []  # type: ignore[annotation-unchecked]
        self.stroke_color: Color = X11Color.BLACK  # type: ignore[annotation-unchecked]
        self.stroke_color_space: name = name("DeviceRGB")  # type: ignore[annotation-unchecked]
        self.font: Font = Standard14Fonts.get("Helvetica")  # type: ignore[annotation-unchecked]
        self.text_line_matrix: typing.List[typing.List[float]] = [  # type: ignore[annotation-unchecked]
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ]
        self.text_matrix: typing.List[typing.List[float]] = [  # type: ignore[annotation-unchecked]
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ]
        self.text_rendering_mode: int = 0  # type: ignore[annotation-unchecked]
        self.text_rise: float = 0  # type: ignore[annotation-unchecked]
        self.transformation_matrix: typing.List[typing.List[float]] = [  # type: ignore[annotation-unchecked]
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.0, 0.0, 1.0],
        ]
        self.__page: typing.Optional[Page] = None  # type: ignore[annotation-unchecked]

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def fill(
        self,
        fill_color: Color,
        shape: ShapeType,
        use_even_odd_rule: bool,
    ):
        """Send a shape-fill event for the current page if a downstream pipe is set.

        :param fill_color: Color used to fill the shape.
        :param shape: Path to fill.
        :param use_even_odd_rule: Whether to use even-odd rather than nonzero winding.
        """
        next: typing.Optional[Pipe] = self.get_next()
        if next is None:
            return
        from borb.pdf.toolkit.source.event.shape_fill_event import ShapeFillEvent

        assert self.__page is not None
        next.process(
            ShapeFillEvent(
                fill_color=fill_color,
                shape=shape,
                use_even_odd_rule=use_even_odd_rule,
                page=self.__page,
            )
        )

    def image(
        self,
        x: float,
        y: float,
        width: float,
        height: float,
        image: PDFType,
        xobject_resource: name,
    ) -> None:
        """Send an image event for the current page if a downstream pipe is set.

        :param x: Horizontal position in user space.
        :param y: Vertical position in user space.
        :param width: Display width in user space.
        :param height: Display height in user space.
        :param image: Image payload from the content stream interpreter.
        :param xobject_resource: Name of the image XObject resource.
        """
        next: typing.Optional[Pipe] = self.get_next()
        if next is None:
            return
        from borb.pdf.toolkit.source.event.image_event import ImageEvent

        assert self.__page is not None
        next.process(
            ImageEvent(
                x=x,
                y=y,
                width=width,
                height=height,
                image=image,
                xobject_resource=xobject_resource,
                page=self.__page,
            )
        )

    def process(self, event: Event) -> None:
        """Forward the event to the next pipe if one is configured."""
        next: typing.Optional[Pipe] = self.get_next()
        if next is not None:
            next.process(event)

    def process_page(self, page: Page) -> None:
        """Decode and interpret a page’s content streams.

        Parse operands with the content-stream visitor, then dispatch recognized
        operators with their operands. The caller sends the end-page event.

        :param page: Page whose Contents entry is interpreted.
        """
        # fmt: off
        from borb.pdf.toolkit.source.operator.operator import Operator
        from borb.pdf.toolkit.source.operator.operator_BI import OperatorBI
        self.operators = sorted(self.operators, key=lambda x: x.get_name())
        self.operators = sorted(self.operators, key=lambda x: len(x.get_name()), reverse=True)
        # fmt: on

        # set __page
        self.__page = page

        # decompress /Contents /Bytes

        content_stream_bytes: bytes = b""
        if isinstance(page["Contents"], list):
            content_stream_bytes = b"".join(
                [decode_stream(cs).get("DecodedBytes", b"") for cs in page["Contents"]]
            )
        if isinstance(page["Contents"], stream):
            content_stream_bytes = decode_stream(page["Contents"]).get(
                "DecodedBytes", b""
            )
        content_stream_bytes = bytes(content_stream_bytes)

        # re-use the visitor(s)
        visitor: ContentStreamLevelFacadeVisitor = ContentStreamLevelFacadeVisitor()
        operands: typing.List[
            typing.Union[PDFType, typing.Literal[b"<<"], typing.Literal[b"["]]
        ] = []
        i: int = 0
        while i < len(content_stream_bytes):

            # process things using DocumentLevelFacadeVisitor
            operand_and_pos = visitor.visit(content_stream_bytes[i:])
            if operand_and_pos is not None:
                operands += [operand_and_pos[0]]
                i += operand_and_pos[1]
                continue

            # space
            if content_stream_bytes[i : i + 1] == b" ":
                i += 1
                continue

            # newline
            if content_stream_bytes[i : i + 2] == b"\n\r":
                i += 2
                continue
            if content_stream_bytes[i : i + 2] == b"\r\n":
                i += 2
                continue
            if content_stream_bytes[i : i + 1] == b"\n":
                i += 1
                continue
            if content_stream_bytes[i : i + 1] == b"\r":
                i += 1
                continue

            # operators
            j = i + 1
            while j <= len(content_stream_bytes) and any(
                [
                    x.get_name().startswith(content_stream_bytes[i:j].decode())
                    for x in self.operators
                ]
            ):
                j += 1
            j -= 1
            operator_code: str = content_stream_bytes[i:j].decode()
            operator: typing.Optional[Operator] = next(
                iter([x for x in self.operators if x.get_name() == operator_code]), None
            )
            if operator is not None:
                args: typing.List[PDFType] = []
                for _ in range(0, operator.get_number_of_operands()):
                    args += [operands.pop(-1)]  # type: ignore[list-item]
                args.reverse()
                # BI consumes binary image data directly from the content stream.
                if isinstance(operator, OperatorBI):
                    operator.set_content_stream_bytes(
                        content_stream_bytes=content_stream_bytes, position=j
                    )

                # print(f'pos:{i}, op: {operator.get_name()}, args: {args}')
                operator.apply(
                    operands=args,  # type: ignore[arg-type]
                    page=page,
                    source=self,
                )
                i = j
                # BI has consumed everything up to and including EI.
                if isinstance(operator, OperatorBI):
                    i = operator.get_content_stream_bytes_position()
                continue

            # move ahead 1 byte
            i += 1

    def stroke(self, line_width: float, shape: ShapeType, stroke_color: Color):
        """Send a shape-stroke event for the current page if a downstream pipe is set.

        :param line_width: Width of the stroke.
        :param shape: Path to stroke.
        :param stroke_color: Color used to stroke the shape.
        """
        next: typing.Optional[Pipe] = self.get_next()
        if next is None:
            return
        from borb.pdf.toolkit.source.event.shape_stroke_event import ShapeStrokeEvent

        assert self.__page is not None
        next.process(
            ShapeStrokeEvent(
                line_width=line_width,
                shape=shape,
                stroke_color=stroke_color,
                page=self.__page,
            )
        )

    def text(
        self,
        fill_color: Color,
        font_size: float,
        font: Font,
        height: float,
        s: str,
        stroke_color: Color,
        text_rendering_mode: int,
        width: float,
        x: float,
        y: float,
        glyph_positions: typing.List[typing.Tuple[float, float]],
    ):
        """Send a text event for the current page if a downstream pipe is set.

        :param fill_color: Text fill color.
        :param font_size: Effective font size.
        :param font: Font used for the text.
        :param height: Height of the text bounds in user space.
        :param s: Decoded text.
        :param stroke_color: Text stroke color.
        :param text_rendering_mode: PDF text rendering mode.
        :param width: Width of the text bounds in user space.
        :param x: Horizontal position in user space.
        :param y: Vertical position in user space.
        """
        next: typing.Optional[Pipe] = self.get_next()
        if next is None:
            return
        from borb.pdf.toolkit.source.event.text_event import TextEvent

        assert self.__page is not None
        next.process(
            TextEvent(
                stroke_color=stroke_color,
                fill_color=fill_color,
                font_size=font_size,
                font=font,
                glyph_positions=glyph_positions,
                height=height,
                page=self.__page,
                s=s,
                text_rendering_mode=text_rendering_mode,
                width=width,
                x=x,
                y=y,
            )
        )
