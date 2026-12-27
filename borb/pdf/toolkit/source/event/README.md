# PDF image events

The `borb.pdf.toolkit.source.event` package defines events emitted by
[`Source`](../operator/source.py). This README covers
[`ImageEvent`](image_event.py), which records a raster image painted on a PDF
page. If the same resource is painted more than once, each placement emits
a separate event.

## Image data and placement

| Method | Returns |
| --- | --- |
| `get_image()` | The stored payload. For an XObject this is the original image payload; inline images may have been wrapped in a standalone image format or retained as an image stream. |
| `get_image_as_pil_image()` | A new Pillow RGBA image. Raises `UnidentifiedImageError` if no decoder succeeds. |
| `get_page()`, `get_xobject_resource_name()` | The associated page and image resource name. |
| `get_x()`, `get_y()`, `get_width()`, `get_height()` | Placement geometry in PDF user space, not decoded pixel dimensions. |

## Decode an image

`ImageEvent.get_image_as_pil_image()` resolves the image XObject in the resource
dictionary that was active when the event was emitted. This may belong to a
nested Form XObject rather than the associated page. The image stream supplies
the encoded payload, dimensions, filters, color space and masks.

Image events delegate decoding to
[`decode_image_stream`](../../../visitor/read/image_decoder/decode_image_stream.py).
Inline images supply their standalone image bytes or, for unfiltered ICCBased
samples, an image stream retaining the embedded color profile. The event retains the original payload and does not replace the bytes
of an XObject when decoding.

For the decoder order, supported image variants and fixtures, see the
[image decoder package](../../../visitor/read/image_decoder/README.md).

Decoding an event is not the same as rendering the page. The returned RGBA
image has no page placement, clipping or graphics-state compositing baked in.
Standalone stencils return black pixels with coverage represented by alpha;
the event does not contain the originating paint color.
