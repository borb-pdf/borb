#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Define the PDF conformance levels recognized by borb."""

import enum


class Conformance(enum.Enum):
    """Identify a PDF conformance level and its associated settings."""

    PDF_A_1A = 1
    PDF_A_1B = 2

    PDF_A_2A = 3
    PDF_A_2B = 4
    PDF_A_2U = 5

    PDF_A_3A = 6
    PDF_A_3B = 7
    PDF_A_3U = 8

    PDF_A_4 = 9
    PDF_A_4E = 10
    PDF_A_4F = 11

    PDF_UA_1 = 12
    PDF_UA_2 = 13

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    #
    # PUBLIC
    #

    def get_level(self) -> str:
        """Return the letter suffix of a PDF/A-1 through PDF/A-3 level.

        :raises AssertionError: If this level has no suffix handled by this method.
        """
        if self in [
            Conformance.PDF_A_1A,
            Conformance.PDF_A_2A,
            Conformance.PDF_A_3A,
        ]:
            return "A"
        if self in [
            Conformance.PDF_A_1B,
            Conformance.PDF_A_2B,
            Conformance.PDF_A_3B,
        ]:
            return "B"
        if self in [Conformance.PDF_A_2U, Conformance.PDF_A_3U]:
            return "U"
        assert False

    def get_version(self) -> int:
        """Return the PDF/A version number used by the current implementation.

        PDF/A-3 levels currently return 1, not 3. PDF/UA levels are not handled.

        :raises AssertionError: If this is not a handled PDF/A level.
        """
        if self in [Conformance.PDF_A_1A, Conformance.PDF_A_1B]:
            return 1
        if self in [
            Conformance.PDF_A_2A,
            Conformance.PDF_A_2B,
            Conformance.PDF_A_2U,
        ]:
            return 2
        if self in [
            Conformance.PDF_A_3A,
            Conformance.PDF_A_3B,
            Conformance.PDF_A_3U,
        ]:
            return 1
        if self in [
            Conformance.PDF_A_4,
            Conformance.PDF_A_4E,
            Conformance.PDF_A_4F,
        ]:
            return 4
        assert False

    def requires_icc_color_profile(self) -> bool:
        """Return whether borb flags this level as requiring an ICC profile."""
        return self in {
            Conformance.PDF_A_1A,
            Conformance.PDF_A_1B,
            Conformance.PDF_A_2A,
            Conformance.PDF_A_2B,
            Conformance.PDF_A_2U,
            Conformance.PDF_A_3A,
            Conformance.PDF_A_3B,
            Conformance.PDF_A_3U,
            Conformance.PDF_A_4,
            Conformance.PDF_A_4E,
            Conformance.PDF_A_4F,
            Conformance.PDF_UA_1,
            Conformance.PDF_UA_2,
        }

    def requires_tagged_pdf(self) -> bool:
        """Return whether borb flags this level as requiring a tagged PDF."""
        return self in {
            Conformance.PDF_A_1A,
            Conformance.PDF_A_2A,
            Conformance.PDF_A_3A,
            Conformance.PDF_UA_1,
            Conformance.PDF_UA_2,
        }

    def requires_xmp_metadata(self) -> bool:
        """Return whether borb flags this level as requiring XMP metadata."""
        return self in {
            Conformance.PDF_A_1A,
            Conformance.PDF_A_1B,
            Conformance.PDF_A_2A,
            Conformance.PDF_A_2B,
            Conformance.PDF_A_2U,
            Conformance.PDF_A_3A,
            Conformance.PDF_A_3B,
            Conformance.PDF_A_3U,
            Conformance.PDF_A_4,
            Conformance.PDF_A_4E,
            Conformance.PDF_A_4F,
            Conformance.PDF_UA_1,
            Conformance.PDF_UA_2,
        }
