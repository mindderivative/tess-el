"""The TextMate grammar for TEL (`editors/tel.tmLanguage.json`) against the language it describes.

A small TextMate engine (earliest match wins, ties go to the first rule, `begin`/`end` nest) runs
the grammar over sample expressions and compares its scopes with `tokenize` and the whitelist.
The patterns are written to mean the same in Oniguruma (VS Code) and in Python's `re`.
"""

from __future__ import annotations

import io
import json
import keyword
import re
import tokenize
from pathlib import Path
from typing import Any

import pytest

from tess_el import _whitelist

GRAMMAR = json.loads((Path(__file__).parent.parent / "editors" / "tel.tmLanguage.json").read_text())
REPO = GRAMMAR["repository"]

SAMPLES = [
    "battery.percent > 20 and not charging",
    "'Battery ' + str(round(level * 100)) + '%'",
    'name.upper().strip() if name else "none"',
    "[w.name for w in workspaces if w.active and w.windows >= 2]",
    "{k: v for k, v in settings.items() if v is not None}",
    "len(items) // 2 + 3 ** 2 - 0x1F + 1_000 + 2.5e-3 + .5",
    "clamp(x, 0, 100) == 100 or x not in allowed",
    "items[1:3] + items[-1:]",
    "sum(x for x in xs) / max(1, len(xs))",
    'path.to.value.replace(\'a\', "b\\"c")',
    "True and False or None",
    "f(1, key=2, *rest)",
]


def _rule_patterns(rules: list[dict[str, Any]]) -> list[dict[str, Any]]:
    flat: list[dict[str, Any]] = []
    for rule in rules:
        if "include" in rule:
            target = rule["include"]
            if target == "$self":
                flat.extend(_rule_patterns(GRAMMAR["patterns"]))
            else:
                flat.extend(_rule_patterns([REPO[target[1:]]]))
        elif "patterns" in rule and "match" not in rule and "begin" not in rule:
            flat.extend(_rule_patterns(rule["patterns"]))
        else:
            flat.append(rule)
    return flat


def scopes(text: str) -> list[tuple[str, str]]:
    """The (text, scope) runs the grammar gives `text`; text no rule matches has scope ''."""
    runs: list[tuple[str, str]] = []

    def scan(
        pos: int, rules: list[dict[str, Any]], end: re.Pattern[str] | None, prefix: str
    ) -> int:
        patterns = _rule_patterns(rules)
        while pos < len(text):
            best: tuple[int, int, re.Match[str], dict[str, Any] | None] | None = None
            if end is not None and (hit := end.search(text, pos)):
                best = (hit.start(), -1, hit, None)
            for order, rule in enumerate(patterns):
                regex = rule.get("match") or rule["begin"]
                hit = re.compile(regex).search(text, pos)
                if (
                    hit
                    and hit.end() > hit.start()
                    and (best is None or (hit.start(), order) < best[:2])
                ):
                    best = (hit.start(), order, hit, rule)
            if best is None:
                runs.append((text[pos:], prefix))
                return len(text)
            start, _, hit, rule = best
            if start > pos:
                runs.append((text[pos:start], prefix))
            if rule is None:
                runs.append((hit.group(), prefix))
                return hit.end()
            name = rule.get("name", "")
            if "match" in rule:
                runs.append((hit.group(), name))
                pos = hit.end()
                continue
            runs.append((hit.group(), name))
            inner = rule.get("patterns", [])
            pos = scan(hit.end(), inner, re.compile(rule["end"]), name or prefix)
        return pos

    scan(0, GRAMMAR["patterns"], None, "")
    return [(piece, scope) for piece, scope in runs if piece]


def scope_at(text: str, index: int) -> str:
    cursor = 0
    for piece, scope in scopes(text):
        if cursor <= index < cursor + len(piece):
            return scope
        cursor += len(piece)
    return ""


def test_grammar_is_valid_and_named():
    assert GRAMMAR["scopeName"] == "source.tel"
    assert GRAMMAR["patterns"], "no top-level patterns"
    for rule in _rule_patterns(GRAMMAR["patterns"]):
        for field in ("match", "begin", "end"):
            if field in rule:
                re.compile(rule[field])


def test_slot_end_is_never_swallowed():
    """tess-dl embeds this grammar between `<|` and `|>`; no TEL rule may consume `|`."""
    assert scope_at("a |> b", 2) == ""
    assert scope_at("'x |> y'", 3).startswith("string")


def _words(name: str) -> set[str]:
    pattern = REPO[name]["match"]
    return set(re.search(r"\(\?:([a-z_|A-Z]+)\)", pattern).group(1).split("|"))  # type: ignore[union-attr]


def test_builtins_and_methods_match_the_whitelist():
    assert _words("builtin") == set(_whitelist.BUILTIN_NAMES)
    assert _words("method") == set(_whitelist.METHOD_NAMES)


@pytest.mark.parametrize("source", SAMPLES)
def test_samples_agree_with_tokenize(source: str):
    for token in tokenize.generate_tokens(io.StringIO(source).readline):
        if token.type in (tokenize.NEWLINE, tokenize.ENDMARKER, tokenize.NL):
            continue
        scope = scope_at(source, token.start[1])
        text = token.string
        if token.type == tokenize.NUMBER:
            assert scope == "constant.numeric.tel", (source, text)
        elif token.type == tokenize.STRING:
            assert scope.startswith("string."), (source, text)
        elif token.type == tokenize.NAME and text in ("True", "False", "None"):
            assert scope == "constant.language.tel", (source, text)
        elif token.type == tokenize.NAME and keyword.iskeyword(text):
            assert scope.startswith("keyword."), (source, text, scope)
        elif token.type == tokenize.NAME:
            assert scope.startswith(("variable.", "support.function.", "entity.name.function.")), (
                source,
                text,
                scope,
            )
        elif token.type == tokenize.OP and text in {"+", "-", "*", "/", "//", "**", "%"}:
            assert scope == "keyword.operator.arithmetic.tel", (source, text)
        elif token.type == tokenize.OP and text in {"==", "!=", "<", ">", "<=", ">="}:
            assert scope == "keyword.operator.comparison.tel", (source, text)


def test_calls_methods_and_members():
    source = "len(a.b.upper())"
    assert scope_at(source, 0) == "support.function.builtin.tel"
    assert scope_at(source, 4) == "variable.other.tel"
    assert scope_at(source, 6) == "variable.other.member.tel"
    assert scope_at(source, 8) == "support.function.method.tel"
    assert scope_at("make(1)", 0) == "entity.name.function.tel"


def test_ternary_marker():
    assert scope_at("c ? a : b", 2) == "keyword.operator.ternary.tel"


def test_fstring_fields_are_expressions():
    source = "f'{name.upper()} is {n + 1}'"
    assert scope_at(source, 0).startswith("string.quoted.single.fstring")
    assert scope_at(source, 2) == "meta.interpolation.tel"
    assert scope_at(source, 3) == "variable.other.tel"
    assert scope_at(source, 8) == "support.function.method.tel"
    assert scope_at(source, 17).startswith("string.quoted.single.fstring")


@pytest.mark.parametrize(
    "text", ["a & b", "~a", "a ^ b", "a << 1", "lambda x: x", "(a := 1)", "a @ b"]
)
def test_refused_operators_are_marked(text: str):
    assert any(scope == "invalid.illegal.tel" for _, scope in scopes(text)), text
