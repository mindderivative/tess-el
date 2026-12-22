# Changelog

All notable changes to the package. Versions follow [Semantic Versioning](https://semver.org); below
1.0 a minor version may break the API. The language version is separate and is 0.1 for every release
here (`docs/versioning.md`).

## Unreleased

### Added

- `editors/tel.tmLanguage.json`: a TextMate grammar (scope `source.tel`) for TEL expressions, for editors and for the TDL grammar to embed inside `<| |>` slots. It is not part of the wheel; `tests/test_grammar.py` keeps it in step with the whitelist.
- `analyze(text)`, for editors and language servers: returns an `Analysis` with `diagnostics` (the error `compile_expression` would raise, as a `Diagnostic` with 0-based character offsets into the text, its code, message and hint) and `tokens` (`Token` spans with a kind, for semantic highlighting, found even when the text does not parse). It never raises for any `str` and evaluates nothing.
- `completions(text_before_cursor, names)`, for editors: the items to offer at the end of the text typed so far (the host's dotted names, loop variables, built-in functions, methods after a dot, constants, keywords). It offers nothing inside a string or a number and never raises.
- `completions` takes the host's names as a mapping of a path to `{"type", "doc"}` as well as plain paths, and `Completion` has a `doc` field. New `hover(text, offset, names)` explains the name, built-in, method, keyword or constant at an offset.
- `completions` and `hover` take `functions=` (the host's function names, as given to `compile_expression`), so a host function such as `tr` is completed and explained. `docs/examples.md` shows a host-provided `tr()`.
- A translation function (`T(msgid, plural, n, context, **params)`, ADR-0033) needs no language change: it is a host function, and keyword arguments reach it. `tests/test_host_translator.py` pins that contract and `docs/examples.md` shows it.
- `docs/install-local.md`: how to install a release or the latest dev build from the local Forgejo, check the version, upgrade and go back to PyPI.

### Changed

- Linux only for now: Windows and macOS are paused until the Tesserae framework is stable and mature. CI and releases already run on Linux only; the package classifier is now `Operating System :: POSIX :: Linux` (was `OS Independent`). TEL is pure Python and has no platform-specific code.
- GitHub runs only the release and docs workflows: the disabled `.github/workflows/ci.yml` is removed; CI runs on Forgejo.
- Clearer syntax errors: a text that ends too early (`1 +`, `x.`) is now reported at its end (it pointed at the start) with the hint that it looks unfinished; an assignment (`x = 1`) says to use `==` to compare; `call-target` names what can be called; a private loop variable or argument gets the same explanation as a private name; an unreachable internal message no longer says `cannot run`.
- Errors raised while reading or evaluating nested text no longer carry TEL's internal frames (a deeply nested mistake gave a traceback of 60 and more frames; it is now two or three, the call into TEL and the raise). `text + number` says how to convert. A new page, `docs/examples.md`, shows ten small slots with their output and runs as a test.

## 0.2.0

### Removed (breaking): TEL has no template form

TEL is an expression language only (decision D19, issue #39). The host finds the slots in its own text
and splits it; TEL gets one expression's text and an `Origin` for each slot. Removed:

- `Template` (with `is_text`, `canonical`, `names`, `paths`, `evaluate_tracked`) and `compile_template`.
- `tess_el.fill_template`. `fill` and `literal` stay.
- The error codes `template-unclosed` and `template-empty`.
- The `{{ }}` delimiter (decision D3, now superseded).

To migrate: text with values in it is an expression (`f'Battery {battery}%'`), or the host evaluates each
slot with `compile_expression(slot_text, origin=slot_origin)` and joins the results. For one budget or
one set of reads over several slots, the host takes the total or the union itself.

Unchanged: `compile_expression`, `compile_condition`, `select`, `compile_repeater`,
`compile_repeater_parts`, `reconcile`, `fill`, `literal`, `Expression.canonical`, the language (0.1) and
the other error codes. 0.1.2 on PyPI keeps `compile_template` and is unaffected.

### Documentation and tooling

- The documentation is published at <https://mindderivative.github.io/tess-el/> (MkDocs, built `--strict`).
- The 376 tests that compared TEL with Tesserae UI's `expr.py` were retired: Tesserae UI deleted `expr.py`
  when it moved to `tesserae-el`. The same reference tables still run against TEL.

## 0.1.2

- **Breaking: the import package is `tess_el`, not `tel`.** The top-level name `tel` clashes with the
  other project of that name on PyPI, so `import tel` is gone and there is no shim (a leftover `tel`
  would keep the clash). Change `import tel` to `import tess_el`, and `from tel import X` to
  `from tess_el import X`. Nothing else changes: the language is still TEL, language version 0.1, the
  class names (`TelError`, `TelSyntaxError`, ...) and the distribution name `tesserae-el` are the same,
  and the API is identical. Private modules move with the package (`tess_el._parser`, ...).

## 0.1.1

- `Item` and `Entry` are tuples (`(index, key, value, bindings)` and the same plus `(name, status)`):
  `items()` is about 14% and `reconcile()` about 9% faster. They can now be indexed, unpacked and
  compared by value; they are still immutable and cannot be pickled.
- Smaller compiled expressions: a name used as an operand of `+ - *`, or as `name[0]`, `name[-1]`,
  `name['k']`, is read inside its parent's closure (arithmetic 0.75 to 0.57 and subscript 0.73 to 0.36 of
  `expr.py`'s bytes). Same results and errors; text concatenation is unchanged.
- Tested on free-threaded Python 3.14t (thread tests, a CI job). The workflows use actions on Node 24.

## 0.1.0

The first release: everything in the plan up to step 8.

### The language

- Expressions over a whitelist of Python's syntax tree (arithmetic, comparisons, conditionals,
  subscripts, comprehensions, f-strings, a set of built-in functions and methods), with `cond ? a : b`
  as a second spelling of `a if cond else b`.
- `{{ }}` templates, with one step budget for all parts.
- Limits on source size, nesting, nodes, steps, ranges, repeats, powers, integers and strings; every
  limit is a named `TelLimitError`.
- Errors that carry the line and column in the host file (`Origin`), the text, a caret and a hint.

### The host side

- `Scope` (`lookup`), `MapScope`, `evaluate_tracked` (the names and attribute paths an evaluation read),
  host functions and host methods, registered at compile time.
- `compile_condition`, `Condition`, `select` and `select_tracked` for `if` / `elif` / `else` chains.
- `compile_repeater`, `compile_repeater_parts`, `Repeater.items`, `reconcile`, `reconcile_tracked`,
  `RepeaterState`: keyed entries, `<name>_0001` names that are never reused, the fewest moved entries.
- `fill`, `fill_template`, `literal` and `Expression.canonical` / `Template.canonical`: TEL's Python
  form, for building expression text from Python values and comparing two spellings.
- `compile_template` always returns a `Template` (`is_text` for plain text).

### Safety

- A host object may be carried in a scope and its attributes read; nothing may call its methods,
  also not through a list that holds it (`sum`, `sorted`, `==`, `in`, `str`, text).
- An escape corpus (233 lines, every line refused by every entry point), a Hypothesis fuzzer and
  a removal check of more than 500 deliberate breakages, each of which a test must catch.
- `docs/security-review.md` says what is protected, how it is checked and what is not guaranteed.

### Known gaps

- A compiled expression keeps about 0.5 to 0.75 times the memory of the `expr.py` it replaces, not the
  0.5 asked for (`docs/benchmarks.md`, step 8).
- Not run on a free-threaded Python build.
