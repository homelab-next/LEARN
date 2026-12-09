"""Revision 4 of the family's phase-document contract (docs/contract-17.md), as LEARN follows it: `for` on every lead, look and
proposal, an outcome that suggests retiring a lead and never retires it, a lane that needs no lead, one-token `concerns`."""
import unittest

from learnlib import describe, phase
from learnlib.spine import REGISTRY, phasedoc
from . import phase_fixtures as fx
from .support import run, tmp
from .test_phase import Case, items_of, lead_of, make
from .test_phase_r3 import judged

LANE = "Already done by record"


class ForKey(Case):
    def test_every_lead_look_and_proposal_carries_for_in_its_hash_and_the_legend_has_none(self):
        data, text, _ = make(self.paths)
        self.assertEqual(describe.build()["part17_revision"], 6)
        for item in data["items"]:
            if item.get("legend"):
                self.assertNotIn("for", item)
                continue
            self.assertEqual(item["for"], item["detail"].split(" ")[0][len("addressed_to:"):])
            if item["kind"] != "proposal":
                self.assertNotIn("shown", item)                           # revision 5: only a proposal carries `Change` and `About` (as data)
            plain = {k: v for k, v in item.items() if k != "for"}
            self.assertNotEqual(phasedoc.item_sha256(plain), item["sha256"])          # `for` is in the hash
        self.assertNotIn("| For |", text)                                             # the shown label is gone
        self.assertEqual(judged(self, data, self.paths), [])

    def test_the_view_narrows_by_for(self):
        data, _, _ = make(self.paths)
        view = phase.narrow_to(data, "eval")
        kept = [i for i in view["items"] if not i.get("legend")]
        self.assertTrue(kept)
        self.assertEqual({i["for"] for i in kept}, {"eval"})


class Outcome(Case):
    def setUp(self):
        super().setUp()
        folder = tmp(self)
        run(["phase", *map(str, self.paths), "--made-at", fx.T1, "--out", str(folder)])
        self.first = folder / "LEARN_20261208T090000Z.md"
        self.before = phasedoc.parse(self.first)[0]
        self.outcome = self.dir / "outcome-7.toml"
        self.outcome.write_text('schema = "phase-outcome/1"\nresult = "done"\nby = "person:operator"\nmade_at = "2026-12-09T10:00:00Z"\n'
                                f'\n[item]\nlibrary = "plans"\nid = "PLN-0007"\nsha256 = "{self.plan["items"][6]["sha256"]}"\n', encoding="utf-8")
        self.given = [*self.without("ledger-1.toml"), self.outcome, self.first]

    def test_without_a_new_ledger_the_outcome_goes_beside_the_lead_and_a_row_suggests_retiring_it(self):
        after, _, code = make(self.given, made_at=fx.T2)
        self.assertEqual(code, 0)
        lead = lead_of(after, "plans PLN-0007")
        old = lead_of(self.before, "plans PLN-0007")
        self.assertEqual((lead["sha256"], lead["state"]), (old["sha256"], old["state"]))   # never retired on an outcome alone
        self.assertEqual(lead["beside"][-1]["label"], "Outcome")
        self.assertEqual([c for c in after["changes"] if c["item"] == lead["id"]], [])
        row = next(r for r in after["proposed"] if r["item"] == lead["id"])
        self.assertEqual((row["change"], row["cause"]["kind"], row["id"] == lead["id"]), ("retired", "outcome", False))
        self.assertIn(row["id"], [r["id"] for r in after["for_a_person"]])
        self.assertNotIn(self.outcome.name, [r["name"] for r in after["unused"]])
        self.assertEqual(judged(self, after, self.given), [])

    def test_the_suggestion_is_kept_the_next_time_and_a_person_may_take_it(self):
        after, _, _ = make(self.given, made_at=fx.T2)
        lead = lead_of(after, "plans PLN-0007")
        second = tmp(self) / "LEARN_20261215T090000Z.md"
        second.write_text(phasedoc.render(after), encoding="utf-8")
        again, _, _ = make([*self.without("ledger-1.toml"), self.outcome, second], made_at=fx.T3)
        self.assertEqual([r["id"] for r in again["proposed"] if r["item"] == lead["id"]], [r["id"] for r in after["proposed"] if r["item"] == lead["id"]])
        row = next(r for r in again["proposed"] if r["item"] == lead["id"])
        decision = self.dir / "decision-1.toml"
        decision.write_text(f'schema = "phase-decision/1"\nid = "D-1"\ndecision = "accept"\nby = "person:lead"\nmade_at = "{fx.T3}"\n\n[about]\n'
                            f'library = "learn"\nitem = "{lead["id"]}"\nitem_sha256 = "{lead["sha256"]}"\nproposal = "{row["id"]}"\n', encoding="utf-8")
        taken, _, _ = make([*self.without("ledger-1.toml"), self.outcome, second, decision], made_at=fx.T3)
        self.assertEqual(next(i for i in taken["items"] if i["id"] == lead["id"])["state"], "retired")
        self.assertEqual([c["change"] for c in taken["changes"] if c["item"] == lead["id"]], ["retired"])
        self.assertEqual([r for r in taken["proposed"] if r["item"] == lead["id"]], [])

    def test_a_new_ledger_that_scores_the_item_done_retires_it_and_the_suggestion_goes(self):
        after, _, _ = make(self.given, made_at=fx.T2)
        second = tmp(self) / "LEARN_20261215T090000Z.md"
        second.write_text(phasedoc.render(after), encoding="utf-8")
        ledger = fx.ledger(self.dir, self.plan, self.guide, fx.NOW_DONE, fx.T3, "ledger-2.toml")
        paths = [*self.without("ledger-1.toml"), ledger, second]
        now, _, _ = make(paths, made_at="2026-12-22T09:00:00Z")
        lead = lead_of(now, "plans PLN-0007")
        self.assertEqual(lead["state"], "retired")
        self.assertEqual([r for r in now["proposed"] if r["item"] == lead["id"]], [])
        self.assertEqual(judged(self, now, paths), [])

    def test_an_outcome_that_is_not_done_suggests_nothing(self):
        text = self.outcome.read_text(encoding="utf-8").replace('"done"', '"not-done"')
        self.outcome.write_text(text, encoding="utf-8")
        after, _, _ = make(self.given, made_at=fx.T2)
        self.assertEqual([r for r in after["proposed"] if r["item"] is not None], [])


