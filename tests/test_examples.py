"""The examples gallery (`docs/examples.md`) runs: every `pycon` block is a doctest."""

import doctest
import re
from pathlib import Path

import pytest

import tess_el

PAGE = Path(__file__).parent.parent / "docs" / "examples.md"
BLOCKS = re.findall(r"```pycon\n(.*?)```", PAGE.read_text(), re.S)


def frames(error: BaseException) -> int:
    count, trace = 0, error.__traceback__
    while trace:
        count, trace = count + 1, trace.tb_next
    return count


def test_the_page_has_its_ten_examples():
    assert len(re.findall(r"^## \d+\. ", PAGE.read_text(), re.M)) == 10


def test_the_blocks_run_in_order_in_one_namespace():
    parser = doctest.DocTestParser()
    runner = doctest.DocTestRunner(optionflags=doctest.NORMALIZE_WHITESPACE)
    namespace: dict[str, object] = {}
    for number, block in enumerate(BLOCKS):
        test = parser.get_doctest(block, namespace, f"examples-{number}", str(PAGE), 0)
        runner.run(test, clear_globs=False)
        namespace = test.globs
    assert runner.summarize(verbose=False).failed == 0


def test_a_nested_text_error_has_no_deep_traceback():
    text = "[[" * 15 + "lambda: 1" + "]]" * 15
    with pytest.raises(tess_el.TelError) as caught:
        tess_el.compile_expression(text, language="0.1")
    assert frames(caught.value) <= 4


def test_a_nested_evaluation_error_has_no_deep_traceback():
    expression = tess_el.compile_expression("1+(2+(3+(4+(5+(6+'x')))))", language="0.1")
    for evaluate in (expression.evaluate, expression.evaluate_tracked):
        with pytest.raises(tess_el.TelError) as caught:
            evaluate(tess_el.MapScope({}))
        assert frames(caught.value) <= 3


def test_adding_text_and_a_number_says_how_to_convert():
    expression = tess_el.compile_expression("'n: ' + n", language="0.1")
    with pytest.raises(tess_el.TelError) as caught:
        expression.evaluate(tess_el.MapScope({"n": 1}))
    assert caught.value.hint is not None and "str()" in caught.value.hint
