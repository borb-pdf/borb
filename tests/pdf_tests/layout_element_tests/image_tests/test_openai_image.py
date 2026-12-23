import base64
import io
import pathlib
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import Mock, patch

from PIL import Image as PILImage  # type: ignore[import-not-found]

from borb.pdf import OpenAIImage, Document, GetImages, Page, PDF, Pipeline, Source
from tests.test_case import TestCase


class TestOpenAIImage(TestCase):

    def setUp(self) -> None:
        # mock the OpenAI client so tests never consume API credits
        self.client = Mock()
        buffer = io.BytesIO()
        PILImage.new("RGB", (16, 16), (128, 128, 128)).save(buffer, format="PNG")
        self.client.images.generate.return_value = SimpleNamespace(
            data=[
                SimpleNamespace(b64_json=base64.b64encode(buffer.getvalue()).decode())
            ]
        )

        patcher = patch.dict(
            sys.modules,
            {"openai": SimpleNamespace(OpenAI=Mock(return_value=self.client))},
        )
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_openai_image(self) -> None:
        """Embed the image bytes returned by the API in a PDF."""
        d = Document()
        p = Page()
        d.append_page(p)

        image = OpenAIImage(prompt="A yellow bird", size=(100, 100))
        self.assertEqual(image.get_size(available_space=(400, 400)), (100, 100))
        image.paint(available_space=(50, 50, 400, 400), page=p)

        # verify the request and round-trip the generated image through a PDF
        self.client.images.generate.assert_called_once_with(
            model="gpt-image-2.6-sunburst",
            prompt="A yellow bird",
            size="1024x1024",
            quality="medium",
            output_format="png",
            n=1,
        )
        with tempfile.TemporaryDirectory() as directory:
            output = pathlib.Path(directory) / "test_openai_image.pdf"
            PDF.write(what=d, where_to=output)
            result = PDF.read(where_from=output)
            assert result is not None
            images = Pipeline([Source(), GetImages()]).process(result)[0]
            self.assertEqual(len(images), 1)
            self.assertEqual(images[0].size, (16, 16))
            self.assertEqual(images[0].convert("RGB").getpixel((0, 0)), (128, 128, 128))

    def test_openai_image_image_sizes(self) -> None:
        """Request the closest supported image size for the PDF layout."""
        for size, expected in (
            (None, "1024x1024"),
            ((100, 200), "1024x1536"),
            ((200, 100), "1536x1024"),
            ((100, 110), "1024x1024"),
        ):
            with self.subTest(size=size):
                OpenAIImage(prompt="A yellow bird", size=size)
                self.assertEqual(
                    self.client.images.generate.call_args.kwargs["size"], expected
                )

    def test_openai_image_missing_image_data(self) -> None:
        """Reject a successful API response that contains no image."""
        for data in (None, [], [SimpleNamespace(b64_json=None)]):
            self.client.images.generate.return_value = SimpleNamespace(data=data)
            with self.assertRaisesRegex(ValueError, "OpenAI returned no image data"):
                OpenAIImage(prompt="A yellow bird")

    def test_openai_image_missing_dependency(self) -> None:
        """Explain how to install the optional OpenAI SDK."""
        with patch.dict(sys.modules, {"openai": None}):
            with self.assertRaisesRegex(ImportError, "pip install openai"):
                OpenAIImage(prompt="A yellow bird")

    def test_openai_image_invalid_size(self) -> None:
        """Reject invalid dimensions before sending the request."""
        with self.assertRaisesRegex(ValueError, "must be positive"):
            OpenAIImage(prompt="A yellow bird", size=(100, 0))
        self.client.images.generate.assert_not_called()
