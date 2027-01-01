import pathlib
import tempfile

import segno  # type: ignore[import-not-found]

from borb.pdf import GetImages, PDF, Pipeline, Source
from borb.pdf.document import Document
from borb.pdf.layout_element.image.qr_code import QRCode
from borb.pdf.page import Page
from tests.test_case import TestCase


class TestQRCode(TestCase):

    def test_qr_code_micro(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        QRCode(
            qr_code_data="borbpdf.com",
            qr_code_type=QRCode.QRCodeType.MICRO,
            size=(100, 100),
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to="test_qr_code_micro.pdf")

    def test_qr_code_regular(self) -> None:
        d: Document = Document()

        p: Page = Page()
        d.append_page(p)

        # useful constant(s)
        x: int = p.get_size()[0] // 10
        y: int = p.get_size()[1] // 10
        w: int = p.get_size()[0] - 2 * (p.get_size()[0] // 10)
        h: int = p.get_size()[1] - 2 * (p.get_size()[1] // 10)

        QRCode(
            qr_code_data="http://borbpdf.com/",
            qr_code_type=QRCode.QRCodeType.REGULAR,
            size=(100, 100),
        ).paint(
            available_space=(x, y, w, h),
            page=p,
        )

        TestCase.write(what=d, where_to="test_qr_code_regular.pdf")

    def test_qr_code_module_orientation(self) -> None:
        # Compare every rendered module with the original row-major QR matrix.
        cases = [
            ("http://borbpdf.com/", QRCode.QRCodeType.REGULAR, segno.make_qr),
            ("borbpdf.com", QRCode.QRCodeType.MICRO, segno.make_micro),
        ]
        with tempfile.TemporaryDirectory() as directory:
            for data, qr_code_type, make_code in cases:
                with self.subTest(qr_code_type=qr_code_type):
                    matrix = [
                        [bool(module) for module in row]
                        for row in make_code(data).matrix
                    ]
                    # The symbols must be asymmetric to catch a transposition.
                    self.assertNotEqual(matrix, [list(row) for row in zip(*matrix)])

                    document = Document()
                    page = Page()
                    document.append_page(page)
                    QRCode(
                        qr_code_data=data, qr_code_type=qr_code_type, size=(210, 210)
                    ).paint((30, 30, 210, 210), page)
                    path = pathlib.Path(directory) / "qr.pdf"
                    PDF.write(document, path)
                    reopened = PDF.read(path)
                    assert reopened is not None
                    images = Pipeline([Source(), GetImages()]).process(reopened)[0]
                    self.assertEqual(len(images), 1)
                    with images[0].convert("L") as image:
                        rows, cols = len(matrix), len(matrix[0])
                        self.assertEqual(image.width % cols, 0)
                        self.assertEqual(image.height % rows, 0)
                        module_w, module_h = image.width // cols, image.height // rows
                        # JPEG encoding may slightly change pixel values. Sample
                        # the centre of each module to recover its binary value.
                        actual = [
                            [
                                image.getpixel(
                                    (
                                        x * module_w + module_w // 2,
                                        y * module_h + module_h // 2,
                                    )
                                )
                                < 128
                                for x in range(cols)
                            ]
                            for y in range(rows)
                        ]
                        self.assertEqual(actual, matrix)
