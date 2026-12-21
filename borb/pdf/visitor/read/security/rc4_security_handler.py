#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Use RC4 only to authenticate and read legacy password-protected PDFs."""


class RC4SecurityHandler:
    """Apply the legacy RC4 cipher using cryptography's compatibility primitive."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    @staticmethod
    def decrypt(data: bytes, key: bytes) -> bytes:
        """Apply RC4 to bytes using the supplied legacy PDF key."""
        try:
            from cryptography.hazmat.primitives.ciphers import Cipher  # type: ignore[import-not-found]
        except ModuleNotFoundError as error:
            if error.name != "cryptography":
                raise
            raise ImportError(
                "Reading encrypted PDFs requires 'cryptography'. Install it with \"pip install 'borb[encryption]'\"."
            ) from error

        try:
            from cryptography.hazmat.decrepit.ciphers.algorithms import ARC4  # type: ignore[import-not-found]
        except ModuleNotFoundError as error:
            if error.name not in (
                "cryptography.hazmat.decrepit",
                "cryptography.hazmat.decrepit.ciphers",
                "cryptography.hazmat.decrepit.ciphers.algorithms",
            ):
                raise
            from cryptography.hazmat.primitives.ciphers.algorithms import ARC4  # type: ignore[import-not-found]

        if len(key) * 8 not in ARC4.key_sizes:
            raise NotImplementedError(
                "The crypto backend does not support this legacy RC4 key length."
            )
        context = Cipher(ARC4(key), mode=None).decryptor()
        return context.update(data) + context.finalize()
