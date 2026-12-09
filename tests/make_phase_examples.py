"""Make the shipped phase examples (learnlib/data/phase-examples) BY RUNNING THE LIBRARY.

    python3 -m tests.make_phase_examples DEST      make the folders at DEST (a new or empty folder): DEST itself, and DEST-intent beside it
    python3 -m tests.make_phase_examples --ship    replace the two shipped folders with fresh ones

Two folders are made. `phase-examples` is the ten-item cycle with a ledger of the older shape (no intent grade; HUB's contract keeps it two
screens). `phase-examples-intent` is a small cycle whose ledger carries the intent grade EVAL writes on each piece of work, so that every pair of
score and intent grade that gets a lead of its own wording is in it.

The inputs are invented: a ten-item plan document and a guide-shaped document (made with the vendored spine, as the modules that
make them would), a filled ledger written to the shape the phase spec gives (EVAL is built apart from this library), three issues
and one improvement/1 file. `learn phase` is then run on them (cycle 1), and again with a new ledger in which two items are now
done and the first document among the inputs (cycle 2). A test makes the folder again and compares it with the shipped one byte
for byte.
"""

import shutil
import sys
from pathlib import Path

from . import phase_fixtures as fx
from .support import REPO, run

SHIPPED = REPO / "learnlib" / "data" / "phase-examples"
SHIPPED_INTENT = REPO / "learnlib" / "data" / "phase-examples-intent"
CASE = "C-0001"


def build(dest):
    """Make the examples in `dest` (made if need be, and empty) and return it."""
    dest = Path(dest)
    inputs, documents = dest / "inputs", dest / "documents"
    for folder in (inputs, documents):
        folder.mkdir(parents=True, exist_ok=True)
    paths, plan, guide = fx.first_cycle(inputs)
    second = fx.ledger(inputs, plan, guide, fx.NOW_DONE, fx.T2, "ledger-2.toml", measure=fx.MET)
    one = [p for p in paths]
    code, out, err = run(["phase", *map(str, one), "--case", CASE, "--made-at", fx.T1, "--out", str(documents)])
    assert code == 0, err
    first = documents / out.strip()
    again = [p for p in paths if p.name != "ledger-1.toml"] + [second, first]
    code, out, err = run(["phase", *map(str, again), "--case", CASE, "--made-at", fx.T2, "--out", str(documents)])
    assert code == 0, err
    return dest


def build_intent(dest):
    """The small cycle with the intent grade, in `dest`, two cycles as `build` makes them. Returns it."""
    dest = Path(dest)
    inputs, documents = dest / "inputs", dest / "documents"
    for folder in (inputs, documents):
        folder.mkdir(parents=True, exist_ok=True)
    paths, plan, guide = fx.small_cycle(inputs, intents=fx.SMALL_INTENTS)
    second = fx.ledger(inputs, plan, guide, {**fx.SMALL, "PLN-0004": ("done", "")}, fx.T2, "ledger-2.toml", measure=fx.MET, intents=fx.SMALL_NOW_INTENTS)
    code, out, err = run(["phase", *map(str, paths), "--case", CASE, "--made-at", fx.T1, "--out", str(documents)])
    assert code == 0, err
    first = documents / out.strip()
    again = [p for p in paths if p.name != "ledger-1.toml"] + [second, first]
    code, out, err = run(["phase", *map(str, again), "--case", CASE, "--made-at", fx.T2, "--out", str(documents)])
    assert code == 0, err
    return dest


def main(argv):
    if argv[:1] == ["--ship"]:
        for shipped, make in ((SHIPPED, build), (SHIPPED_INTENT, build_intent)):
            if shipped.exists():
                shutil.rmtree(shipped)
            make(shipped)
    elif len(argv) == 1:
        build(argv[0])
        build_intent(argv[0] + "-intent")
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
