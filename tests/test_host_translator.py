"""A translation function is an ordinary host function (ADR-0033): `T(msgid, plural, n, ...)`.

TEL needs no language change for it; these tests pin what a host relies on: keyword arguments reach
the function, plain values (also paths and lists) pass through, a `**` unpack is refused, and the
editor functions know the name.
"""

import pytest

import tess_el


def T(msgid, plural=None, n=None, context=None, **params):
    return (msgid, plural, n, context, dict(params))


def run(text, **names):
    expression = tess_el.compile_expression(text, language="0.1", functions={"T": T})
    return expression.evaluate(tess_el.MapScope(names))


def test_positional_and_keyword_arguments_reach_the_function():
    assert run("T('Cancel')") == ("Cancel", None, None, None, {})
    assert run("T('{n} file', 'files', count, count=count)", count=3) == (
        "{n} file",
        "files",
        3,
        None,
        {"count": 3},
    )
    assert run("T('Open', context='menu')") == ("Open", None, None, "menu", {})


def test_params_are_plain_values_read_from_the_scope():
    got = run(
        "T('Hi', who=user.name, tags=tags, flag=not off)",
        user={"name": "Ada"},
        tags=[1, 2],
        off=False,
    )
    assert got[4] == {"who": "Ada", "tags": [1, 2], "flag": True}


def test_a_double_star_unpack_is_refused_at_compile_time():
    with pytest.raises(tess_el.TelSyntaxError) as caught:
        tess_el.compile_expression("T('a', **d)", language="0.1", functions={"T": T})
    assert caught.value.code == "call-unpack"


def test_the_name_is_completed_and_explained_and_not_an_error():
    assert tess_el.analyze("T('Cancel')", functions={"T": T}).diagnostics == ()
    assert [i.label for i in tess_el.completions("T", functions=["T"])][0] == "T"
    assert tess_el.hover("T('a')", 1, functions=["T"]).text == "T: host function"
