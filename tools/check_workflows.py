"""Check every workflow file: valid YAML, each job has runs-on, each needs names a job."""

import sys
from pathlib import Path

import yaml


def problems(path: Path) -> list[str]:
    try:
        data = yaml.safe_load(path.read_text())
    except yaml.YAMLError as error:
        return [f"{path}: invalid YAML: {error}"]
    if not isinstance(data, dict) or not isinstance(data.get("jobs"), dict):
        return [f"{path}: no jobs mapping"]
    found = []
    jobs = data["jobs"]
    for name, job in jobs.items():
        if not isinstance(job, dict):
            found.append(f"{path}: job {name} is not a mapping")
            continue
        if "runs-on" not in job:
            found.append(f"{path}: job {name} has no runs-on")
        needs = job.get("needs", [])
        for need in [needs] if isinstance(needs, str) else needs:
            if need not in jobs:
                found.append(f"{path}: job {name} needs unknown job {need}")
    return found


def main() -> int:
    files = sorted(
        [*Path(".forgejo/workflows").glob("*.yml"), *Path(".github/workflows").glob("*.yml")]
    )
    found = [line for path in files for line in problems(path)]
    print("\n".join(found) or f"{len(files)} workflow files OK")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
