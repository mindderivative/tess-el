"""`completions`: what an editor offers at the end of the text typed so far in one expression."""

import re
from collections.abc import Iterable, Mapping
from typing import Literal, NamedTuple

from tess_el._whitelist import BUILTIN_NAMES, METHOD_NAMES

CompletionKind = Literal["function", "method", "keyword", "constant", "variable", "property"]


class Completion(NamedTuple):
    """One offered item: the `label` to insert, its `kind`, a short `detail` for the list (the type
    of a name when the host gave one) and a one-line `doc`."""

    label: str
    kind: CompletionKind
    detail: str
    doc: str = ""


class Hover(NamedTuple):
    """What to show for the word at an offset: the span (0-based characters) and its `text`."""

    start: int
    end: int
    text: str


#: The host's names: dotted paths, or a mapping of a path to `{"type": ..., "doc": ...}`.
Names = Iterable[str] | Mapping[str, Mapping[str, str]]


_KEYWORDS = ("and", "or", "not", "in", "is", "if", "else", "for")
_CONSTANTS = ("True", "False", "None")
_ORDER: dict[str, int] = {
    kind: rank
    for rank, kind in enumerate(
        (
            "variable",
            "property",
            "function",
            "method",
            "constant",
            "keyword",
        )
    )
}
_PARTIAL = re.compile(r"[A-Za-z_][A-Za-z0-9_]*$|[0-9][A-Za-z0-9_.]*$")
_CHAIN = re.compile(r"([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\s*\.\s*$")
_LOOP_NAMES = re.compile(
    r"\bfor\s+([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)\s+in\b"
)


def completions(
    text_before_cursor: str, names: Names = (), *, functions: Iterable[str] = ()
) -> list[Completion]:
    """The items to offer after `text_before_cursor`, an expression typed up to the cursor.

    `names` are the host's dotted paths (`"battery.percent"`, `"workspaces"`), or a mapping of each
    path to `{"type": "number", "doc": "The charge."}` (both keys optional) so the items carry the
    type and the doc. After a name and a
    dot the next parts of the paths that start with that name are offered, and every method TEL
    allows
    (the type of the value is not known here, so the methods of every type are listed, and
    evaluation checks the real one). Elsewhere: the host's names, the loop variables the text has
    already bound, the built-in functions and the host's `functions` (the names passed to
    `compile_expression(functions=...)`, e.g. `tr`), the constants and the keywords. Nothing is
    offered inside a string or a number. Items start with the partial word being typed, ignoring
    case, in a stable order. Never raises.
    """
    text = text_before_cursor
    if _in_string(text):
        return []
    partial = _PARTIAL.search(text)
    prefix = partial.group() if partial else ""
    if prefix[:1].isdigit():
        return []
    head = text[: len(text) - len(prefix)]
    info = _info(names)
    paths = [tuple(path.split(".")) for path in info]
    found: dict[str, Completion] = {}

    def add(label: str, kind: CompletionKind, detail: str, doc: str = "") -> None:
        if label.lower().startswith(prefix.lower()) and label not in found:
            found[label] = Completion(label, kind, detail, doc)

    def described(path: tuple[str, ...], upto: int, whole: str) -> tuple[str, str]:
        """The detail and doc for the item that ends the first `upto` parts of `path`."""
        entry = info.get(".".join(path[:upto]), {})
        return entry.get("type") or whole, entry.get("doc") or ""

    after_dot = _CHAIN.search(head)
    if after_dot:
        chain = tuple(after_dot.group(1).split("."))
        for path in paths:
            if len(path) > len(chain) and path[: len(chain)] == chain:
                detail, doc = described(path, len(chain) + 1, ".".join(path[: len(chain) + 1]))
                add(path[len(chain)], "property", detail, doc)
        for method in sorted(METHOD_NAMES):
            add(method, "method", "method")
    elif head.rstrip().endswith("."):
        pass  # a dot after something that is not a plain name: only the methods would fit
    else:
        for path in paths:
            detail, doc = described(path, 1, path[0] if len(path) == 1 else f"{path[0]}.…")
            add(path[0], "variable", detail, doc)
        for loop in _LOOP_NAMES.finditer(head):
            for name in re.split(r"\s*,\s*", loop.group(1)):
                add(name, "variable", "loop variable")
        for function in sorted(BUILTIN_NAMES):
            add(function, "function", "built-in function")
        for function in sorted(set(functions) - BUILTIN_NAMES):
            add(function, "function", "host function")
        for constant in _CONSTANTS:
            add(constant, "constant", "constant")
        for word in _KEYWORDS:
            add(word, "keyword", "keyword")
    return sorted(found.values(), key=lambda item: (_ORDER[item.kind], item.label))


