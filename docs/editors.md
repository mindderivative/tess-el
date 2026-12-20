# Editor support

Three pieces help an editor or a language server that shows TEL expressions: a TextMate grammar, a
function that reports problems and token spans, and a function that lists completions. They all
work on the text of one expression, so a host that finds expressions inside a larger file (the
`<| |>` slots of a TDL file) cuts the text out and adds the slot's offset to what comes back.

## Grammar

`editors/tel.tmLanguage.json` in the repository is a TextMate grammar with the scope name
`source.tel`. It colors strings (the fields of an f-string are read as expressions), numbers,
constants, keywords, the built-in functions and methods the whitelist allows, attribute names,
calls and operators, and marks the operators and keywords TEL refuses (`& ^ ~ @ << >> :=`,
`lambda`, `await`, `yield`) as invalid. No rule consumes `|`, so a host grammar can embed it
between delimiters such as `<|` and `|>`. The grammar is not part of the wheel; a test keeps its
function and method lists in step with the whitelist.

## `analyze(text)`

```python
analysis = tess_el.analyze("len(x.upper() + _y")
analysis.diagnostics  # (Diagnostic(start=3, end=4, code='syntax-error', message=..., hint=None),)
analysis.tokens  # (Token(0, 3, 'function'), Token(4, 5, 'name'), ...)
```

`analyze` never raises for any `str` and evaluates nothing. `diagnostics` holds at most one entry:
the error `compile_expression` would raise, with its code, message and hint. `start` and `end` are
0-based character offsets into the text (`end` is exclusive; an error at the very end of the text
has `start == end == len(text)`, and one with no position covers the whole text). `tokens` are
spans for semantic highlighting with a `kind` of `name`, `attribute`, `function`, `method`,
`number`, `string`, `operator`, `keyword` or `constant`. They are found even when the text does not
parse; they stop where Python's tokenizer gives up (an unterminated string). Brackets, commas, dots
and colons get no token. Pass `functions=` and `methods=` as for `compile_expression` so the host's
own names are not errors, and `limits=` to check against other limits.

## `completions(text_before_cursor, names=())`

```python
tess_el.completions("battery.pe", ["battery.percent", "battery.state"])
# [Completion(label='percent', kind='property', detail='battery.percent'), ...]
```

`names` are the host's dotted paths, or a mapping of each path to `{"type": "number", "doc": "The charge."}` (both keys optional), in which case the items carry the type (as `detail`) and the doc. After a name and a dot, the next parts of the paths that start
with that name are offered, plus every method TEL allows (the type of the value is not known, so the
methods of every type are listed; evaluation checks the real one). Elsewhere it offers the host's
names, the host's functions (`functions=[...]`, the names given to `compile_expression`), the loop variables the text has already bound (`for x in ...`), the built-in functions, the
constants and the keywords. Nothing is offered inside a string or a number, and a field of an
f-string counts as code. Items start with the partial word typed so far, ignoring case, in a stable
order: variables, properties, functions, methods, constants, keywords. It never raises.

## `hover(text, offset, names=())`

```python
tess_el.hover(
    "battery.percent > 20", 10, {"battery.percent": {"type": "number", "doc": "The charge."}}
)
# Hover(start=8, end=15, text='battery.percent: number\n\nThe charge.')
```

Explains the word at a 0-based character offset: a host name (the dotted path is read up to the word
under the cursor, so `percent` in `battery.percent` explains the whole path), a built-in function, a
method after a dot, a keyword or a constant. It returns `None` for anything else, inside a string, or
for an offset outside the text, and never raises. The host filters `names` to the ones the slot may
read before it calls `completions` or `hover`.
