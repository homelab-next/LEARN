"""Computed state and trust (design 5): every row of the table, superseded proposals, stale decisions, the weakest of."""
import unittest

from learnlib import model, state, store
from .records import analysis, decision, lesson, proposal, put
from .support import tmp, write


def derive(test, *records, extra=()):
    root = put(tmp(test), *records)
    for name, value in extra:
        write(root, name, value)
    return state.derive(store.read(root))


class Lessons(unittest.TestCase):
    def test_open_when_nothing_names_it(self):
        self.assertEqual(derive(self, lesson(1)).lesson_state, {"LRN-0001": "open"})

    def test_analysed_when_a_cluster_lists_it(self):
        d = derive(self, lesson(1), lesson(2), analysis(1, lessons=(2,)))
        self.assertEqual(d.lesson_state, {"LRN-0001": "open", "LRN-0002": "analysed"})

    def test_proposed_when_a_proposal_lists_it_even_if_analysed(self):
        d = derive(self, lesson(1), analysis(1, lessons=(1,)), proposal(1, lessons=(1,)))
        self.assertEqual(d.lesson_state["LRN-0001"], "proposed")

    def test_the_decision_wins_when_it_is_bound_to_the_current_proposal(self):
        for word, want in (("accept", "accepted-stated"), ("reject", "rejected-stated")):
            p = proposal(1)
            d = derive(self, lesson(1), p, decision(1, p, word))
            self.assertEqual(d.lesson_state["LRN-0001"], want)
            self.assertEqual(d.proposal_state["PRP-0001"], want)

    def test_the_words_accepted_and_rejected_never_appear(self):
        self.assertNotIn("accepted", model.STATES + model.PROPOSAL_STATES)
        self.assertNotIn("rejected", model.STATES + model.PROPOSAL_STATES)

    def test_a_stale_decision_counts_for_nothing(self):
        p = proposal(1)
        d = derive(self, lesson(1), proposal(1, change="Changed after the decision."), decision(1, p, "accept"))
        self.assertEqual(d.lesson_state["LRN-0001"], "proposed")
        self.assertEqual(d.standing["DEC-0001"], "stale")
        self.assertEqual(d.stale_decisions("PRP-0001"), ["DEC-0001"])
        self.assertIsNone(d.winner.get("PRP-0001"))

    def test_a_hand_edit_of_a_known_field_makes_the_decision_stale(self):
        p = proposal(1)
        d = derive(self, lesson(1), {**p, "severity": "high"}, decision(1, p))
        self.assertEqual(d.standing["DEC-0001"], "stale")

    def test_a_hand_edited_unknown_field_changes_nothing(self):
        p = proposal(1)
        d = derive(self, lesson(1, state="accepted-stated", trust_status="tested", stale=False),
                   {**p, "state": "accepted-stated", "decider": "x"}, decision(1, p, "reject"))
        self.assertEqual(d.lesson_state["LRN-0001"], "rejected-stated")
        self.assertEqual(d.proposal_state["PRP-0001"], "rejected-stated")
        self.assertEqual(d.trust(d.store.get("lesson", "LRN-0001")), "drafted")

    def test_a_lesson_edited_to_say_proposed_is_still_open(self):
        self.assertEqual(derive(self, lesson(1, state="proposed")).lesson_state["LRN-0001"], "open")

    def test_the_weakest_of_several_proposals_one_undecided_keeps_it_proposed(self):
        p1, p2 = proposal(1, affected_id="a"), proposal(2, affected_id="b")
        d = derive(self, lesson(1), p1, p2, decision(1, p1, "accept"))
        self.assertEqual(d.proposal_state, {"PRP-0001": "accepted-stated", "PRP-0002": "proposed"})
        self.assertEqual(d.lesson_state["LRN-0001"], "proposed")

    def test_the_weakest_of_accepted_and_rejected_is_rejected(self):
        p1, p2 = proposal(1, affected_id="a"), proposal(2, affected_id="b")
        d = derive(self, lesson(1), p1, p2, decision(1, p1, "accept"), decision(2, p2, "reject"))
        self.assertEqual(d.lesson_state["LRN-0001"], "rejected-stated")
        d = derive(self, lesson(1), p1, p2, decision(1, p1, "accept"), decision(2, p2, "accept"))
        self.assertEqual(d.lesson_state["LRN-0001"], "accepted-stated")


class Winning(unittest.TestCase):
    def test_the_later_date_wins(self):
        p = proposal(1)
        d = derive(self, lesson(1), p, decision(1, p, "accept", "2026-02-01"), decision(2, p, "reject", "2026-01-01"))
        self.assertEqual(d.proposal_state["PRP-0001"], "accepted-stated")
        self.assertEqual((d.standing["DEC-0001"], d.standing["DEC-0002"]), ("counts", "outweighed"))

    def test_equal_dates_the_higher_number_wins_by_value_not_text(self):
        p = proposal(1)
        d = derive(self, lesson(1), p, decision(9, p, "accept"), decision(10, p, "reject"))
        self.assertEqual(d.proposal_state["PRP-0001"], "rejected-stated")
        self.assertEqual(d.winner["PRP-0001"].id, "DEC-0010")

    def test_a_stale_decision_does_not_outweigh_a_current_one(self):
        old, new = proposal(1), proposal(1, change="v2")
        d = derive(self, lesson(1), new, decision(1, new, "accept", "2026-01-01"), decision(2, old, "reject", "2026-05-01"))
        self.assertEqual(d.proposal_state["PRP-0001"], "accepted-stated")

    def test_a_decision_without_a_good_date_loses_to_one_with(self):
        p = proposal(1)
        d = derive(self, lesson(1), p, decision(1, p, "reject", date="soon"), decision(2, p, "accept", "2020-01-01"))
        self.assertEqual(d.proposal_state["PRP-0001"], "accepted-stated")


