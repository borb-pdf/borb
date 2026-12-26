#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Read Standard Security Handler revision 5 PDFs."""

import hashlib

from borb.pdf.visitor.read.security.aes256_security_handler import AES256SecurityHandler


class AES256Revision5SecurityHandler(AES256SecurityHandler):
    """Use revision 5 password validation with the shared AES-256 reader."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    def _get_password_hash(
        self, password: bytes, salt: bytes, associated_user: bytes
    ) -> bytes:
        """Compute the revision 5 password hash using SHA-256."""
        return hashlib.sha256(password + salt + associated_user).digest()

    #
    # PUBLIC
    #
