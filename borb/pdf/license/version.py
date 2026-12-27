#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Parse and compare numeric borb version triples."""

from __future__ import annotations


class Version:
    """Store and compare the major, minor, and patch components of a version."""

    #
    # CONSTRUCTOR
    #

    def __init__(self, s: str):
        """Parse the first three dot-separated integer components of a version string.

        :param s: A version string with numeric major, minor, and patch components.
        """
        self.__major: int = int(s.split(".")[0])
        self.__minor: int = int(s.split(".")[1])
        self.__patch: int = int(s.split(".")[2])

    #
    # PRIVATE
    #

    def __eq__(self, other):
        """Return whether both objects are versions with the same numeric components."""
        if not isinstance(other, Version):
            return False
        return (
            (other.__major == self.__major)
            and (other.__minor == self.__minor)
            and (other.__patch == self.__patch)
        )

    def __ge__(self, other):
        """Return whether this version is greater than or equal to another version."""
        return self.__gt__(other) or self.__eq__(other)

    def __gt__(self, other):
        """Return whether this version is greater than another version."""
        assert isinstance(other, Version)
        return (
            (self.__major > other.__major)
            or (self.__major == other.__major and self.__minor > other.__minor)
            or (
                self.__major == other.__major
                and self.__minor == other.__minor
                and self.__patch > other.__patch
            )
        )

    def __le__(self, other):
        """Return whether this version is less than or equal to another version."""
        return self.__lt__(other) or self.__eq__(other)

    def __lt__(self, other):
        """Return whether this version is less than another version."""
        assert isinstance(other, Version)
        return (
            (self.__major < other.__major)
            or (self.__major == other.__major and self.__minor < other.__minor)
            or (
                self.__major == other.__major
                and self.__minor == other.__minor
                and self.__patch < other.__patch
            )
        )

    def __ne__(self, other):
        """Return whether the other object is not an equal version."""
        if not isinstance(other, Version):
            return True
        return (
            (other.__major != self.__major)
            or (other.__minor != self.__minor)
            or (other.__patch != self.__patch)
        )

    def __repr__(self):
        """Return the version in major.minor.patch format."""
        return f"{self.__major}.{self.__minor}.{self.__patch}"

    #
    # PUBLIC
    #

    @staticmethod
    def get_current_version() -> Version:
        """Return the installed borb version, or the built-in fallback."""
        # Python 3.8+
        try:
            from importlib.metadata import (
                version as get_installed_version,
                PackageNotFoundError,
            )

            return Version(get_installed_version("borb"))
        except:
            pass

        # Python <3.8 (backport)
        try:
            from importlib_metadata import (  # type: ignore[import-not-found, no-redef]
                version as get_installed_version,
                PackageNotFoundError,
            )

            return Version(get_installed_version("borb"))
        except:
            pass

        # default
        return Version("3.1.0")
