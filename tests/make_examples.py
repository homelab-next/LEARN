"""Make the shipped example folder (learnlib/data/examples) BY RUNNING THE LIBRARY: nothing in it is hand-written.

    python3 -m tests.make_examples DEST      make the folder at DEST (a new or empty folder)
    python3 -m tests.make_examples --ship    replace the shipped folder with a fresh one

The inputs are the invented improvement files and catalogue snapshots under learnlib/data. The sequence is the one a person
would type: seven intake calls (each with the severity, priority and date of that lesson), one analysis, six proposals, the
decisions, and a replacement. A test makes the folder again and compares it with the shipped one byte for byte. The decision
that is stale and the lesson that is still open need a hand edit or one more intake, so they are in test fixtures, not here.
"""

import copy
import json
import shutil
import sys
from pathlib import Path

from learnlib import canon
from .support import REPO, release, run, tmp

DATA = REPO / "learnlib" / "data"
SHIPPED = DATA / "examples"
IMPROVEMENTS = DATA / "improvements"
CATALOGUES = DATA / "catalogues"
SEVEN = [  # intake: file number, severity, priority, date
    (1, "high", None, "2026-01-02"), (2, "low", "monitor", "2026-02-02"), (3, "high", None, "2026-03-02"),
    (4, None, "mitigate", "2026-04-02"), (5, "low", "monitor", "2026-05-02"), (6, None, None, "2026-06-02"),
    (7, None, None, "2026-07-02")]
SEEN = "--verification-seen"


def earlier_hunt(path):
    """The hunt snapshot as it was before an item changed: the one proposal 6 is written against, so a read with the shipped
    snapshot finds it stale."""
    found = json.loads(CATALOGUES.joinpath("hunt-example.json").read_text(encoding="utf-8"))
    found = copy.deepcopy(found)
    for item in found["items"]:
        if item["id"] == "T1543.003":
            item["sha256"] = "ab" * 32
    found["version"] = "0.0.9"
    found["content_sha256"] = canon.sha256({k: v for k, v in found.items() if k not in ("content_sha256", "taken")})
    Path(path).write_text(json.dumps(found, indent=1, sort_keys=True), encoding="utf-8")
    return path


def steps(work):
    hunt, harden = CATALOGUES / "hunt-example.json", CATALOGUES / "harden-example.json"
    old = earlier_hunt(work / "hunt-before.json")
    out = []
    for n, severity, priority, date in SEVEN:
        out.append(["intake", IMPROVEMENTS / f"example-{n}.toml", "--date", date]
                   + (["--severity", severity] if severity else []) + (["--priority", priority] if priority else []))
    out.append(["analyse", "--by", "library", "--date", "2026-03-01"])
    out += [
        ["propose", "LRN-0003", "--catalogue", harden, "--date", "2026-03-02",
         "--verification-observable", "the baseline's remote login section",
         "--verification-expected", "it names the least encryption level allowed"],
        ["propose", "LRN-0004", "--date", "2026-03-01", "--verification-observable", "the stale accounts check",
         "--verification-expected", "it names the evidence that shows an account is stale"],
        ["propose", "LRN-0005", "--catalogue", hunt, "--date", "2026-03-01", "--verification-observable",
         "the plan for scheduled tasks", "--verification-expected", "no step names a tool that no site has"],
        ["propose", "LRN-0006", "--date", "2026-03-01", "--verification-observable", "the isolation step",
         "--verification-expected", "two readers take it to mean one action"],
        ["accept", "PRP-0002", "--by", "B. Reviewer", "--date", "2026-03-10", SEEN],
        ["reject", "PRP-0002", "--by", "B. Reviewer", "--date", "2026-03-05", "--reason", "Not yet."],
        ["reject", "PRP-0003", "--by", "B. Reviewer", "--date", "2026-03-06", "--reason", "The tool is still used in one site."],
        ["accept", "PRP-0004", "--by", "B. Reviewer", "--date", "2026-03-08", SEEN],
        ["propose", "LRN-0006", "--replaces", "PRP-0004", "--date", "2026-03-09", "--verification-observable",
         "the isolation step read by two people", "--verification-expected", "both name the same action"],
        ["propose", "LRN-0007", "--catalogue", old, "--date", "2026-03-01"],
    ]
    return out


def build(dest):
    """Make the folder at dest; every command must exit 0 or 3 (a snapshot note), else RuntimeError names it."""
    dest = Path(dest)
    dest.mkdir(exist_ok=True)
    work = tmp()
    try:
        for argv in steps(work):
            code, out, err = run([*argv, "--data", dest])
            if code not in (0, 3):
                raise RuntimeError(f"{argv[0]} exited {code}: {out[:300]} {err[:300]}")
    finally:
        release(work)
    return dest


def main(argv):
    if argv == ["--ship"]:
        work = tmp()
        try:
            made = build(work / "examples")
            for kind in ("lessons", "proposals", "analysis", "decisions"):
                shutil.rmtree(SHIPPED / kind, ignore_errors=True)
                shutil.copytree(made / kind, SHIPPED / kind)
        finally:
            release(work)
        return 0
    if len(argv) == 1 and not argv[0].startswith("-"):
        build(argv[0])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
