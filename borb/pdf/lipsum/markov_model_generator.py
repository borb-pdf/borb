#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build Markov models for generating placeholder text."""

import typing


class MarkovModelGenerator:
    """Count transitions between tokens in downloaded text."""

    #
    # CONSTRUCTOR
    #

    #
    # PRIVATE
    #

    @staticmethod
    def __build_markov_model(s: str) -> typing.Dict[str, typing.Dict[str, int]]:
        import re

        graph: typing.Dict[str, typing.Dict[str, int]] = {}

        list_of_list_of_words: typing.List[typing.List[str]] = [
            re.findall(r"\w+|[^\w\s]", s)
            for s in MarkovModelGenerator.__extract_simple_sentences(s)
        ]
        for list_of_words in list_of_list_of_words:

            # add start to model
            for c in ".?!":
                if c not in graph:
                    graph[c] = {}
                graph[c][list_of_words[0]] = graph[c].get(list_of_words[0], 0) + 1

            # add sentence to model
            for i in range(1, len(list_of_words)):
                w0: str = list_of_words[i - 1]
                w1: str = list_of_words[i]
                if w0 not in graph:
                    graph[w0] = {}
                graph[w0][w1] = graph[w0].get(w1, 0) + 1

        # return
        return graph

    @staticmethod
    def __extract_simple_sentences(s: str) -> typing.List[str]:
        import re

        s0 = re.findall(
            r"([A-Z][A-Za-z\s]+[.!?])(\s[A-Z][A-Za-z\s]+[.!?])(\s[A-Z][A-Za-z\s]+[.!?])",
            s,
        )
        s1 = []
        for i in range(1, len(s0) - 1):
            if len(s0[i][0]) < 16:
                continue
            if len(s0[i][1]) < 16:
                continue
            if len(s0[i][2]) < 16:
                continue
            s1 += [re.sub("\\s+", " ", s0[i][1])]
        return s1

    #
    # PUBLIC
    #

    @staticmethod
    def build_compressed_markov_model(
        project_gutenberg_urls: typing.List[str],
    ) -> bytes:
        """Build a Markov model and return its zlib-compressed JSON representation.

        :param project_gutenberg_urls: URLs of plain-text source documents.
        """
        import json
        import zlib

        return zlib.compress(
            json.dumps(
                MarkovModelGenerator.build_markov_model(project_gutenberg_urls)
            ).encode(),
            level=9,
        )

    @staticmethod
    def build_markov_model(
        project_gutenberg_urls: typing.List[str],
    ) -> typing.Dict[str, typing.Dict[str, int]]:
        """Build a token-transition model from downloaded text.

        :param project_gutenberg_urls: URLs of plain-text source documents.
        :return: A mapping from each token to counts of its successor tokens.
        :raises ImportError: If requests is not installed.
        """
        # WGET all text
        try:
            import requests  # type: ignore[import-untyped]
        except ImportError:
            raise ImportError(
                "Please install the 'requests' library to use the MarkovModelGenerator class. "
                "You can install it with 'pip install requests'."
            )

        text: str = ""
        for url in project_gutenberg_urls:
            text += requests.get(url).text

        # build MM
        return MarkovModelGenerator.__build_markov_model(text)
