"""EVAL's real ledgers, read by `learn phase` (where EVAL sits beside this repository; skipped cleanly where it does not).

EVAL writes `eval-ledger/1`. Every example ledger EVAL ships is handed to `learn phase` with the guide and plan documents of its
own folder, and the answer is held to: no traceback; both checkers pass (the spine's, and HUB's independent one where HUB is
beside); one lead for each item whose rows are not all scored done or met (the joined lead for rows left unknown counts for the
items it rests on), and for each item scored done whose intent grade says the intent was not met or met in part; no other lead for an item
scored done; the intent grade of every piece of work shown beside its lead and counted in the headline; `cannot tell` in one gap. A ledger that cannot be used is a SKIP with a printed reason, counted and
said at the end: never a silent pass.
"""
import json
import sys
import tomllib
import unittest

from learnlib import ledger, phase, phasecmd
from learnlib.spine import REGISTRY, phasedoc

from . import phase_fixtures as fx
from .support import REPO, tmp

EVAL = REPO.parent / "EVAL"
HUB = REPO.parent / "HUB"
EXAMPLES = EVAL / "examples"
GOT = {"read": [], "skipped": []}


def example_ledgers():
    return sorted(EXAMPLES.glob("*/*.toml")) if EXAMPLES.is_dir() else []


def independent():
    """HUB's independent checker and registry table, or (None, None)."""
    if not (HUB / "hublib" / "lint.py").is_file():
        return None, None
    if str(HUB) not in sys.path:
        sys.path.append(str(HUB))
    from hublib import lint, registry
    return lint, registry.load().table()


def judged(case, path, given):
    """Both checkers on one document, alone and with its inputs: the problems of each, or an empty list."""
    found = list(phasedoc.check(path, registry=REGISTRY)[0]) + list(phasedoc.check(path, [str(p) for p in given], registry=REGISTRY)[0])
    lint, table = independent()
    if lint is not None:
        found += lint.check_file(str(path), table)[0] + lint.check_with_inputs(str(path), [str(p) for p in given], table)[0]
    return found


class ReadsALedger:
    """What one filled ledger and the documents beside it must give (a mixin: the tests that hold it are below)."""

    def once(self, name, path, value, docs):
        given = [path, *docs]
        try:
            data, text = phasecmd.document([str(p) for p in given], "C-0001", fx.T1)
        except Exception as error:                               # never a traceback
            self.fail(f"{name}: {type(error).__name__}: {error}")
        out = tmp(self) / "LEARN_20261208T090000Z.md"
        out.write_text(text, encoding="utf-8")
        self.assertEqual(judged(self, out, given), [], name)
        read, why = ledger.read(value)
        self.assertIsNotNone(read, name)
        self.assertEqual(read.bad, [], f"{name}: rows of the ledger LEARN could not read")
        wanted, settled, by_item = set(), set(), {}
        for row in read.rows:
            lib = phase.library_of(row.library)
            if lib is not None:
                (settled if row.settled else wanted).add((lib, row.item))
                by_item.setdefault((lib, row.item), []).append(row)
        settled -= wanted
        for key, rows in by_item.items():                  # the intent grade makes a lead of a done item only for two pairs
            if key in settled and phase.Held.combo(rows) in (phase.WRONG_ASK, phase.LEFT_OUT):
                settled.discard(key)
                wanted.add(key)
        leads = [i for i in data["items"] if i["kind"] == "lead"]
        own = {phase.split_key(i)[1] for i in leads}
        joined = next((i for i in leads if i["detail"].endswith("rows-left")), None)
        rows_of = {}
        for row in read.rows:
            rows_of.setdefault((phase.library_of(row.library), row.item), set()).add(row.row)
        for lib, item in sorted(wanted):
            has_own = f"lead {lib} {item}" in own
            in_joined = joined is not None and bool({r["id"] for r in joined["rests_on"]} & rows_of[(lib, item)])
            self.assertEqual(int(has_own) + int(in_joined), 1, f"{name}: {item} of {lib} has not exactly one lead")
        for lib, item in sorted(settled):
            self.assertNotIn(f"lead {lib} {item}", own, f"{name}: a lead for {item}, which is scored done or met")
            if joined is not None:
                self.assertFalse({r["id"] for r in joined["rests_on"]} & rows_of[(lib, item)], f"{name}: {item} is in the joined lead")
        self.intent_is_read(name, data, read, by_item, own)

    def intent_is_read(self, name, data, read, by_item, own):
        """The intent grade is shown beside the score, counted in the headline and, for `cannot tell`, said once as a gap."""
        counts = read.counts()
        if not read.graded:
            self.assertNotIn("Intent graded", data["headline"], name)
            self.assertIn("ASM-no-intent", {a["id"] for a in data["assumptions"]}, name)
            self.assertFalse([g for g in data["gaps"] if "intent" in g["id"]], name)
            return
        said = ", ".join(f"{counts[word]} {word}" for word in ledger.INTENT_WORDS)
        self.assertIn(f"Intent graded: {said}", data["headline"], name)
        gaps = {g["id"]: g for g in data["gaps"]}
        left = set(gaps.get("GAP-rows-unknown", {}).get("items", []))       # a row left unknown is named once, there, and not as `cannot tell`
        cannot = sorted({item for (lib, item), rows in by_item.items() for r in rows if r.kind == "item" and r.intent == ledger.CANNOT and item not in left})
        if cannot:
            self.assertEqual(gaps["GAP-intent-cannot-tell"]["items"], cannot, name)
        else:
            self.assertNotIn("GAP-intent-cannot-tell", gaps, name)
        for item in data["items"]:
            key = phase.split_key(item)[1]
            if item["kind"] != "lead" or key not in own:
                continue
            for (lib, thing), rows in by_item.items():
                work = next((r for r in rows if r.kind == "item"), None)
                if key == f"lead {lib} {thing}" and work is not None and work.intent:
                    written = f"{work.intent}: {work.intent_why}" if work.intent_why else work.intent
                    self.assertIn(written, [r["text"] for r in item["beside"] if r["label"] == "Intent grade"], f"{name}: {thing}")
                    self.assertIn(work.score, [r["text"] for r in item["beside"] if r["label"] == "Scored"], f"{name}: {thing}")


