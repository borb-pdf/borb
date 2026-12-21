# Commercial licenses

The `borb.pdf.license` package creates and registers signed commercial
license files. [`License`](license.py) handles signing and registration;
[`Version`](version.py) parses and compares numeric version triples.

## License fields

| Field | Meaning |
| --- | --- |
| `add_ons` | Add-ons included in the license. |
| `company` | Organization the license was issued to. |
| `name` | Name of the license holder. |
| `min_date` | First date and time the license is valid. |
| `max_date` | Last date and time the license is valid. |
| `max_version` | Most recent borb version the license covers. |
| `license_key` | Base64-encoded signature of the license data. |

## Register a license

Install `cryptography` before calling `License.register()`. Pass the path
to an existing license file. The method returns `True` when registration
succeeds and `False` when verification fails. It raises `ImportError` if
`cryptography` is missing.

```python
from borb.pdf import License

if License.register(where_from="example_license.json"):
    print(License.get_company())
```

The reader verifies the signature against the public keys bundled with the package,
then checks the date range and maximum version before accepting the license.

## Sign a license

`License.create_license()` is for the license issuer. It signs the license
data with the issuer's private key and writes the signature as
`license_key`. Applications registering an existing license do not need the
private key.

```python
from datetime import datetime, timedelta

from borb.pdf import License, Version

issued_at = datetime.now()
License.create_license(
    add_ons=[],
    company="Example Company",
    license_path="example_license.json",
    max_date=issued_at + timedelta(days=365),
    max_version=Version.get_current_version(),
    min_date=issued_at,
    name="Example License Holder",
    private_key_path="/path/to/issuer-private-key.pem",
)
```

```mermaid
flowchart TD
    Fields["License fields"] --> Sign["Sign with the issuer's private key"]
    Sign --> File["Write the signed JSON license"]
    File --> Read["License.register() reads the file"]
    Read --> Signature{"Signature valid?"}
    Signature -->|Yes| Limits{"Date and version valid?"}
    Signature -->|No| Reject["Reject the license"]
    Limits -->|Yes| Accept["Register the license"]
    Limits -->|No| Reject
```