class Lane(unittest.TestCase):
    def cycle(self, lane):
        folder = tmp(self)
        items = [phasedoc.new_item(i, "item", text, lane=lane if i == "PLN-0006" else None) for i, text in fx.PLAN_ITEMS]
        data = {"library": "plans", "version": "1.0.0", "case": "C-0001", "made_at": fx.T0, "headline": "Ten planned items.", "built_from": [],
                "revised_from": None, "items": items, "assumptions": [], "gaps": [], "changes": [], "proposed": [], "asked": [], "answers": [],
                "read": [], "unused": [], "suggested_timing": []}
        plan, _ = phasedoc.prepare(data)
        (folder / "PLANS_20261201T090000Z.md").write_text(phasedoc.render(plan), encoding="utf-8")
        guide_path, guide = fx.guide_document(folder, plan)
        ledger = fx.ledger(folder, plan, guide, fx.SCORES, fx.T1, "ledger-1.toml")
        return folder, plan, [folder / "PLANS_20261201T090000Z.md", guide_path, ledger]

    def test_a_step_listed_as_done_by_record_needs_no_lead_and_a_gap_says_the_two_disagree(self):
        _, _, paths = self.cycle(LANE)
        data, _, _ = make(paths)
        self.assertNotIn("lead plans PLN-0006", [phase.split_key(i)[1] for i in items_of(data, "lead")])
        self.assertIn("GAP-lane-plans-PLN-0006", {g["id"] for g in data["gaps"]})
        self.assertIn("lead plans PLN-0007", [phase.split_key(i)[1] for i in items_of(data, "lead")])   # the others are as before
        self.assertEqual(judged(self, data, paths), [])

    def test_a_lead_that_exists_shows_both_beside_it_and_is_not_changed(self):
        folder, plan, paths = self.cycle(None)
        run(["phase", *map(str, paths), "--made-at", fx.T1, "--out", str(folder)])
        first = folder / "LEARN_20261208T090000Z.md"
        before = phasedoc.parse(first)[0]
        _, _, laned = self.cycle(LANE)
        data, _, _ = make([*laned, first], made_at=fx.T2)
        lead, old = lead_of(data, "plans PLN-0006"), lead_of(before, "plans PLN-0006")
        self.assertEqual((lead["sha256"], lead["state"]), (old["sha256"], old["state"]))
        self.assertEqual([r["label"] for r in lead["beside"]].count("Lane"), 1)
        self.assertIn("Scored", [r["label"] for r in lead["beside"]])
        self.assertIn("GAP-lane-plans-PLN-0006", {g["id"] for g in data["gaps"]})


class Concerns(unittest.TestCase):
    def test_a_concern_is_one_token_split_at_the_first_colon(self):
        for good in ("plans:PLN-0004", "plans:a:b:c", "retention", "goal-2"):
            self.assertTrue(phase.one_concern(good), good)
        for bad in ("two words", "snake_word", "a.b", "", "plans:", "PLANS:x y"):
            self.assertFalse(phase.one_concern(bad), bad)


class ConcernsCarried(Case):
    def test_the_concerns_a_lead_carries_are_one_token_each(self):
        data, _, _ = make(self.paths)
        for item in data["items"]:
            for entry in item.get("concerns", []):
                self.assertTrue(phase.one_concern(entry))


if __name__ == "__main__":
    unittest.main()
