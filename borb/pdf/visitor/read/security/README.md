# PDF security

The `borb.pdf.visitor.read.security` package authenticates passwords and
decrypts content in PDFs that use the Standard security handler. The reader
applies the PDF crypt filters; the optional `cryptography` dependency
supplies the cipher primitives.

## Open a protected PDF

From this checkout, install the encryption extra:

```bash
python -m pip install -e '.[encryption]'
```

```python
from getpass import getpass

from borb.pdf import PDF

document = PDF.read("protected.pdf", password=getpass("PDF password: "))
```

Either the user or owner password can open a supported file. Omitting
`password` tries an empty password. Plain PDFs do not require the extra.
When the dependency is missing, a supported encrypted file raises an
`ImportError` with the install command. An incorrect password raises
`ValueError`; unsupported handlers or revisions raise `NotImplementedError`.

## Read path

```mermaid
flowchart TD
    Start["PDF.read(path, password=...)"] --> XRef["DocumentVisitor reads the cross-reference data"]
    XRef --> Probe["DocumentLevelFacadeVisitor probes the trailer without following references"]
    Probe --> Protected{"Trailer has /Encrypt?"}
    Protected -->|No| Resolve["Resolve the document's indirect objects"]
    Protected -->|Yes| Load["Read the plaintext encryption dictionary"]
    Load --> Handler["Select a SecurityHandler and authenticate"]
    Handler -->|Success| Resolve
    Handler -->|Failure| Reject["Raise an error; return no Document"]
    Resolve --> Object["ObjVisitor sets object_nr and generation_nr if a handler is present"]
    Object --> Strings["String visitors decrypt literal and hex strings when required"]
    Object --> Streams["ObjVisitor removes the stream crypt layer when required"]
    Streams --> Decode["Apply ordinary stream filters when decoding the stream"]
    Decode --> ObjectStream["If this is an object stream, parse its already-decrypted contents"]
    Strings --> Done["Return the parsed Document"]
    Decode --> Done
    ObjectStream --> Done
```

1. **Authenticate before resolving the document.**
   [DocumentVisitor](../document_visitor.py) reads the cross-reference data.
   [DocumentLevelFacadeVisitor](../facade/document_level_facade_visitor.py)
   then makes a first pass over the trailer without following references.
   If `/Encrypt` is an indirect reference, the facade reads that dictionary
   before enabling decryption. The trailer's `/ID` is passed to the handler
   factory; the legacy handler uses its first value. After authentication,
   the facade reads the trailer again and resolves the document normally.
2. **Track the indirect object being read.** [ObjVisitor](../obj_visitor.py)
   takes `object_nr` and `generation_nr` from the indirect object header.
   It sets both fields on the document's handler when reading the object
   body and restores the previous values in `finally`. This lets an
   indirect reference temporarily use its own numbers without changing
   which object owns the surrounding strings or stream.
3. **Decrypt at the point of use.**
   [StrVisitor](../str_visitor.py) and [HexStrVisitor](../hex_str_visitor.py)
   pass string bytes to the handler through the facade. `ObjVisitor` passes
   stream bytes through the handler before ordinary decoding, such as
   Flate decompression. An explicit `/Crypt` filter is handled here and
   removed from the list of ordinary filters. The handler uses the declared
   filters for strings, streams and embedded files; an Identity filter
   leaves bytes unchanged.
4. **Do not decrypt plaintext twice.** The encryption dictionary and
   cross-reference streams are not decrypted. Metadata streams can also be
   left clear, depending on the encryption settings. Objects stored in an
   object stream are parsed from the decrypted and decoded container, so
   their strings are not decrypted again. See
   [ObjStmReferenceVisitor](../reference/obj_stm_reference_visitor.py).

## Handler selection

[`SecurityHandler.get_security_handler()`](security_handler.py) selects
the document handler from `/Filter`, `/V` and `/R`. The chosen handler
authenticates the password in its constructor.

| `/V` | `/R` | Document handler | Supported ciphers |
| --- | --- | --- | --- |
| 1 | 2 | [LegacySecurityHandler](legacy_security_handler.py) | RC4 |
| 2 | 3 | [LegacySecurityHandler](legacy_security_handler.py) | RC4 |
| 4 | 4 | [LegacySecurityHandler](legacy_security_handler.py) | RC4 or AES-128, selected by crypt filter |
| 5 | 5 | [AES256Revision5SecurityHandler](aes256_revision5_security_handler.py) | AES-256 |
| 5 | 6 | [AES256SecurityHandler](aes256_security_handler.py) | AES-256 |

RC4 is for reading legacy files only and is subject to the backend's key
length support. The RC4 and AES-128 classes are cipher helpers used by
`LegacySecurityHandler`, not separate document handlers.

This is a read-only feature. `PDF.write()` rejects documents opened from
encrypted input rather than silently saving them without protection.

## Tests

From the repository root:

```bash
python -m unittest -v tests.pdf_tests.visitor_tests.test_read_encrypted
```

The [tests](../../../../../tests/pdf_tests/visitor_tests/test_read_encrypted.py)
cover supported handlers, correct and incorrect passwords, a missing
optional dependency, and nested indirect references.
