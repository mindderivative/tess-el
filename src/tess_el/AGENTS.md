# src/tess_el (the library)

Not auto-loaded: read this before editing here.

* After any change under `src/tess_el/`, run the removal check (`tools/removal_check.py`: it breaks each language rule on purpose and checks that a test fails; about 13 minutes, 500+ rules, or one `--group`). It is heavy: run it only on the Orchestrator's word (a CI job, or one capped run in the background), never plainly on the owner's workstation. A survivor is an untested or redundant rule; a guard that protects memory or time can be redundant for results, so pin it with a `tracemalloc` or wall-clock test instead of deleting it. Rules picked by `nth` can point at the wrong line after code moves.
* Every allowed node, name, attribute and call needs a refusal test and a removal check; every limit needs a test that it fails fast (`sandbox-escape-review`). The escape corpus is `tests/escape_corpus/*.txt`: one expression per line, then its error code.
* Public names are `tess_el.__all__`; adding or removing one updates `tests/test_evaluator_limits.py` (exports) and `docs/`. Error codes are listed in `docs/error-codes.md` and checked by `tests/test_error_codes.py`.
