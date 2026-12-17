# ImageEvent

`ImageEvent` represents one raster-image placement on a PDF page. Borb's
source emits an event each time the image is painted, so multiple events can
refer to the same image resource.

## Public API

| Method | Returns |
| --- | --- |
| `get_image()` | The original PDF payload, unchanged. It is not necessarily a standalone image file. |
| `get_image_as_pil_image()` | A new Pillow RGBA image, or `UnidentifiedImageError` if no decoder succeeds. |
| `get_page()`, `get_xobject_resource()` | The associated page and image resource name. |
| `get_x()`, `get_y()`, `get_width()`, `get_height()` | Placement geometry in PDF user space, not decoded pixel dimensions. |

## How decoding works

Pillow first tries the payload as a standalone image. If that fails, the
format-specific fallbacks look up the image XObject in the associated page's
resources. The dictionary supplies information that may be missing from the
payload itself: dimensions, filters, color space, and masks.

```mermaid
flowchart TD
    EVENT["ImageEvent"] --> RAW["get_image returns the original payload"]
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

The first successful decoder wins. A decoder can decline an image by returning
`None`; the loop also advances after an `OSError`, `ValueError`, or
`zlib.error`. Shared helpers handle the XObject lookup, bounded decompression,
and palette reads. Each decoder still applies its own format-specific checks.

## Supported images and corpus fixtures

Numbers refer to four-digit filenames in
[`borb-pdf-corpus/first-page-pdf`](https://github.com/borb-pdf/borb-pdf-corpus/tree/master/first-page-pdf).
A fixture can contain several image types. The table lists the image type that
each fixture exercises, not every image in that document. Rows follow decoder
attempt order.

| Image type                                                                                                                  | Decoder                                  | Corpus fixtures                                 |
| --------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------- | ----------------------------------------------- |
| Standalone JPEG, including RGB, grayscale, and CMYK                                                                         | `__get_image_directly`                   | `0017` (CMYK), `0021` (RGB), `0063` (grayscale) |
| Plain 8-bit Flate samples in DeviceGray, DeviceRGB, or DeviceCMYK, without a mask or predictor                              | `__get_flate_image`                      | `0037` (RGB), `0031` (CMYK)                     |
| 8-bit Flate RGB with a same-size soft mask and a black matte; the decoder removes the matte before returning straight alpha | `__get_flate_black_matte_image`          | `0024`, `0038`, `0072`, `0142`                  |
| 8-bit Flate with PNG Predictor 15 in the color stream, soft mask, or both                                                   | `__get_png_predictor_image`              | `0026`, `0062`, `0115`, `0120`, `0141`          |
| Plain 8-bit Flate device-color samples with a same-size 8-bit DeviceGray soft mask                                          | `__get_flate_image_with_soft_mask`       | `0021`                                          |
| 8-bit Indexed image with a DeviceCMYK palette and no mask                                                                   | `__get_indexed_cmyk_image`               | `0017`                                          |
| Standalone 1-bit CCITT Group 4 grayscale image, not a stencil                                                               | `__get_ccitt_group4_image`               | `0013`                                          |
| 8-bit Indexed image with a DeviceRGB palette and no mask or predictor                                                       | `__get_indexed_rgb_image`                | `0107`                                          |
| Unmasked 8-bit Flate ICCBased RGB, converted to sRGB using the embedded profile                                             | `__get_flate_icc_rgb_image`              | `0116`                                          |
| RGB JPEG inside a Flate stream (`FlateDecode` followed by `DCTDecode`)                                                      | `__get_flate_wrapped_jpeg_image`         | `0073`                                          |
| Packed Indexed RGB with a color-key `/Mask`                                                                                 | `__get_indexed_rgb_color_key_image`      | `0063` (2-bit)                                  |
| 1-bit Indexed RGB with a 1-bit DeviceGray soft mask; the color tile is resized to preserve the mask resolution              | `__get_indexed_rgb_1bit_soft_mask_image` | `0044`, `0050`, `0083`, `0109`                  |

Pillow must be installed. Group 4 requires TIFF decoding in the Pillow build,
and ICC conversion requires Pillow's `ImageCms` support.

Decoding an event is not the same as rendering the page. The returned RGBA
image has no page placement, clipping, or graphics-state compositing baked in.
The table covers the listed combinations only, not arbitrary filter chains,
stencil masks, or all possible color-space and mask combinations.