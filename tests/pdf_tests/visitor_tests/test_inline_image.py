import pathlib
import zlib

from borb.pdf import Document, Page, PDF
from borb.pdf.font.simple_font.standard_14_fonts import Standard14Fonts
from borb.pdf.primitives import name, stream
from borb.pdf.toolkit.pipeline import Pipeline
from borb.pdf.toolkit.sink.get_images import GetImages
from borb.pdf.toolkit.sink.get_text import GetText
from borb.pdf.toolkit.source.operator.source import Source
from tests.test_case import TestCase


class TestInlineImage(TestCase):

    # fmt: off
    __CORPUS_DIR: pathlib.Path = pathlib.Path("/home/joris-schellekens/Code/borb-pdf-corpus")
    __FIRST_PAGE_DIR: pathlib.Path = __CORPUS_DIR / "first-page-pdf"
    # fmt: on

    def test_inline_image(self) -> None:
        d = Document()
        p = Page()
        d.append_page(p)

        # six grayscale pixels, including a false EI marker
        pixels = b" EI \x00\xff"

        p[name("Contents")] = stream(
            {
                name("Bytes"): zlib.compress(
                    b"q 60 0 0 10 100 200 cm "
                    b"BI /W 6 /H 1 /BPC 8 /CS /G ID " + pixels + b" EI Q\n"
                    b"BT /F1 12 Tf 100 180 Td (After image) Tj ET\n"
                )
            }
        )
        p[name("Resources")] = {
            name("Font"): {name("F1"): Standard14Fonts.get("Helvetica")}
        }

        # verify the number, dimensions and pixels of extracted images
        images = Pipeline([Source(), GetImages()]).process(d)
        self.assertEqual(len(images[0]), 1)
        image = images[0][0].convert("L")
        self.assertEqual(image.size, (6, 1))
        self.assertEqual(image.tobytes(), pixels)

        # verify processing resumes after the real EI marker
        text = Pipeline([Source(), GetText()]).process(d)
        self.assertIn("After image", text[0])

    def test_inline_image_icc_based(self) -> None:
        try:
            from PIL import ImageCms  # type: ignore[import-not-found]
        except ImportError:
            self.skipTest("Pillow with ICC support is required.")

        profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
        d = Document()
        p = Page()
        d.append_page(p)
        p[name("Resources")] = {
            name("Font"): {name("F1"): Standard14Fonts.get("Helvetica")},
            name("ColorSpace"): {
                name("CS1"): [
                    name("ICCBased"),
                    stream({name("Bytes"): zlib.compress(profile), name("N"): 3}),
                ]
            },
        }

        # Two three-component pixels, including a false EI marker.
        pixels = b" EI \x00\xff"
        p[name("Contents")] = stream(
            {
                name("Bytes"): zlib.compress(
                    b"q 60 0 0 10 100 200 cm "
                    b"BI /W 2 /H 1 /BPC 8 /CS /CS1 ID " + pixels + b" EI Q\n"
                    b"BT /F1 12 Tf 100 180 Td (After image) Tj ET\n"
                )
            }
        )

        images = Pipeline([Source(), GetImages()]).process(d)[0]
        self.assertEqual(len(images), 1)
        self.assertEqual(images[0].size, (2, 1))
        self.assertEqual(images[0].convert("RGB").tobytes(), pixels)
        text = Pipeline([Source(), GetText()]).process(d)
        self.assertIn("After image", text[0])

    def test_inline_images_from_0093(self) -> None:
        pdf = TestInlineImage.__FIRST_PAGE_DIR / "0093.pdf"
        if not pdf.is_file():
            self.skipTest("Corpus PDF not available.")
        d = PDF.read(where_from=pdf)
        assert d is not None

        # The second image is a two-pixel unfiltered ICCBased inline image.
        images = Pipeline([Source(), GetImages()]).process(d)[0]
        self.assertEqual(len(images), 2)
        self.assertEqual(images[1].size, (2, 1))
        self.assertEqual(images[1].tobytes(), b"\x00\x00\x00\xff" * 2)
        text = Pipeline([Source(), GetText()]).process(d)
        self.assertIn("Copyright", text[0])

    def test_inline_images_from_0492(self) -> None:
        d = PDF.read(
            where_from=pathlib.Path(TestInlineImage.__FIRST_PAGE_DIR / "0492.pdf")
        )
        assert d is not None

        images = Pipeline([Source(), GetImages()]).process(d)[0]

        self.assertEqual(len(images), 1866)
        self.assertEqual(images[0].size, (15, 1))
        self.assertEqual(images[-1].size, (11, 1))
        self.assertEqual(
            images[0].convert("RGB").getpixel((0, 0)),
            (251, 207, 115),
        )
        self.assertEqual(
            images[-1].convert("RGB").getpixel((0, 0)),
            (248, 195, 88),
        )
