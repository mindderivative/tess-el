"""US English only (owner rule): no British spelling in the code, tests, docs or README.

History is exempt: the changelog and the original project brief keep their original words.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).parent.parent
SKIP = {"CHANGELOG.md", "docs/TEL Project Brief.md", "tests/test_us_spelling.py"}
SKIP_DIRS = ("graphify-out/", ".agents/", "benchmarks/results/", "uv.lock")
WORDS = re.compile(
    r"\b(?:colou?r(?<=colour)\w*|behaviour\w*|centre\w*|grey\w*|neighbour\w*|favour\w*|honour\w*"
    r"|licence\w*|labell\w+|artefact\w*|judgement\w*|cancell(?:ed|ing)|catalogue\w*|whilst|programme\w*"
    r"|defence|offence"
    r"|(?:realis|serialis|randomis|normalis|initialis|optimis|organis|recognis|summaris|minimis|maximis"
    r"|customis|finalis|utilis|standardis|synchronis|visualis|categoris|prioritis|authoris|generalis"
    r"|specialis|capitalis|sanitis|tokenis|virtualis|localis)(?:e|es|ed|ing|ation|ations)"
    r"|emphasis(?:e|es|ed|ing))\b",
    re.IGNORECASE,
)


def test_no_british_spelling_in_tracked_text():
    names = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.splitlines()
    found = []
    for name in names:
        if (
            name in SKIP
            or name.startswith(SKIP_DIRS)
            or not name.endswith((".py", ".md", ".toml", ".yml"))
        ):
            continue
        for number, line in enumerate((ROOT / name).read_text().splitlines(), 1):
            if match := WORDS.search(line):
                found.append(f"{name}:{number}: {match.group()}")
    assert not found, "British spelling (use US English):\n" + "\n".join(found)