def _info(names: Names) -> dict[str, Mapping[str, str]]:
    """The host's names as `{path: {"type": ..., "doc": ...}}`, empty paths dropped."""
    if isinstance(names, Mapping):
        return {path: entry for path, entry in names.items() if path}
    return {path: {} for path in dict.fromkeys(names) if path}


_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_F_PREFIX = re.compile(r"(?<![A-Za-z0-9_])[rR]?[fF][rR]?$")


def _in_string(text: str) -> bool:
    """Whether the end of `text` is inside the text of a string (an f-string field is not)."""
    stack: list[list[int | str | bool]] = []  # per open string: [quote, is_f_string, field depth]
    skip = False
    for index, char in enumerate(text):
        if skip:
            skip = False
            continue
        top = stack[-1] if stack else None
        if top is not None and top[2] == 0:  # in the text of a string
            if char == "\\":
                skip = True
            elif char == top[0]:
                stack.pop()
            elif top[1] and char == "{":
                if text[index + 1 : index + 2] == "{":
                    skip = True
                else:
                    top[2] = 1
        elif top is not None:  # in a field of an f-string
            if char in "'\"":
                stack.append([char, bool(_F_PREFIX.search(text[:index])), 0])
            elif char == "{":
                top[2] = int(top[2]) + 1
            elif char == "}":
                top[2] = int(top[2]) - 1
        elif char in "'\"":
            stack.append([char, bool(_F_PREFIX.search(text[:index])), 0])
    return bool(stack) and stack[-1][2] == 0


def hover(
    text: str, offset: int, names: Names = (), *, functions: Iterable[str] = ()
) -> Hover | None:
    """What to show for the name at character `offset` of `text`, or `None` for nothing.

    A host name (a dotted path read up to the word under the cursor, so hovering `percent` in
    `battery.percent` explains the whole path) shows its type and doc; a built-in function or a
    method says so; a keyword or constant is named. Words inside a string give `None`. Never raises.
    """
    functions = frozenset(functions)
    if not 0 <= offset <= len(text) or _in_string(text[:offset]):
        return None
    for word in _WORD.finditer(text):
        if word.start() <= offset <= word.end():
            break
    else:
        return None
    if _in_string(text[: word.start() + 1]):
        return None
    label = word.group()
    before = text[: word.start()]
    chain = _CHAIN.search(before)
    shown = f"{chain.group(1)}.{label}" if chain else label
    entry = _info(names).get(shown)
    if entry is not None:
        kind = entry.get("type") or "name"
        doc = entry.get("doc")
        body = f"{shown}: {kind}" + (f"\n\n{doc}" if doc else "")
    elif before.rstrip().endswith("."):
        if label not in METHOD_NAMES:
            return None
        body = f"{label}: method"
    elif label in BUILTIN_NAMES:
        body = f"{label}: built-in function"
    elif label in functions:
        body = f"{label}: host function"
    elif label in _CONSTANTS:
        body = f"{label}: constant"
    elif label in _KEYWORDS:
        body = f"{label}: keyword"
    else:
        return None
    return Hover(word.start(), word.end(), body)
