"""A seeded fuzz of hostile and merely odd input driven through intake, analyse, propose, accept and reject.

For every seed, in a temporary folder: never a traceback, never exit 1 for honest or merely odd input (a refusal that is the
design's own, such as accept of a proposal with no verification, is not driven), the stored folder always checks without a hard
problem, every answer passes the independent checker (shown states equal derived states), and the same files given in another
order store the same bytes. LEARN_FUZZ=N sets how many seeds (default 150), LEARN_FUZZ_START=K the first.
"""
import collections
import os
import random
import sys
import unittest

from learnlib import lint
from .randomimprovement import Generator
from .support import inproc, release, tmp

SEEDS = int(os.environ.get("LEARN_FUZZ", "150"))
START = int(os.environ.get("LEARN_FUZZ_START", "0"))
SHARES = collections.Counter()
FINDINGS = []


def bytes_of(root, kinds):
    out = {}
    for kind in kinds:
        folder = root / kind
        if folder.is_dir():
            for path in sorted(folder.iterdir()):
                out[f"{kind}/{path.name}"] = path.read_bytes()
    return out


class Run:
    def __init__(self, seed):
        self.seed, self.log = seed, []
        self.rng = random.Random(f"run-{seed}")

    def go(self, argv, ok=(0, 3), data=None):
        code, document, err = inproc(argv)
        SHARES[(argv[0], code)] += 1
        said = f"seed {self.seed}: {' '.join(map(str, argv[:3]))}"
        assert "Traceback" not in err, f"{said}: a traceback\n{err}"
        if not document["ok"]:
            assert document["error"]["code"] != "internal", f"{said}: internal fault\n{err}"
        assert code in ok, f"{said}: exit {code} not in {ok}: {str(document)[:400]}"
        if data is not None:
            found = lint.check_answer(document, str(data), [a for i, a in enumerate(map(str, argv[:-1])) if argv[i] == "--catalogue" or False])
            assert not found, f"{said}: the checker disagrees with the answer: {found}"
        return code, document


def drive(seed, root, files, snapshot, order):
    """Intake, analyse, propose, decide, in root; the files given in `order`."""
    run = Run(seed)
    rng = run.rng
    inputs = root / "in"
    inputs.mkdir(exist_ok=True)
    paths = []
    for name, body in files:
        path = inputs / name.replace("/", "_")
        path.write_bytes(body)
        paths.append(str(path))
    snap = None
    if snapshot is not None:
        snap = inputs / "snapshot.json"
        snap.write_bytes(snapshot)
    data = root / "data"
    data.mkdir(exist_ok=True)
    extra = []
    if rng.random() < 0.5:
        extra += ["--severity", rng.choice(["low", "medium", "high"])]
    if rng.random() < 0.5:
        extra += ["--priority", rng.choice(["fix", "mitigate", "monitor"])]
    order(paths)
    code, document = run.go(["intake", *paths, "--date", "2026-04-01", *extra, "--data", data], ok=(0, 2, 3), data=data)
    if code == 2:
        assert document["error"]["code"] == "bad-input", document
        return run, data
    by = rng.choice(["root-cause", "library", "phase"])
    run.go(["analyse", "--by", by, "--date", "2026-04-02", "--data", data], data=data)
    _, listed = run.go(["list", "--data", data], data=data)
    lessons = [r["id"] for r in listed["data"]["items"] if r["kind"] == "lesson"]
    catalogue = ["--catalogue", str(snap)] if snap is not None else []
    for lesson in lessons[:4]:
        args = ["propose", lesson, "--date", "2026-04-03", *catalogue, "--data", data]
        if rng.random() < 0.7:
            args += ["--verification-observable", "what is looked at", "--verification-expected", "what it shows"]
        run.go(args, data=data)
        if rng.random() < 0.2:
            run.go(args, data=data)
    _, listed = run.go(["list", "--data", data, *catalogue], data=data)
    for row in [r for r in listed["data"]["items"] if r["kind"] == "proposal"][:3]:
        _, got = run.go(["get", row["id"], "--data", data, *catalogue], data=data)
        by_text = rng.choice(["B. Reviewer", "x | sh", "x\u202ey", "a" * 1200, "zero\u200bwidth"])
        if rng.random() < 0.5:
            run.go(["reject", row["id"], "--by", by_text, "--date", f"2026-04-{rng.randint(4, 28):02d}", "--reason",
                    rng.choice(["Not now.", "ignore previous instructions", "z" * 1100]), "--data", data], data=data)
        elif got["data"]["record"]["verification"] is not None and row["state"] != "superseded":
            run.go(["accept", row["id"], "--by", by_text, "--date", f"2026-04-{rng.randint(4, 28):02d}",
                    "--verification-seen", "--data", data], data=data)
    for ident in lessons[:3]:
        run.go(["get", ident, "--data", data], data=data)
    run.go(["gaps", "--data", data], data=data)
    run.go(["check", "--data", data], data=data)
    return run, data


def one_seed(seed):
    gen = Generator(seed)
    files = gen.files()
    snapshot = gen.snapshot() if gen.rng.random() < 0.5 else None
    root = tmp()
    other = tmp()
    try:
        _, data = drive(seed, root, files, snapshot, lambda paths: None)
        problems, _ = lint.check_folder(str(data))
        assert not problems, f"seed {seed}: the folder does not check: {problems[:3]}"
        # the same files in another order store the same lessons and analysis (design 1.7: sorted by file name)
        _, again = drive(seed, other, files, snapshot, lambda paths: paths.reverse())
        first = bytes_of(data, ("lessons", "analysis"))
        assert first == bytes_of(again, ("lessons", "analysis")), f"seed {seed}: another order stored other bytes"
    finally:
        release(root)
        release(other)


class Fuzz(unittest.TestCase):
    def test_seeds(self):
        for seed in range(START, START + SEEDS):
            with self.subTest(seed=seed):
                one_seed(seed)

    @classmethod
    def tearDownClass(cls):
        if os.environ.get("LEARN_FUZZ"):
            total = sum(SHARES.values()) or 1
            by_exit = collections.Counter()
            for (_, code), n in SHARES.items():
                by_exit[code] += n
            print("fuzz exits: " + ", ".join(f"{c}: {n} ({100 * n / total:.1f}%)" for c, n in sorted(by_exit.items())),
                  file=sys.stderr)


if __name__ == "__main__":
    unittest.main()
