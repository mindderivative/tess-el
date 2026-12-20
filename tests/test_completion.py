"""`completions`: names, built-ins, methods and keywords at the end of the text typed so far."""

from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from tess_el import Hover, completions, hover

NAMES = ["battery.percent", "battery.state", "workspaces", "clock.hour"]


def labels(text, names=NAMES):
    return [item.label for item in completions(text, names)]


def test_a_new_word_offers_names_functions_constants_and_keywords():
    got = completions("", NAMES)
    kinds = {item.kind for item in got}
    assert kinds == {"variable", "function", "constant", "keyword"}
    assert [item.label for item in got if item.kind == "variable"] == [
        "battery",
        "clock",
        "workspaces",
    ]


def test_a_prefix_filters_ignoring_case():
    assert labels("bat") == ["battery"]
    assert labels("ROUN") == ["round"]
    assert labels("x + Tr") == ["True"]


def test_after_a_dot_the_next_path_parts_and_every_method_are_offered():
    got = completions("battery.", NAMES)
    assert [(i.label, i.kind) for i in got if i.kind == "property"] == [
        ("percent", "property"),
        ("state", "property"),
    ]
    assert any(i.label == "upper" and i.kind == "method" for i in got)
    assert labels("battery.pe") == ["percent"]
    assert labels("name.up") == ["upper"]


def test_deeper_paths_and_a_space_before_the_dot():
    names = ["a.b.c", "a.b.d", "a.x"]
    assert [i.label for i in completions("a.b.", names) if i.kind == "property"] == ["c", "d"]
    assert [i.label for i in completions("a . ", names) if i.kind == "property"] == ["b", "x"]


def test_loop_variables_are_offered_once_bound():
    assert "item" in labels("[len(item) for item in items if it")
    assert "key" in labels("{key: v for key, v in d.items() if k")


def test_nothing_inside_a_string_or_a_number():
    assert completions("'bat", NAMES) == []
    assert completions('"a\\"bat', NAMES) == []
    assert completions("f'{bat", NAMES) != []  # a field of an f-string is an expression
    assert completions("f'{x} bat", NAMES) == []
    assert completions("f'{x + \"in", NAMES) == []
    assert completions("12", NAMES) == []
    assert completions("1.5", NAMES) == []
    assert completions("'done' + bat", NAMES) != []


def test_duplicates_in_names_give_one_item():
    got = [i.label for i in completions("bat", ["battery.a", "battery.b", "battery.a"])]
    assert got == ["battery"]


@settings(
    max_examples=300,
    derandomize=True,
    database=None,
    deadline=None,
    suppress_health_check=list(HealthCheck),
)
@given(
    st.text(alphabet=st.characters(exclude_categories=())),
    st.lists(st.text(max_size=12), max_size=4),
)
def test_any_text_and_names_give_a_list_without_raising(text, names):
    got = completions(text, names)
    assert len({item.label for item in got}) == len(got)


TYPED = {
    "battery.percent": {"type": "number", "doc": "The charge, 0 to 100."},
    "battery.state": {"type": "string"},
    "clock": {"doc": "The time now."},
}


def test_typed_names_carry_their_type_and_doc():
    got = {i.label: i for i in completions("battery.", TYPED) if i.kind == "property"}
    assert got["percent"].detail == "number"
    assert got["percent"].doc == "The charge, 0 to 100."
    assert got["state"].doc == ""
    top = {i.label: i for i in completions("c", TYPED) if i.kind == "variable"}
    assert top["clock"].detail == "clock"  # no type given: the path stays the detail
    assert top["clock"].doc == "The time now."
    assert completions("bat", TYPED)[0].detail == "battery.…"


def test_hover_explains_a_host_name_by_its_whole_path():
    text = "battery.percent > 20"
    assert hover(text, 10, TYPED) == Hover(
        8, 15, "battery.percent: number\n\nThe charge, 0 to 100."
    )
    assert hover(text, 3, TYPED) is None  # `battery` alone is not a name of its own here
    assert hover("clock + 1", 2, TYPED) == Hover(0, 5, "clock: name\n\nThe time now.")


def test_hover_names_built_ins_methods_keywords_and_constants():
    assert hover("round(x)", 2) == Hover(0, 5, "round: built-in function")
    assert hover("s.upper()", 4) == Hover(2, 7, "upper: method")
    assert hover("a and b", 3) == Hover(2, 5, "and: keyword")
    assert hover("x is None", 7) == Hover(5, 9, "None: constant")
    assert hover("s.nothing", 4) is None
    assert hover("unknown", 2) is None


def test_hover_says_nothing_inside_a_string_or_off_a_word():
    assert hover("'round'", 3) is None
    assert hover("a + b", 99) is None
    assert hover("a + b", -1) is None


@settings(
    max_examples=300,
    derandomize=True,
    database=None,
    deadline=None,
    suppress_health_check=list(HealthCheck),
)
@given(st.text(alphabet=st.characters(exclude_categories=())), st.integers(-3, 70))
def test_hover_never_raises_and_spans_a_word(text, offset):
    result = hover(text, offset, TYPED)
    if result is not None:
        assert 0 <= result.start < result.end <= len(text)


def test_host_functions_are_completed_and_explained():
    got = {i.label: i for i in completions("t", functions=["tr", "len"])}
    assert got["tr"].kind == "function" and got["tr"].detail == "host function"
    assert [i.label for i in completions("l", functions=["len"])].count("len") == 1  # built-in once
    assert hover("tr('hello')", 1, functions=["tr"]) == Hover(0, 2, "tr: host function")
    assert hover("tr('hello')", 1) is None
