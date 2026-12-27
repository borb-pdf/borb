#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Interpret PDF page content streams and emit processing events."""

from __future__ import annotations

import typing

from borb.pdf.color.x11_color import X11Color
from borb.pdf.document import Document
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.page import Page
from borb.pdf.primitives import name, stream
from borb.pdf.toolkit.event import Event
from borb.pdf.toolkit.pipe import Pipe
from borb.pdf.visitor.read.compression.decode_stream import decode_stream
from borb.pdf.visitor.read.facade.content_stream_level_facade_visitor import (
    ContentStreamLevelFacadeVisitor,
)

if typing.TYPE_CHECKING:
    from borb.pdf.color.color import Color
    from borb.pdf.font.font import Font
    from borb.pdf.primitives import PDFType

PointType: typing.TypeAlias = typing.Tuple[float, float]  # x, y
LineType: typing.TypeAlias = typing.Tuple[PointType, PointType]  # from_point, to_point
ShapeType: typing.TypeAlias = typing.List[LineType]  # lines making up the shape
GlyphType: typing.TypeAlias = typing.Tuple[bytes, str, float]  # bytes, text, width
ResourceStackType: typing.TypeAlias = typing.List[typing.Union[Document, Page, stream]]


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
        self.resource_stack: ResourceStackType = []  # type: ignore[annotation-unchecked]

    #
    # PRIVATE
    #

    def __get_page(self) -> Page:
        """Return the physical page associated with the active content stream."""
        for resource in reversed(self.resource_stack):
            if isinstance(resource, Page):
                return resource
        raise ValueError("The resource stack does not contain a page.")

    def __get_resources(self) -> dict:
        """Return the resource dictionary applicable to the current stream."""
        # A form with its own Resources dictionary has an independent scope.
        # Legacy forms without Resources inherit from the page, not another form.
        scopes = self.resource_stack
        if scopes:
            last_scope = scopes[-1]
            if isinstance(last_scope, stream) and "Resources" not in last_scope:
                scopes = [scope for scope in scopes if not isinstance(scope, stream)]

        # Search from the innermost scope outwards. A Resources entry ends
        # the search, even if it is empty; it is not merged with its parent.
        for scope in reversed(scopes):
            if "Resources" not in scope:
                continue
            resources = scope.get("Resources")
            if not isinstance(resources, dict):
                return {}
            return resources

        # No scope declares resources.
        return {}

    def __process_content_stream(self, content_stream_bytes: bytes, page: Page) -> None:
        """Interpret decoded page or form content with the registered operators."""
        from borb.pdf.toolkit.source.operator.operator import Operator
        from borb.pdf.toolkit.source.operator.operator_BI import OperatorBI

        # re-use the visitor(s)
        visitor: ContentStreamLevelFacadeVisitor = ContentStreamLevelFacadeVisitor()
        # Bind the stream once. The existing visitor can parse at absolute
        # offsets, so recursive forms need no new parser or stream copies.
        visitor.visit(content_stream_bytes)
        operands: typing.List[
            typing.Union[PDFType, typing.Literal[b"<<"], typing.Literal[b"["]]
        ] = []
        i: int = 0
        while i < len(content_stream_bytes):

            # process operands using the content-stream visitor
            operand_and_pos = visitor.visit(i)
            if operand_and_pos is not None:
                operands += [operand_and_pos[0]]
                i = operand_and_pos[1]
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

                # Use the registered operator instance, including wrappers
                # installed by callers such as FontUsagePipe.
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

    def __process_document(self, document: Document) -> None:
        """Interpret each page in document order."""
        for page_nr in range(document.get_number_of_pages()):
            self.process(what=document.get_page(page_nr), resource_stack=[document])

    def __process_page(self, page: Page) -> None:
        """Collect the page contents and interpret them as a single stream."""
        from borb.pdf.toolkit.source.event.end_page_event import EndPageEvent

        document = page.get_document()
        # A detached Page has no Document scope.
        self.resource_stack = [page]
        if document is not None:
            self.resource_stack = [document, page]

        content_stream_bytes: bytes = b""
        contents = page.get("Contents")
        # /Contents may be an array of streams or a single stream.
        if isinstance(contents, list):
            content_stream_bytes = b"".join(
                decode_stream(cs).get("DecodedBytes", b"") for cs in contents
            )
        elif isinstance(contents, stream):
            content_stream_bytes = bytes(
                decode_stream(contents).get("DecodedBytes", b"")
            )
        # Interpret all page bytes before emitting a single end-page event.
        self.process(what=content_stream_bytes, resource_stack=self.resource_stack)
        self.process(what=EndPageEvent(page=page))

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

        next.process(
            ShapeFillEvent(
                fill_color=fill_color,
                shape=shape,
                use_even_odd_rule=use_even_odd_rule,
                page=self.__get_page(),
            )
        )

    def get_image_bounds(self) -> typing.Tuple[float, float, float, float]:
        """Return page-space image bounds, with dimensions of at least one point."""
        # An image occupies the unit square in image space. Transform all
        # four corners, not just its origin, to include rotation and shear.
        m = self.transformation_matrix
        xs = [
            m[2][0],
            m[2][0] + m[0][0],
            m[2][0] + m[1][0],
            m[2][0] + m[0][0] + m[1][0],
        ]
        ys = [
            m[2][1],
            m[2][1] + m[0][1],
            m[2][1] + m[1][1],
            m[2][1] + m[0][1] + m[1][1],
        ]
        return min(xs), min(ys), max(max(xs) - min(xs), 1), max(max(ys) - min(ys), 1)

    def get_resource(
        self, resource_name: name, resource_type: str
    ) -> typing.Optional[PDFType]:
        """Return a named resource from the active resource dictionary, if present."""
        resources = self.__get_resources().get(resource_type, {})

        # The requested category may be absent or malformed.
        if not isinstance(resources, dict):
            return None
        return resources.get(resource_name)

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

        next.process(
            ImageEvent(
                x=x,
                y=y,
                width=width,
                height=height,
                image=image,
                xobject_resource=xobject_resource,
                page=self.__get_page(),
                resources=self.__get_resources(),
            )
        )

    def process(
        self,
        what: typing.Union[Document, Page, bytes, Event],
        resource_stack: typing.Optional[ResourceStackType] = None,
    ) -> None:
        """Interpret a document, page, or decoded content stream, or forward an event.

        :param what: Object or bytes to process, or an event to forward.
        :param resource_stack: Optional document, page and enclosing form scopes.
            The active stack is restored when processing finishes, even on errors.
        """
        # Events have already been interpreted; send them downstream.
        if isinstance(what, Event):
            next: typing.Optional[Pipe] = self.get_next()
            if next is not None:
                next.process(what)
            return

        previous_stack = self.resource_stack
        # Work with a copy so nested content can modify its own resource scope.
        if resource_stack is None:
            self.resource_stack = list(previous_stack)
        else:
            self.resource_stack = list(resource_stack)
        try:
            # A document delegates to its pages in document order.
            if isinstance(what, Document):
                self.__process_document(document=what)
                return

            # A page gathers its content streams and emits one end-page event.
            if isinstance(what, Page):
                self.__process_page(page=what)
                return

            # Decoded bytes can belong to a page or a nested form.
            if isinstance(what, bytes):
                # Standalone bytes are also useful for operator tests or tools
                # that do not yet have a document. Give their events a page.
                if not self.resource_stack:
                    document = Document()
                    page = Page()
                    document.append_page(page)
                    self.resource_stack = [document, page]
                # Prefer longer operator names and sort names of equal length.
                self.operators = sorted(self.operators, key=lambda x: x.get_name())
                self.operators = sorted(
                    self.operators, key=lambda x: len(x.get_name()), reverse=True
                )
                self.__process_content_stream(
                    content_stream_bytes=what, page=self.__get_page()
                )
                return

            # No interpreter is registered for this input type.
            raise TypeError("Source requires a Document, Page, bytes or Event.")
        finally:
            # Restore the caller's scope even if a nested operator raises.
            self.resource_stack = previous_stack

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

        next.process(
            ShapeStrokeEvent(
                line_width=line_width,
                shape=shape,
                stroke_color=stroke_color,
                page=self.__get_page(),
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
        :param glyph_positions: Page-space origins reported for the decoded characters.
        """
        next: typing.Optional[Pipe] = self.get_next()
        if next is None:
            return
        from borb.pdf.toolkit.source.event.text_event import TextEvent

        next.process(
            TextEvent(
                stroke_color=stroke_color,
                fill_color=fill_color,
                font_size=font_size,
                font=font,
                glyph_positions=glyph_positions,
                height=height,
                page=self.__get_page(),
                s=s,
                text_rendering_mode=text_rendering_mode,
                width=width,
                x=x,
                y=y,
            )
        )
