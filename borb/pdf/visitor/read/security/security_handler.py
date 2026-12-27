#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Select a PDF security handler and apply the document's crypt filters."""

from __future__ import annotations

import typing

if typing.TYPE_CHECKING:
    from borb.pdf.primitives import stream


class SecurityHandler:
    """Apply the document's stream and string crypt filters."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, encryption: dict) -> None:
        """Initialize the crypt filters and object context for this document."""
        self.object_nr: typing.Optional[int] = None
        self.generation_nr: typing.Optional[int] = None
        self.__filters = encryption.get("CF", {})
        self.__string_filter = encryption.get("StrF", "Identity")
        self.__stream_filter = encryption.get("StmF", "Identity")
        self.__embedded_filter = encryption.get("EFF", self.__stream_filter)
        self._encrypt_metadata: bool = encryption.get("EncryptMetadata", True)
        # Crypt filter definitions must be a dictionary.
        if not isinstance(self.__filters, dict):
            raise ValueError("Invalid PDF crypt filter configuration.")

        # EncryptMetadata must be a PDF boolean.
        if type(self._encrypt_metadata) is not bool:
            raise ValueError("Invalid PDF crypt filter configuration.")
        for filter_name in (
            self.__string_filter,
            self.__stream_filter,
            self.__embedded_filter,
        ):
            self.__get_cipher(filter_name)

    #
    # PRIVATE
    #

    def __get_cipher(self, filter_name: str) -> str:
        """Resolve the selected crypt filter name to its encryption algorithm."""
        # The Identity filter leaves the original bytes unchanged.
        if filter_name == "Identity":
            return "None"
        if not isinstance(filter_name, str):
            raise ValueError("Invalid PDF crypt filter name.")
        cf = self.__filters.get(filter_name)
        if not isinstance(cf, dict):
            raise ValueError(f"Missing PDF crypt filter {filter_name!r}.")
        cipher = cf.get("CFM", "None")
        if cipher != "None" and cipher not in self._get_cipher_names():
            raise NotImplementedError(f"Unsupported PDF crypt filter {cipher!r}.")
        return cipher

    def _decrypt(
        self, cipher: str, data: bytes, generation_nr: int, object_nr: int
    ) -> bytes:
        """Decrypt an object payload using an algorithm implemented by the subclass."""
        raise NotImplementedError

    def _get_cipher_names(self) -> typing.Tuple[str, ...]:
        """Return the algorithm names implemented by the subclass."""
        raise NotImplementedError

    #
    # PUBLIC
    #

    def decrypt_stream(self, data: bytes, value: stream) -> bytes:
        """Remove the active object's stream crypt layer before ordinary decoding."""
        object_nr = self.object_nr
        generation_nr = self.generation_nr
        # Do not decrypt when no indirect object number is active.
        if object_nr is None:
            return data

        # The object context must also include its generation number.
        if generation_nr is None:
            return data
        kind = value.get("Type")
        # Cross-reference streams are never encrypted.
        if kind == "XRef":
            return data
        filters = value.get("Filter")
        # Normalize a lone filter name to a list for inspection.
        filter_list: list
        if isinstance(filters, list):
            filter_list = filters
        else:
            filter_list = [filters]
        if "Crypt" in filter_list:
            # The crypt layer must be removed before the ordinary stream filters.
            if filter_list[0] != "Crypt":
                raise ValueError("Crypt must appear once, as the first stream filter.")

            # Applying the crypt filter twice would decrypt the same data twice.
            if "Crypt" in filter_list[1:]:
                raise ValueError("Crypt must appear once, as the first stream filter.")
            params = value.get("DecodeParms")
            # DecodeParms can be a dictionary or an array aligned with Filter.
            first = params
            if isinstance(params, list):
                first = None
                if params:
                    first = params[0]
            if first is not None and not isinstance(first, dict):
                raise ValueError("Invalid PDF crypt filter parameters.")
            filter_name = first.get("Name", "Identity") if first else "Identity"
            # Remove the crypt filter now so ordinary stream decoding will
            # not encounter it again.
            if len(filter_list) == 1:
                value.pop("Filter", None)
                value.pop("DecodeParms", None)
            else:
                value["Filter"] = filter_list[1:]
                if isinstance(params, list):
                    value["DecodeParms"] = params[1:]
                else:
                    value.pop("DecodeParms", None)
        else:
            # The encryption dictionary may explicitly exempt metadata.
            if kind == "Metadata" and not self._encrypt_metadata:
                return data

            # Embedded files can select a different filter from other streams.
            filter_name = self.__stream_filter
            if kind == "EmbeddedFile":
                filter_name = self.__embedded_filter
        cipher = self.__get_cipher(filter_name)
        # Identity (or a crypt filter with CFM None) needs no decryption.
        if cipher == "None":
            return data
        return self._decrypt(
            cipher=cipher, data=data, generation_nr=generation_nr, object_nr=object_nr
        )

    def decrypt_string(self, data: bytes) -> typing.Optional[bytes]:
        """Return decrypted string bytes, or None when no decryption applies."""
        object_nr = self.object_nr
        generation_nr = self.generation_nr
        # Without an active indirect object number, leave the string unchanged.
        if object_nr is None:
            return None

        # The object context must also include its generation number.
        if generation_nr is None:
            return None
        cipher = self.__get_cipher(self.__string_filter)
        # The string visitor interprets None as "use the original bytes".
        if cipher == "None":
            return None
        return self._decrypt(
            cipher=cipher, data=data, generation_nr=generation_nr, object_nr=object_nr
        )

    @staticmethod
    def get_security_handler(
        encryption: dict, file_ids: typing.Any, password: typing.Union[str, bytes]
    ) -> SecurityHandler:
        """Return the authenticated handler selected by the encryption dictionary."""
        if encryption.get("Filter") != "Standard":
            raise NotImplementedError("Unsupported PDF security handler.")
        version, revision = encryption.get("V", 0), encryption.get("R")

        # Revision 6 authenticates AES-256 PDFs with Algorithm 2.B.
        if (version, revision) == (5, 6):
            from borb.pdf.visitor.read.security.aes256_security_handler import (
                AES256SecurityHandler,
            )

            return AES256SecurityHandler(encryption=encryption, password=password)
        # Revision 5 uses the earlier AES-256 password hash.
        if (version, revision) == (5, 5):
            from borb.pdf.visitor.read.security.aes256_revision5_security_handler import (
                AES256Revision5SecurityHandler,
            )

            return AES256Revision5SecurityHandler(
                encryption=encryption, password=password
            )
        # Revisions 2 through 4 use legacy object-specific encryption keys.
        if (version, revision) in ((1, 2), (2, 3), (4, 4)):
            from borb.pdf.visitor.read.security.legacy_security_handler import (
                LegacySecurityHandler,
            )

            return LegacySecurityHandler(
                encryption=encryption, file_ids=file_ids, password=password
            )
        raise NotImplementedError("Unsupported PDF encryption version or revision.")