@unittest.skipUnless(example_ledgers(), "EVAL and its example ledgers are not beside this repository")
class EvalsRealLedgers(ReadsALedger, unittest.TestCase):
    def skip(self, name, why):
        message = f"SKIP {name}: {why}"
        print(message, file=sys.stderr)
        GOT["skipped"].append(message)

    def test_every_example_ledger_of_eval(self):
        for path in example_ledgers():
            name = f"{path.parent.name}/{path.name}"
            with self.subTest(ledger=name):
                try:
                    value = tomllib.loads(path.read_text(encoding="utf-8"))
                except (OSError, ValueError, UnicodeDecodeError) as error:
                    self.skip(name, f"it does not parse ({type(error).__name__})")
                    continue
                if not isinstance(value, dict) or value.get("schema") != ledger.SCHEMA:
                    self.skip(name, "it is not an eval-ledger/1 (an example file of another kind)")
                    continue
                scored = [r.get("score") for r in [*value.get("row", []), *value.get("objective", [])] if isinstance(r, dict)]
                if not scored or "" in scored:
                    self.skip(name, "it is a blank form: nothing is scored in it")
                    continue
                docs = sorted([*path.parent.glob("EVAL_*.md"), *path.parent.glob("PLANS_*.md")])
                self.once(name, path, value, docs)
                GOT["read"].append(name)

    @classmethod
    def tearDownClass(cls):
        total = len(GOT["read"]) + len(GOT["skipped"])
        print(f"\nEVAL example ledgers: {len(GOT['read'])} read, {len(GOT['skipped'])} skipped, {total} in all", file=sys.stderr)


class AnOlderLedgerOfEval(ReadsALedger, unittest.TestCase):
    """A copy of an `eval-ledger/1` made before the intent grade (EVAL's first example, its `intent` and `intent_why` lines taken out), with
    the guide and plan documents of its folder. It is read as an older, valid ledger: one assumption, no gap, no intent beside any lead, the
    headline without a count, and every older rule holds. It stays in the test data so that the older shape is read wherever EVAL is not."""
    FOLDER = REPO / "tests" / "fixtures" / "eval-older-ledger"

    def test_it_is_read_with_one_assumption_and_no_gap(self):
        path = self.FOLDER / "ledger-filled.toml"
        value = tomllib.loads(path.read_text(encoding="utf-8"))
        self.assertFalse(any("intent" in row for row in value["row"]))
        self.once("older/ledger-filled.toml", path, value, sorted([*self.FOLDER.glob("EVAL_*.md"), *self.FOLDER.glob("PLANS_*.md")]))

    def test_it_has_no_lead_of_the_intent_grade_and_no_intent_beside_any_lead(self):
        given = [self.FOLDER / "ledger-filled.toml", *sorted([*self.FOLDER.glob("EVAL_*.md"), *self.FOLDER.glob("PLANS_*.md")])]
        older, _ = phasecmd.document([str(p) for p in given], "C-0001", fx.T1)
        own = {phase.split_key(i)[1] for i in older["items"] if i["kind"] == "lead"}
        self.assertNotIn("lead eval intent-ungraded", own)
        self.assertFalse([r for i in older["items"] for r in i.get("beside", []) if r["label"] == "Intent grade"])


class SyntheticLedgerShape(unittest.TestCase):
    """What EVAL writes that LEARN's reader must take, built here so that it holds where EVAL is absent."""

    def test_extra_keys_a_correction_an_unplanned_row_and_an_objective(self):
        word = "a_key_of_eval_s_own"
        value = {"schema": "eval-ledger/1", "guide": "0" * 64, "by": "person:a", "made_at": "2026-12-11T10:00:00Z", word: 1,
                 "row": [
                     {"row": "ROW-1", "kind": "row", "library": "plans", "item": "P-1", "item_sha256": "", "score": "partly", "reason": "r", "evidence": []},
                     {"row": "ROW-1", "kind": "row", "key": "ROW-1-b", "replaces": "ROW-1", "library": "plans", "item": "P-1", "score": "done",
                      "reason": "later", "evidence": [], "extra": True},
                     {"row": "ROW-2", "kind": "measure-row", "library": "plans", "item": "M-1", "score": "unknown", "evidence": []},
                     {"row": "UNPLANNED-1", "kind": "row", "unplanned": True, "library": "plans", "item": "", "score": "done", "reason": "also"},
                 ],
                 "objective": [{"row": "OBJ-1", "library": "s2t", "item": "O-1", "score": "partly-met", "read": ["ROW-1"]}]}
        got, why = ledger.read(value)
        self.assertEqual(got.bad, [])
        self.assertEqual({(r.row, r.score, r.kind, r.citable) for r in got.rows},
                         {("ROW-1", "done", "item", True), ("ROW-2", "unknown", "measure", True), ("OBJ-1", "partly-met", "objective", True)})
        self.assertEqual(got.unplanned, 1)
        self.assertEqual(got.unknown_keys, sorted(["extra", word]))


if __name__ == "__main__":
    unittest.main()
