"""`analyze`: diagnostics with exact spans and token spans, for any text, without raising."""

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

import tess_el
from tess_el import Limits, TelError, analyze
from test_escape_corpus import ROWS


def first(text, **options):
    (diagnostic,) = analyze(text, **options).diagnostics
    return diagnostic


def kinds(text):
    return [(text[t.start : t.end], t.kind) for t in analyze(text).tokens]


@pytest.mark.parametrize(
    ("text", "code", "start", "end"),
    [
        ("a +", "syntax-error", 3, 3),
        ("", "empty-expression", 0, 0),
        ("_hidden + 1", "private-name", 0, 7),
        ("x._secret", "private-attribute", 0, 9),
        ("1\n+ _a", "syntax-error", 2, 3),
        ("'é' + _a", "private-name", 6, 8),
    ],
)
def test_diagnostic_spans_are_character_offsets_into_the_text(text, code, start, end):
    diagnostic = first(text)
    assert (diagnostic.code, diagnostic.start, diagnostic.end) == (code, start, end)


def test_a_good_text_has_no_diagnostics():
    assert analyze("a if b else [x * 2 for x in xs]").diagnostics == ()
    assert analyze("cond ? 1 : 2").diagnostics == ()


def test_host_functions_are_not_errors():
    def greet(name):
        return name

    assert first("greet('a')").code != ""
    assert analyze("greet('a')", functions={"greet": greet}).diagnostics == ()


def test_limits_are_diagnostics_too():
    deep = "[" * 20 + "]" * 20
    assert first(deep, limits=Limits(max_depth=5)).code.startswith("limit")


def test_tokens_have_kinds_and_survive_broken_text():
    assert kinds("len(a.b.upper()) + 1.5 and not None") == [
        ("len", "function"),
        ("a", "name"),
        ("b", "attribute"),
        ("upper", "method"),
        ("+", "operator"),
        ("1.5", "number"),
        ("and", "keyword"),
        ("not", "keyword"),
        ("None", "constant"),
    ]
    assert kinds("x + (y") == [("x", "name"), ("+", "operator"), ("y", "name")]
    assert kinds("f'{n}' + 'é'")[-1] == ("'é'", "string")
    assert kinds("c ? 1 : 2")[1] == ("?", "operator")


def test_tokens_use_character_offsets_across_lines():
    text = "é +\n  zz"
    assert kinds(text) == [("é", "name"), ("+", "operator"), ("zz", "name")]


@pytest.mark.parametrize(
    ("source", "code"), [(row[2], row[3]) for row in ROWS], ids=[f"{r[0]}:{r[1]}" for r in ROWS]
)
def test_the_first_diagnostic_is_the_error_compile_expression_raises(source, code):
    diagnostics = analyze(source).diagnostics
    try:
        tess_el.compile_expression(source, language=tess_el.LANGUAGE)
    except TelError as error:
        assert [d.code for d in diagnostics] == [error.code]
    else:
        assert diagnostics == ()


@settings(
    max_examples=300,
    derandomize=True,
    database=None,
    deadline=None,
    suppress_health_check=list(HealthCheck),
)
@given(st.text(alphabet=st.characters(exclude_categories=())))
def test_any_text_gives_an_analysis_with_spans_inside_the_text(text):
    analysis = analyze(text)
    for d in analysis.diagnostics:
        assert 0 <= d.start <= d.end <= len(text)
    last = 0
    for t in analysis.tokens:
        assert last <= t.start < t.end <= len(text)
        last = t.start
