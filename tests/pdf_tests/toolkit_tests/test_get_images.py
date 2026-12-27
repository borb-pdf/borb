import pathlib
import random
import typing

from borb.pdf import (
    Document,
    Page,
    PageLayout,
    SingleColumnLayout,
    Paragraph,
    Image,
    X11Color,
    Lipsum,
    PDF,
)
from borb.pdf.toolkit.pipeline import Pipeline
from borb.pdf.toolkit.sink.get_images import GetImages
from borb.pdf.toolkit.source.operator.source import Source
from tests.test_case import TestCase


class TestGetImages(TestCase):

    # fmt: off
    CORPUS_DIR: pathlib.Path = pathlib.Path("/home/joris-schellekens/Code/borb-pdf-corpus/")
    FIRST_PAGE_PDF_DIR: pathlib.Path = CORPUS_DIR / "first-page-pdf"
    # fmt: on

    def test_get_images(self) -> None:

        # step 1: build PDF
        d: Document = Document()
        p: Page = Page()
        d.append_page(p)
        l: PageLayout = SingleColumnLayout(p)

        # add text
        random.seed(0)
        l.append_layout_element(
            Paragraph(
                Lipsum.generate_lorem_ipsum(32),
                font_size=20,
                font_color=X11Color.PRUSSIAN_BLUE,
            )
        )

        # add image
        l.append_layout_element(
            Image(
                bytes_path_pil_image_or_url="https://images.unsplash.com/photo-1732130318657-c8740c0f5215",
                size=(128, 128),
            )
        )

        # add text
        l.append_layout_element(Paragraph(Lipsum.generate_lorem_ipsum(512)))
        TestCase.write(what=d, where_to="test_get_images.pdf")

        # step 2: read PDF
        reopened: typing.Optional[Document] = TestCase.read("test_get_images.pdf")
        assert reopened is not None

        # step 3: process
        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(reopened)

        # step 4: check some stuff
        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) > 0

    def test_get_images_from_0013(self) -> None:
        # This PDF contains a 1-bit CCITT Group 4 image.

        # step 1: read PDF
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0013.pdf"
        )
        assert d is not None

        # step 2: process
        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 1

    def test_get_images_from_0017(self) -> None:
        # This PDF contains a Flate-compressed Indexed CMYK image and a CMYK JPEG.

        # step 1: read PDF
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0017.pdf"
        )
        assert d is not None

        # step 2: process
        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 2

    def test_get_images_from_0021(self) -> None:
        # This PDF contains JPEGs and Flate-compressed RGB images with grayscale soft masks.
        # Three additional images are painted by Form XObjects.

        # step 1: read PDF
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0021.pdf"
        )
        assert d is not None

        # step 2: process
        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 14

    def test_get_images_from_0024(self) -> None:
        # This PDF contains Flate-compressed RGB images with black-matte soft masks.

        # step 1: read PDF
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0024.pdf"
        )
        assert d is not None

        # step 2: process
        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 11

    def test_get_images_from_0026(self) -> None:
        # This PDF contains a Flate-compressed RGB image and a grayscale soft mask.
        # Both streams use PNG Predictor 15.

        # step 1: read PDF
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0026.pdf"
        )
        assert d is not None

        # step 2: process
        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 1

    def test_get_images_from_0037(self) -> None:
        # This PDF contains an unmasked, Flate-compressed RGB image.

        # step 1: read PDF
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0037.pdf"
        )
        assert d is not None

        # step 2: process
        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 1

    def test_get_images_from_0063(self) -> None:

        # This PDF paints six 2-bit Indexed RGB images with a color-key mask
        # and one grayscale JPEG.
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0063.pdf"
        )
        assert d is not None

        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 7

    def test_get_images_from_0073(self) -> None:

        # This PDF contains one RGB JPEG wrapped in Flate compression.
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0073.pdf"
        )
        assert d is not None

        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 1

    def test_get_images_from_0107(self) -> None:
        # This PDF contains a Flate-compressed Indexed RGB image.

        # step 1: read PDF
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0107.pdf"
        )
        assert d is not None

        # step 2: process
        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 1

    def test_get_images_from_0116(self) -> None:

        # This PDF contains 482 Flate-compressed ICCBased RGB strips and one JPEG.
        d: typing.Optional[Document] = PDF.read(
            where_from=TestGetImages.FIRST_PAGE_PDF_DIR / "0116.pdf"
        )
        assert d is not None

        images = Pipeline(
            [
                Source(),
                GetImages(),
            ]
        ).process(d)

        assert 0 in images
        assert isinstance(images[0], list)
        assert len(images[0]) == 483
