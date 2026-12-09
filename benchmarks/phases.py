#!/usr/bin/env python3
"""Where compile time goes: Python's tokenizer, `ast.parse`, TEL's read-and-check, the full compile.

    python benchmarks/phases.py [--min-time 0.15] [--repeat 7]

Dev tool: nothing under `src/` imports it. For each workload of `benchmarks/workloads.py` that TEL
runs (the `expr` kind) it prints microseconds per call for `tokenize` alone, `ast.parse` alone,
`tess_el._parser.parse` (reading plus the whitelist and limit checks) and `compile_expression`
(everything, ending in the closure tree). The differences are the cost of each stage.
"""

import argparse
import ast
import io
import platform
import statistics
import sys
import timeit
import tokenize
import warnings
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT))

from benchmarks.workloads import WORKLOADS  # noqa: E402

import tess_el  # noqa: E402
from tess_el import _parser  # noqa: E402

HOST = {
    "format_number": lambda x, digits=0: x,
    "pluralize": lambda n, word: word,
}  # the workloads' calls


def per_call_us(fn: Callable[[], object], min_time: float, repeat: int) -> float:
    number = 1
    while timeit.timeit(fn, number=number) < min_time:
        number *= 2
    return statistics.median(timeit.repeat(fn, number=number, repeat=repeat)) / number * 1e6


def tokens(source: str) -> int:
    return sum(1 for _ in tokenize.generate_tokens(io.StringIO(source).readline))


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-time", type=float, default=0.15)
    parser.add_argument("--repeat", type=int, default=7)
    args = parser.parse_args()
    warnings.simplefilter("ignore")
    print(f"Python {platform.python_version()} on {platform.machine()}; median of {args.repeat}")
    print(
        f"{'workload':<20}{'chars':>6}{'tokenize':>10}{'ast.parse':>11}{'read+check':>12}{'compile':>10}"
    )
    for name, kind, source, _ in WORKLOADS:
        if kind != "expr":
            continue
        row = [
            per_call_us(lambda s=source: tokens(s), args.min_time, args.repeat),
            per_call_us(lambda s=source: ast.parse(s, mode="eval"), args.min_time, args.repeat),
            per_call_us(
                lambda s=source: _parser.parse(
                    s, functions=_parser.BUILTIN_NAMES | frozenset(HOST)
                ),
                args.min_time,
                args.repeat,
            ),
            per_call_us(
                lambda s=source: tess_el.compile_expression(
                    s, language=tess_el.LANGUAGE, functions=HOST
                ),
                args.min_time,
                args.repeat,
            ),
        ]
        print(f"{name:<20}{len(source):>6}" + "".join(f"{v:>10.1f} " for v in row))


if __name__ == "__main__":
    main()