class Superseded(unittest.TestCase):
    def test_a_proposal_another_names_in_replaces_is_superseded_and_gives_no_state(self):
        old = proposal(1)
        d = derive(self, lesson(1), old, proposal(2, replaces="PRP-0001", change="v2"))
        self.assertEqual(d.proposal_state, {"PRP-0001": "superseded", "PRP-0002": "proposed"})
        self.assertEqual(d.superseded, {"PRP-0001"})

    def test_a_decision_on_a_superseded_proposal_counts_for_nothing(self):
        old = proposal(1)
        d = derive(self, lesson(1), old, proposal(2, replaces="PRP-0001", change="v2"), decision(1, old, "accept"))
        self.assertEqual(d.standing["DEC-0001"], "superseded")
        self.assertEqual(d.lesson_state["LRN-0001"], "proposed")

    def test_a_lesson_listed_only_by_a_superseded_proposal_falls_back(self):
        old = proposal(1, lessons=(1, 2))
        d = derive(self, lesson(1), lesson(2), analysis(1, lessons=(2,)), old,
                   proposal(2, lessons=(1,), replaces="PRP-0001", change="v2"))
        self.assertEqual(d.lesson_state, {"LRN-0001": "proposed", "LRN-0002": "analysed"})

    def test_a_chain_supersedes_each_link_but_the_last(self):
        d = derive(self, lesson(1), proposal(1), proposal(2, replaces="PRP-0001"), proposal(3, replaces="PRP-0002"))
        self.assertEqual(d.superseded, {"PRP-0001", "PRP-0002"})

    def test_a_proposal_that_replaces_itself_or_a_missing_one_is_noted_and_replaces_nothing(self):
        d = derive(self, lesson(1), proposal(1, replaces="PRP-0001"), proposal(2, replaces="PRP-0009"))
        self.assertEqual(d.superseded, set())
        self.assertEqual(d.notes, ["PRP-0001 names itself in replaces", "PRP-0002 replaces PRP-0009, which is not stored"])


class Notes(unittest.TestCase):
    def test_a_decision_on_no_stored_proposal_is_an_orphan_with_a_note(self):
        d = derive(self, lesson(1), decision(1, proposal(7)))
        self.assertEqual(d.standing["DEC-0001"], "orphan")
        self.assertEqual(d.notes, ["DEC-0001 names PRP-0007, which is not stored"])

    def test_a_decision_with_a_word_that_is_not_accept_or_reject_counts_for_nothing(self):
        p = proposal(1)
        d = derive(self, lesson(1), p, decision(1, p, decision="approve"))
        self.assertEqual(d.standing["DEC-0001"], "unrecognised")
        self.assertEqual(d.lesson_state["LRN-0001"], "proposed")

    def test_a_proposal_that_lists_a_lesson_not_stored_is_noted(self):
        d = derive(self, lesson(1), proposal(1, lessons=(1, 5)))
        self.assertEqual(d.notes, ["PRP-0001 lists LRN-0005, which is not stored"])
        self.assertEqual(d.lesson_state, {"LRN-0001": "proposed"})

    def test_a_clean_folder_has_no_notes(self):
        p = proposal(1)
        self.assertEqual(derive(self, lesson(1), p, decision(1, p), analysis(1)).notes, [])

    def test_the_notes_are_in_a_fixed_order(self):
        a = derive(self, lesson(1), proposal(1, lessons=(1, 8), replaces="PRP-0009"), decision(1, proposal(7))).notes
        self.assertEqual(a, ["PRP-0001 lists LRN-0008, which is not stored",
                             "PRP-0001 replaces PRP-0009, which is not stored", "DEC-0001 names PRP-0007, which is not stored"])


class Trust(unittest.TestCase):
    def test_a_lesson_nothing_has_been_written_about_is_a_skeleton_and_the_rest_are_drafted(self):
        p = proposal(1, lessons=(2,))
        d = derive(self, lesson(1), lesson(2), lesson(3), analysis(1, lessons=(3,)), p, decision(1, p))
        words = {r.id: d.trust(r) for kind in model.KIND_ORDER for r in d.store.ordered(kind)}
        self.assertEqual(words, {"LRN-0001": "skeleton", "LRN-0002": "drafted", "LRN-0003": "drafted",
                                 "PRP-0001": "drafted", "ANC-0001": "drafted", "DEC-0001": "drafted"})

    def test_no_file_can_make_anything_reviewed_or_tested(self):
        p = proposal(1)
        d = derive(self, lesson(1, trust_status="tested", reviewed=True), {**p, "trust": "reviewed"}, decision(1, p))
        for kind in model.KIND_ORDER:
            for record in d.store.ordered(kind):
                self.assertIn(d.trust(record), ("skeleton", "drafted"))

    def test_the_words_are_the_four(self):
        self.assertEqual(model.TRUST_WORDS, ("skeleton", "drafted", "reviewed", "tested"))


class Gaps(unittest.TestCase):
    def test_no_proposal_for_a_lesson_only_a_live_one_counts(self):
        d = derive(self, lesson(1), lesson(2), proposal(1, lessons=(1,)), proposal(2, lessons=(2,), replaces="PRP-0001"))
        self.assertEqual(d.live_proposals("LRN-0001"), [])
        self.assertEqual(d.live_proposals("LRN-0002"), ["PRP-0002"])


if __name__ == "__main__":
    unittest.main()
