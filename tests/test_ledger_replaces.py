"""`replaces` is honoured only for a row of the same `row` ID (the rule EVAL's check holds a ledger to); anything else is kept and noted."""

import unittest

from learnlib import ledger


def row(ident, item, key=None, replaces=None, score="done", **more):
    r = {"row": ident, "kind": "row", "library": "plans", "item": item, "score": score, "reason": "r", "evidence": []}
    if key:
        r["key"] = key
    if replaces:
        r["replaces"] = replaces
    r.update(more)
    return r


def read(*rows):
    led, why = ledger.read({"schema": ledger.SCHEMA, "row": list(rows)})
    assert led, why
    return led


class Replaces(unittest.TestCase):
    def test_a_correction_of_the_same_row_sets_the_old_one_aside(self):
        led = read(row("ROW-1", "PLN-1", score="not-done"), row("ROW-1", "PLN-1", key="b", replaces="ROW-1"))
        self.assertEqual([r.cite for r in led.rows], ["ROW-1#b"])
        self.assertEqual(led.bad, [])

    def test_a_chain_leaves_the_last(self):
        led = read(row("ROW-1", "PLN-1"), row("ROW-1", "PLN-1", key="b", replaces="ROW-1"), row("ROW-1", "PLN-1", key="c", replaces="b"))
        self.assertEqual([r.cite for r in led.rows], ["ROW-1#c"])

    def test_a_row_of_another_item_is_not_replaced_and_it_is_said(self):
        led = read(row("ROW-5", "PLN-5", score="not-done"), row("ROW-2", "PLN-2", key="x", replaces="ROW-5"))
        self.assertEqual(sorted(r.row for r in led.rows), ["ROW-2", "ROW-5"])
        self.assertTrue(any("another" in b for b in led.replace_notes))

    def test_a_row_cannot_replace_itself(self):
        led = read(row("ROW-1", "PLN-1", key="a", replaces="a"))
        self.assertEqual([r.cite for r in led.rows], ["ROW-1#a"])
        self.assertTrue(any("itself" in b for b in led.replace_notes))

    def test_a_cycle_replaces_nothing(self):
        led = read(row("ROW-1", "PLN-1", key="a", replaces="b"), row("ROW-1", "PLN-1", key="b", replaces="a"))
        self.assertEqual(len(led.rows), 1)
        self.assertTrue(any("cycle" in b for b in led.replace_notes))

    def test_a_missing_target_is_said(self):
        led = read(row("ROW-1", "PLN-1", key="a", replaces="nothing"))
        self.assertEqual(len(led.rows), 1)
        self.assertTrue(any("no row" in b for b in led.replace_notes))

    def test_a_duplicate_key_is_left_out_and_said(self):
        led = read(row("ROW-1", "PLN-1", key="k"), row("ROW-2", "PLN-2", key="k", replaces="k"))
        self.assertEqual([r.row for r in led.rows], ["ROW-1"])
        self.assertTrue(any("twice" in b for b in led.bad))

    def test_hold_to_guide_leaves_out_an_unplanned_row_the_guide_holds(self):
        led = read(row("ROW-5", "", unplanned=True, score="not-done"), row("UNPLANNED-1", "", unplanned=True, score="done"))
        self.assertEqual(led.unplanned, 2)
        self.assertEqual(led.hold_to_guide(lambda i: i == "ROW-5"), ["ROW-5"])
        self.assertEqual((led.unplanned, led.unplanned_ids), (1, ["UNPLANNED-1"]))
        self.assertTrue(any("ROW-5" in b for b in led.bad))


class OnEvalsExample(unittest.TestCase):
    """The two repro ledgers on the example EVAL ships (skipped where EVAL is not beside)."""

    def run_it(self, extra):
        import tomllib
        from learnlib import phasecmd
        from . import phase_fixtures as fx
        from .support import REPO, tmp
        folder = REPO.parent / "EVAL" / "examples" / "cycle1"
        if not (folder / "ledger-filled.toml").is_file():
            self.skipTest("EVAL is not beside")
        text = (folder / "ledger-filled.toml").read_text(encoding="utf-8") + extra
        path = tmp(self) / "ledger.toml"
        path.write_text(text, encoding="utf-8")
        docs = [folder / n for n in ("GOALS_20261130T090000Z.md", "PLANS_20261201T090000Z.md", "EVAL_20261210T090000Z.md")]
        data, _ = phasecmd.document([str(path), *[str(d) for d in docs if d.is_file()]], "C-0001", fx.T1)
        return data

    def test_a_replace_of_another_row_is_said_and_costs_no_lead(self):
        base = self.run_it("")
        extra = ('\n[[row]]\nrow = "ROW-plans-PLN-0002"\nkey = "x"\nreplaces = "ROW-plans-PLN-0005"\nlibrary = "plans"\n'
                 'item = "PLN-0002"\nscore = "done"\nreason = "r"\nevidence = []\n')
        data = self.run_it(extra)
        leads = lambda d: sorted(i["id"] for i in d["items"] if i["kind"] == "lead")
        self.assertEqual(leads(data), leads(base))
        self.assertIn("GAP-ledger-replaces", {g["id"] for g in data["gaps"]})


if __name__ == "__main__":
    unittest.main()
