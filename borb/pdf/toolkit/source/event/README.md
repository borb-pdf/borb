# PDF image events

The `borb.pdf.toolkit.source.event` package defines events emitted by
[`Source`](../operator/source.py). This README covers
[`ImageEvent`](image_event.py), which records a raster image painted on a PDF
page. If the same resource is painted more than once, each placement emits
a separate event.

## Image data and placement

| Method | Returns |
| --- | --- |
| `get_image()` | The stored payload. For an XObject this is the original image payload; inline images may have been wrapped in a standalone image format. |
| `get_image_as_pil_image()` | A new Pillow RGBA image. Raises `UnidentifiedImageError` if no decoder succeeds. |
| `get_page()`, `get_xobject_resource_name()` | The associated page and image resource name. |
| `get_x()`, `get_y()`, `get_width()`, `get_height()` | Placement geometry in PDF user space, not decoded pixel dimensions. |

## Decode an image

Pillow first tries the payload as a standalone image. If that fails, the
format-specific fallbacks look up the image XObject in the resource dictionary
that was active when the event was emitted. This may belong to a nested Form
XObject rather than the associated page. The dictionary supplies information that may be missing from the
payload itself: dimensions, filters, color space, and masks.

```mermaid
flowchart TD
    EVENT["ImageEvent"] --> RAW["get_image returns the stored payload"]
    EVENT --> PLACE["Placement getters return PDF user-space geometry"]
    EVENT --> DECODE["get_image_as_pil_image"]
    DECODE --> BYTES{"Payload is bytes or bytearray?"}
    BYTES -->|No| ERROR["Raise UnidentifiedImageError"]
    BYTES -->|Yes| DIRECT["Try opening directly with Pillow"]
    DIRECT -->|Decoded| RGBA["Return a new Pillow RGBA image"]
    DIRECT -->|Not decoded| NEXT{"Any PDF-specific decoders left?"}
    NEXT -->|No| ERROR
    NEXT -->|Yes| TRY["Try the next decoder"]
    TRY --> XOBJECT["Look up the image XObject and read its stream metadata"]
    XOBJECT --> MATCH{"Did the decoder return an image?"}
    MATCH -->|Yes| RGBA
    MATCH -->|None or a handled decode error| NEXT
```

Decoders run in order until one succeeds. A decoder can decline an image by returning
`None`; the loop also advances after an `OSError`, `ValueError`, or
`zlib.error`. Shared helpers handle the XObject lookup, bounded decompression,
and palette reads. Each decoder still applies its own format-specific checks.

## Supported image types and fixtures

Numbers refer to four-digit filenames in
[`borb-pdf-corpus/first-page-pdf`](https://github.com/borb-pdf/borb-pdf-corpus/tree/master/first-page-pdf).
A fixture can contain several image types. The table lists the image type that
each fixture exercises, not every image in that document. Rows follow decoder
attempt order. A blank fixture column indicates a variant covered by the
unit tests without naming an individual corpus PDF.

| Image type | Decoder | Corpus fixtures |
| --- | --- | --- |
| Standalone JPEG, including RGB, grayscale, and CMYK | `__get_image_directly` | `0017` (CMYK), `0021` (RGB), `0063` (grayscale) |
| JPEG 2000 with a consistent off-by-one tile-part count; the decoder repairs only the count fields in a copy of the codestream | `__get_repaired_jpx_image` | `0490` |
| Plain 8-bit Flate samples in DeviceGray, DeviceRGB, or DeviceCMYK, without a mask or predictor | `__get_flate_image` | `0037` (RGB), `0031` (CMYK) |
| 8-bit Flate RGB with a same-size soft mask and a black matte; the decoder removes the matte before returning straight alpha | `__get_flate_black_matte_image` | `0024`, `0038`, `0072`, `0142` |
| 8-bit Flate with PNG Predictor 15 in the color stream, soft mask, or both | `__get_png_predictor_image` | `0026`, `0062`, `0115`, `0120`, `0141` |
| Plain 8-bit Flate device-color samples with a same-size 8-bit DeviceGray soft mask | `__get_flate_image_with_soft_mask` | `0021` |
| 8-bit Indexed image with a DeviceCMYK palette and no mask | `__get_indexed_cmyk_image` | `0017` |
| Standalone 1-bit CCITT Group 4 grayscale image, not a stencil; byte-aligned scanlines are supported | `__get_ccitt_group4_image` | `0013` |
| 8-bit Indexed image with a DeviceRGB palette and no mask or predictor | `__get_indexed_rgb_image` | `0107` |
| Unmasked 8-bit Flate ICCBased RGB, converted to sRGB using the embedded profile | `__get_flate_icc_rgb_image` | `0116` |
| RGB JPEG inside a Flate stream (`FlateDecode` followed by `DCTDecode`) | `__get_flate_wrapped_jpeg_image` | `0073` |
| Packed Indexed RGB with a color-key `/Mask` | `__get_indexed_rgb_color_key_image` | `0063` (2-bit) |
| 1-bit Indexed RGB with a 1-bit DeviceGray soft mask; the color tile is resized to preserve the mask resolution | `__get_indexed_rgb_1bit_soft_mask_image` | `0044`, `0050`, `0083`, `0109` |
| Indexed palettes in supported device, ICCBased, CalRGB, or spot color spaces; packed indices and supported masks, including differently sized grayscale JPEG soft masks | `__get_extended_indexed_image` | `0153`, `0279` |
| Raw or Flate samples of 1, 2, 4, 8, or 16 bits in supported color spaces, with supported TIFF or PNG predictors and soft masks; grayscale masks are decoded at their declared dimensions | `__get_extended_sample_image` | `0384` |
| ASCII85-wrapped CalRGB JPEG | `__get_cal_rgb_jpeg_image` | |
| CCITT Group 4 stencil, including byte-aligned scanlines | `__get_ccitt_group4_stencil` | `0267` |
| Raw or Flate stencil | `__get_flate_stencil` | `0418` |

Pillow must be installed. Group 4 requires TIFF decoding in the Pillow build,
ICC conversion requires Pillow's `ImageCms` support, and JPEG 2000 repair
requires Pillow's JPEG 2000 support.

Decoding an event is not the same as rendering the page. The returned RGBA
image has no page placement, clipping, or graphics-state compositing baked in.
The table covers the listed combinations only, not arbitrary filter chains or
all possible color-space and mask combinations. Standalone stencils return
black pixels with their coverage represented by alpha; the event does not
contain the originating paint color.
