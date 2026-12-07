#!/usr/bin/env python3
"""Measure the editor entry points: `analyze` and `completions` per call, by text length.

    python benchmarks/editor.py [--min-time 0.15] [--repeat 7]

Dev tool: nothing under `src/` imports it. A language server calls these on every keystroke, so the
figures that matter are microseconds per call for a short, a typical and a long expression.
"""

import argparse
import platform
import statistics
import sys
import timeit
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import tess_el  # noqa: E402

TEXTS = {
    "short": "battery.percent > 20",
    "typical": "'Battery ' + str(round(battery.percent)) + '%' if battery.present else 'AC'",
    "long": " + ".join(f"len(items[{n}].name.upper()) * {n}" for n in range(30)),
    "broken": "len(x.upper() + (",
}
NAMES = [f"{group}.{leaf}" for group in ("battery", "clock", "network") for leaf in "abcdefgh"]


def per_call_us(fn, min_time: float, repeat: int) -> float:
    number = 1
    while timeit.timeit(fn, number=number) < min_time:
        number *= 2
    return statistics.median(timeit.repeat(fn, number=number, repeat=repeat)) / number * 1e6


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--min-time", type=float, default=0.15)
    parser.add_argument("--repeat", type=int, default=7)
    args = parser.parse_args()
    print(f"Python {platform.python_version()} on {platform.machine()}; median of {args.repeat}")
    print(f"{'text':<10}{'chars':>7}{'analyze us':>13}{'completions us':>17}")
    for label, text in TEXTS.items():
        analyze = per_call_us(lambda t=text: tess_el.analyze(t), args.min_time, args.repeat)
        complete = per_call_us(
            lambda t=text: tess_el.completions(t, NAMES), args.min_time, args.repeat
        )
        print(f"{label:<10}{len(text):>7}{analyze:>13.1f}{complete:>17.1f}")


if __name__ == "__main__":
    main()
