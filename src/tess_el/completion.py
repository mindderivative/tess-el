"""`completions`: what an editor offers at the end of the text typed so far in one expression."""

import re
from collections.abc import Iterable
from typing import Literal, NamedTuple

from tess_el._whitelist import BUILTIN_NAMES, METHOD_NAMES

CompletionKind = Literal["function", "method", "keyword", "constant", "variable", "property"]


class Completion(NamedTuple):
    """One offered item: the `label` to insert, its `kind` and a short `detail` for the list."""

    label: str
    kind: CompletionKind
    detail: str


_KEYWORDS = ("and", "or", "not", "in", "is", "if", "else", "for")
_CONSTANTS = ("True", "False", "None")
_ORDER: dict[str, int] = {
    kind: rank
    for rank, kind in enumerate(
        ("variable", "property", "function", "method", "constant", "keyword")
    )
}
_PARTIAL = re.compile(r"[A-Za-z_][A-Za-z0-9_]*$|[0-9][A-Za-z0-9_.]*$")
_CHAIN = re.compile(r"([A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_][A-Za-z0-9_]*)*)\s*\.\s*$")
_LOOP_NAMES = re.compile(
    r"\bfor\s+([A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)\s+in\b"
)


def completions(text_before_cursor: str, names: Iterable[str] = ()) -> list[Completion]:
    """The items to offer after `text_before_cursor`, an expression typed up to the cursor.

    `names` are the host's dotted paths (`"battery.percent"`, `"workspaces"`). After a name and a
    dot the next parts of the paths that start with that name are offered, and every method TEL
    allows
    (the type of the value is not known here, so the methods of every type are listed, and
    evaluation checks the real one). Elsewhere: the host's names, the loop variables the text has
    already bound, the built-in functions, the constants and the keywords. Nothing is offered inside
    a string or a number. Items start with the partial word being typed, ignoring case, in a stable
    order. Never raises.
    """
    text = text_before_cursor
    if _in_string(text):
        return []
    partial = _PARTIAL.search(text)
    prefix = partial.group() if partial else ""
    if prefix[:1].isdigit():
        return []
    head = text[: len(text) - len(prefix)]
    paths = [tuple(path.split(".")) for path in dict.fromkeys(names) if path]
    found: dict[str, Completion] = {}

    def add(label: str, kind: CompletionKind, detail: str) -> None:
        if label.lower().startswith(prefix.lower()) and label not in found:
            found[label] = Completion(label, kind, detail)

    after_dot = _CHAIN.search(head)
    if after_dot:
        chain = tuple(after_dot.group(1).split("."))
        for path in paths:
            if len(path) > len(chain) and path[: len(chain)] == chain:
                add(path[len(chain)], "property", ".".join(path[: len(chain) + 1]))
        for method in sorted(METHOD_NAMES):
            add(method, "method", "method")
    elif head.rstrip().endswith("."):
        pass  # a dot after something that is not a plain name: only the methods would fit
    else:
        for path in paths:
            add(path[0], "variable", path[0] if len(path) == 1 else f"{path[0]}.…")
        for loop in _LOOP_NAMES.finditer(head):
            for name in re.split(r"\s*,\s*", loop.group(1)):
                add(name, "variable", "loop variable")
        for function in sorted(BUILTIN_NAMES):
            add(function, "function", "built-in function")
        for constant in _CONSTANTS:
            add(constant, "constant", "constant")
        for word in _KEYWORDS:
            add(word, "keyword", "keyword")
    return sorted(found.values(), key=lambda item: (_ORDER[item.kind], item.label))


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
