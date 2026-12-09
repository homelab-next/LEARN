"""Revision 5, patch 2 of the family's phase-document contract: `asks` on what is for a module, no empty `beside`, done differently is
done, and a missing plan is said only where no document of the library was handed in."""
import unittest

from learnlib import phase
from . import phase_fixtures as fx
from .test_phase import make
from .test_phase_r4 import Lane, LANE


class Asks(unittest.TestCase):
    def test_a_proposal_asks_for_a_change_and_a_lead_asks_for_attention(self):
        from .support import tmp
        paths, _, _ = fx.first_cycle(tmp(self))
        data, _, _ = make(paths)
        seen = set()
        for item in data["items"]:
            if item.get("for"):
                want = {"proposal": "change", "lead": "attention", "look": "attention"}[item["kind"]]
                self.assertEqual(item.get("asks"), want, item["id"])
                seen.add(item["kind"])
        self.assertTrue({"proposal", "lead"} <= seen)

    def test_no_item_has_an_empty_beside(self):
        from .support import tmp
        paths, _, _ = fx.first_cycle(tmp(self))
        data, _, _ = make(paths)
        self.assertTrue(all(i.get("beside") for i in data["items"] if "beside" in i))


class DoneDifferently(Lane):
    def test_a_step_scored_done_differently_under_the_done_lane_is_no_disagreement(self):
        _, _, paths = self.cycle(LANE)
        ledger = paths[2]
        scores = dict(fx.SCORES)
        scores["PLN-0006"] = ("done-differently", "Done another way.")
        folder = ledger.parent
        plan = phase.phasedoc.parse(paths[0])[0]
        guide = phase.phasedoc.parse(paths[1])[0]
        paths[2] = fx.ledger(folder, plan, guide, scores, fx.T1, "ledger-2.toml")
        data, _, _ = make(paths)
        self.assertNotIn("GAP-lane-plans-PLN-0006", {g["id"] for g in data["gaps"]})
        self.assertNotIn("lead plans PLN-0006", [phase.split_key(i)[1] for i in data["items"] if i["kind"] == "lead"])


if __name__ == "__main__":
    unittest.main()
