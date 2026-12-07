"""`analyze`: the diagnostics and token spans an editor needs for one expression text."""

import io
import keyword
import tokenize
from collections.abc import Callable, Mapping
from typing import Any, Literal, NamedTuple

from tess_el import _spans
from tess_el.errors import TelError
from tess_el.expression import compile_expression
from tess_el.language import LANGUAGE
from tess_el.limits import DEFAULT_LIMITS, Limits

TokenKind = Literal[
    "name", "attribute", "function", "method", "number", "string", "operator", "keyword", "constant"
]


class Diagnostic(NamedTuple):
    """One problem in the text. `start` and `end` are 0-based character offsets into the text,
    `end` exclusive. An error at the very end of the text has `start == end == len(text)`."""

    start: int
    end: int
    code: str
    message: str
    hint: str | None


class Token(NamedTuple):
    """A span of the text for semantic highlighting (0-based character offsets, `end` exclusive)."""

    start: int
    end: int
    kind: TokenKind


class Analysis(NamedTuple):
    diagnostics: tuple[Diagnostic, ...]
    tokens: tuple[Token, ...]


_CONSTANTS = frozenset({"True", "False", "None"})
_PUNCTUATION = frozenset("()[]{},.:")
_STRINGS = {tokenize.STRING, tokenize.FSTRING_START, tokenize.FSTRING_MIDDLE, tokenize.FSTRING_END}


def analyze(
    text: str,
    *,
    limits: Limits = DEFAULT_LIMITS,
    functions: Mapping[str, Callable[..., Any]] | None = None,
    methods: Mapping[type, Mapping[str, Callable[..., Any]]] | None = None,
) -> Analysis:
    """Read `text` as one expression and report what is wrong with it and where its parts are.

    Never raises for any `str`: a text TEL refuses gives a diagnostic (the first error, the one
    `compile_expression` would raise), and the tokens are found even when the text does not parse.
    `functions` and `methods` are the host's, as for `compile_expression`: names they add are not
    errors. Nothing is evaluated.
    """
    return Analysis(_diagnostics(text, limits, functions, methods), _tokens(text))


def _diagnostics(
    text: str,
    limits: Limits,
    functions: Mapping[str, Callable[..., Any]] | None,
    methods: Mapping[type, Mapping[str, Callable[..., Any]]] | None,
) -> tuple[Diagnostic, ...]:
    try:
        compile_expression(
            text, language=LANGUAGE, limits=limits, functions=functions, methods=methods
        )
    except TelError as error:
        return (_diagnostic(text, error),)
    return ()


def _diagnostic(text: str, error: TelError) -> Diagnostic:
    size = len(text)
    if error.text_line is None or error.text_column is None:
        start, end = 0, size
    else:
        starts = _line_starts(_spans.split_lines(text), 1)
        base = starts[min(error.text_line, len(starts)) - 1]
        start = base + error.text_column - 1
        end = base + error.text_end_column - 1 if error.text_end_column else start + 1
    start = min(max(start, 0), size)
    end = min(max(end, start + 1), size)
    return Diagnostic(start, end, error.code, error.message, error.hint)


def _line_starts(lines: list[str], newline: int) -> list[int]:
    starts, total = [], 0
    for line in lines:
        starts.append(total)
        total += len(line) + newline
    return starts


def _tokens(text: str) -> tuple[Token, ...]:
    # `ast` breaks lines at \r and \r\n too; `tokenize` fed from a StringIO breaks only at \n.
    starts = _line_starts(text.split("\n"), 1)

    def offset(position: tuple[int, int]) -> int:
        return starts[min(position[0], len(starts)) - 1] + position[1]

    read: list[tokenize.TokenInfo] = []
    try:  # the tokens before the point where `tokenize` gives up still count
        for token in tokenize.generate_tokens(io.StringIO(text).readline):
            if token.type not in _SKIPPED:
                read.append(token)
    except (
        tokenize.TokenError,
        SyntaxError,
        ValueError,
    ):  # ValueError: a lone surrogate or null byte
        pass
    found: list[Token] = []
    for index, token in enumerate(read):
        before = read[index - 1].string if index else ""
        after = read[index + 1].string if index + 1 < len(read) else ""
        if (kind := _kind(token, before, after)) is not None:
            found.append(Token(offset(token.start), offset(token.end), kind))
    return tuple(found)


_SKIPPED = {tokenize.NEWLINE, tokenize.NL, tokenize.ENDMARKER, tokenize.INDENT, tokenize.DEDENT}


def _kind(token: tokenize.TokenInfo, before: str, after: str) -> TokenKind | None:
    if token.type == tokenize.NUMBER:
        return "number"
    if token.type in _STRINGS:
        return "string"
    if token.type == tokenize.OP:
        return None if token.string in _PUNCTUATION else "operator"
    if token.type != tokenize.NAME:
        return None
    word = token.string
    if before == ".":
        return "method" if after == "(" else "attribute"
    if word in _CONSTANTS:
        return "constant"
    if keyword.iskeyword(word):
        return "keyword"
    if after == "(":
        return "function"
    return "name"
