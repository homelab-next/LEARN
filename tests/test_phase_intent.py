"""The intent grade (EVAL's `intent` and `intent_why` on a piece of work): read beside the score and kept apart from it. The score says
whether the work was done; the intent grade says whether it served what was wanted. Four pairs get a lead of their own wording; nothing
here says why; a ledger with no `intent` key is an older, valid ledger; neither key touches a hash."""
import unittest

from learnlib import ledger, phase
from . import phase_fixtures as fx
from .test_phase import CAUSAL, items_of, lead_of, make
from .support import REPO, tmp

M, P, N, C = fx.MEETS, fx.PARTLY, fx.NOT_MEET, fx.CANNOT
SCORES = {item: ("done", "") for item, _ in fx.PLAN_ITEMS}
SCORES.update({"PLN-0003": ("done-differently", "Another way."), "PLN-0004": ("not-done", "No list."), "PLN-0005": ("partly", "Weekdays only."),
               "PLN-0006": ("not-done", "Not started."), "PLN-0007": ("not-done", "Host down.")})
INTENTS = {
    "PLN-0001": (M, "It does what the goal asks."),           # done, met: no lead
    "PLN-0002": (N, "The period agreed is not the one the owner needs."),   # done, not met
    "PLN-0003": (P, "Only the weekly sections are covered."),               # done differently, partly
    "PLN-0004": (M, "The feed made the list unnecessary."),                 # not done, met
    "PLN-0005": (M, "Weekdays were all the goal asked."),                   # partly, met
    "PLN-0006": (N, "Still unanswered."),                                   # not done, not met: the older rule
    "PLN-0007": (C, "No intent was handed in."),                            # not done, cannot tell
    "PLN-0008": (C, "No intent was handed in."),
    "PLN-0009": (C, "Nothing was handed in."),
    "PLN-0010": (P, ""),
}


class Intent(unittest.TestCase):
    def setUp(self):
        self.dir = tmp(self)
        plan_path, self.plan = fx.plan_document(self.dir)
        guide_path, self.guide = fx.guide_document(self.dir, self.plan)
        self.base = [plan_path, guide_path]

    def run_with(self, intents, scores=SCORES, **more):
        ledger_path = fx.ledger(self.dir, self.plan, self.guide, scores, fx.T1, f"ledger-{len(list(self.dir.glob('ledger-*')))}.toml",
                                intents=intents, **more)
        return make([*self.base, ledger_path])[0]

    def lead(self, data, item):
        return lead_of(data, f"plans {item}")

    def labels(self, lead):
        return [r["label"] for r in lead.get("beside", [])]

    def test_done_and_not_meeting_the_intent_is_a_lead_that_says_so_for_the_module_that_planned_it(self):
        data = self.run_with(INTENTS)
        lead = self.lead(data, "PLN-0002")
        self.assertEqual(lead["text"], "PLN-0002 of plans was done, and it did not serve the intent: look at whether the plan asked for the right thing.")
        self.assertEqual((lead["for"], lead["asks"], lead["state"]), ("plans", "attention", "current"))
        beside = {r["label"]: r["text"] for r in lead["beside"]}
        self.assertEqual(beside["Scored"], "done")
        self.assertEqual(beside["Intent grade"], "does not meet intent: The period agreed is not the one the owner needs.")
        self.assertEqual(self.labels(lead), ["Planned", "Scored", "Intent grade"])
        self.assertEqual([i for i in items_of(data, "proposal") if "PLN-0002" in i["text"]], [])

    def test_done_and_partly_meeting_the_intent_says_to_look_at_what_was_left_out(self):
        lead = self.lead(self.run_with(INTENTS), "PLN-0003")                # done-differently counts as done
        self.assertEqual(lead["text"], "PLN-0003 of plans was done, and it served the intent only in part: look at what was left out.")
        self.assertEqual(self.labels(lead), ["Planned", "Scored", "Reason", "Intent grade"])
        done = self.run_with({"PLN-0001": (P, "Half.")}, {**SCORES, "PLN-0003": ("done", "")})
        self.assertEqual(self.lead(done, "PLN-0001")["text"], "PLN-0001 of plans was done, and it served the intent only in part: look at what was left out.")

    def test_not_done_or_partly_and_the_intent_met_says_the_step_may_not_be_needed_and_proposes_to_retire_it(self):
        data = self.run_with(INTENTS)
        for item in ("PLN-0004", "PLN-0005"):
            lead = self.lead(data, item)
            self.assertEqual(lead["text"], f"The intent of {item} of plans was met without this work as planned: look at whether the step is still needed.")
            props = [i for i in items_of(data, "proposal") if phase.split_key(i)[1].startswith(f"prop plans {item} ")]
            self.assertEqual(len(props), 1, item)
            prop = props[0]
            self.assertEqual((prop["text"], prop["for"], prop["asks"], prop["state"], prop["group"]),
                             (f"Look at retiring {item}: its intent was met without it", "plans", "change", "proposed", lead["id"]))
            self.assertEqual({r["label"]: r["text"] for r in prop["shown"]}, {"Change": "other", "About": item})
            self.assertFalse(prop.get("carried"))
        self.assertEqual(self.labels(self.lead(data, "PLN-0004"))[:3], ["Planned", "Scored", "Reason"])

    def test_done_and_meeting_the_intent_gives_no_lead_and_the_other_pairs_keep_the_older_rule(self):
        data = self.run_with(INTENTS)
        own = {phase.split_key(i)[1] for i in items_of(data, "lead")}
        self.assertNotIn("lead plans PLN-0001", own)
        older = self.run_with(None)
        self.assertEqual(self.lead(data, "PLN-0006")["text"], self.lead(older, "PLN-0006")["text"])          # not done, did not meet: as before
        self.assertEqual(self.labels(self.lead(data, "PLN-0006")), ["Planned", "Scored", "Reason", "Intent grade"])
        self.assertEqual(self.labels(self.lead(older, "PLN-0006")), ["Planned", "Scored", "Reason"])

    def test_no_wording_of_a_lead_or_proposal_says_why(self):
        data = self.run_with(INTENTS)
        for item in data["items"]:
            if item["kind"] in ("lead", "proposal", "look"):
                self.assertIsNone(CAUSAL.search(item["text"]), item["text"])

    def test_cannot_tell_is_one_grouped_gap_and_one_lead_with_the_reasons_beside(self):
        data = self.run_with(INTENTS)
        gap = next(g for g in data["gaps"] if g["id"] == "GAP-intent-cannot-tell")
        self.assertEqual(gap["text"], "The intent could not be graded for these.")
        self.assertEqual(gap["items"], ["PLN-0007", "PLN-0008", "PLN-0009"])
        self.assertEqual((gap["for"], gap["closes"]), ("person", "hand in the goal document the work was planned for, or the outcome of the work"))
        joined = lead_of(data, "eval intent-ungraded")
        self.assertEqual(joined["for"], "eval")
        self.assertEqual([r["text"] for r in joined["beside"]],       # PLN-0007 has a lead of its own and shows its reason there
                         ["cannot tell (PLN-0008 of plans): No intent was handed in.", "cannot tell (PLN-0009 of plans): Nothing was handed in."])
        self.assertIn("2 items", joined["text"])
        self.assertEqual(self.labels(self.lead(data, "PLN-0007")), ["Planned", "Scored", "Reason", "Intent grade"])
        self.assertEqual(self.lead(data, "PLN-0007")["beside"][-1]["text"], "cannot tell: No intent was handed in.")

    def test_how_many_rows_got_each_word_is_in_the_headline(self):
        data = self.run_with(INTENTS)
        self.assertTrue(data["headline"].endswith(" Intent graded: 3 meets intent, 2 partly meets intent, 2 does not meet intent, 3 cannot tell."),
                        data["headline"])
        found = ledger.read({"schema": ledger.SCHEMA, "row": [{"row": f"R-{n}", "kind": "row", "library": "plans", "item": f"PLN-{n:04d}", "score": "done",
                                                                "intent": word} for n, word in enumerate([M, M, P, N, C, C, C], 1)]})[0]
        self.assertEqual(found.counts(), {M: 2, P: 1, N: 1, C: 3, "none": 0})

    def test_a_row_with_no_grade_among_graded_ones_is_counted_apart(self):
        data = self.run_with({"PLN-0001": (M, ""), "PLN-0002": (N, "x")})
        self.assertIn("Intent graded: 1 meets intent, 0 partly meets intent, 1 does not meet intent, 0 cannot tell (8 with no grade).", data["headline"])

    def test_an_older_ledger_has_one_assumption_and_no_gap_and_the_older_rules(self):
        data = self.run_with(None)
        self.assertEqual([a["id"] for a in data["assumptions"] if "intent" in a["id"]], ["ASM-no-intent"])
        self.assertFalse([g for g in data["gaps"] if "intent" in g["id"]])
        self.assertNotIn("Intent graded", data["headline"])
        self.assertFalse([r for i in data["items"] for r in i.get("beside", []) if r["label"] == "Intent grade"])
        self.assertEqual(sorted(phase.split_key(i)[1] for i in items_of(data, "lead")),
                         ["lead plans PLN-0003", "lead plans PLN-0004", "lead plans PLN-0005", "lead plans PLN-0006", "lead plans PLN-0007"])
        graded = self.run_with(INTENTS)
        self.assertEqual([a["id"] for a in graded["assumptions"] if "intent" in a["id"]], ["ASM-intent"])

    def test_a_row_made_the_older_way_and_graded_is_read_the_same(self):
        data = self.run_with(INTENTS, older=True)
        self.assertIn("ASM-older-ledger", {a["id"] for a in data["assumptions"]})
        self.assertEqual(self.lead(data, "PLN-0002")["beside"][-1]["text"], "does not meet intent: The period agreed is not the one the owner needs.")
        self.assertNotIn("GAP-changed", {g["id"] for g in data["gaps"]})

    def test_the_intent_grade_never_moves_a_hash_or_the_hash_check(self):
        a, b = self.run_with({**INTENTS, "PLN-0006": (N, "one")}), self.run_with({**INTENTS, "PLN-0006": (P, "two")})
        self.assertEqual(self.lead(a, "PLN-0006")["id"], self.lead(b, "PLN-0006")["id"])
        self.assertEqual(self.lead(a, "PLN-0006")["sha256"], self.lead(b, "PLN-0006")["sha256"])       # the words differ, the hash does not
        self.assertNotEqual(self.lead(a, "PLN-0006")["beside"], self.lead(b, "PLN-0006")["beside"])
        for data in (a, b, self.run_with(None)):
            self.assertFalse({g["id"] for g in data["gaps"]} & {"GAP-changed", "GAP-guide-changed"})

    def test_a_word_that_is_none_of_the_four_is_one_gap_and_the_row_is_read_with_no_grade(self):
        data = self.run_with({"PLN-0002": ("it was fine", "x"), "PLN-0001": (M, "")})
        gap = next(g for g in data["gaps"] if g["id"] == "GAP-ledger-intent")
        self.assertEqual(gap["items"], ["R-02"])
        self.assertNotIn("lead plans PLN-0002", {phase.split_key(i)[1] for i in items_of(data, "lead")})

    def test_a_lead_is_retired_when_the_next_ledger_meets_the_intent(self):
        first = self.run_with(INTENTS)
        self.assertEqual(self.lead(first, "PLN-0002")["state"], "current")
        path = self.dir / "LEARN_20261201T090000Z.md"
        from learnlib.spine import phasedoc
        path.write_text(phasedoc.render(first), encoding="utf-8")
        second_ledger = fx.ledger(self.dir, self.plan, self.guide, SCORES, fx.T2, "ledger-next.toml", intents={**INTENTS, "PLN-0002": (M, "Now it does.")})
        data = make([*self.base, second_ledger, path], made_at=fx.T2)[0]
        lead = self.lead(data, "PLN-0002")
        self.assertEqual(lead["state"], "retired")
        self.assertEqual([r["label"] for r in lead["beside"]], ["Planned", "Scored", "Intent grade"])
        self.assertEqual(lead["beside"][-1]["text"], "meets intent: Now it does.")

    def test_unknown_with_a_grade_shows_the_grade_in_the_joined_lead(self):
        data = self.run_with({"PLN-0008": (M, "ok")}, {**SCORES, "PLN-0008": ("unknown", "")})
        joined = lead_of(data, "eval rows-left")
        self.assertIn("meets intent (PLN-0008 of plans): ok", [r["text"] for r in joined["beside"]])

    def test_a_row_left_unknown_with_nothing_handed_in_is_named_once_and_not_as_cannot_tell(self):
        data = self.run_with({"PLN-0008": (C, "No outcome was handed in.")}, {**SCORES, "PLN-0008": ("unknown", "")})
        self.assertIn("PLN-0008", next(g for g in data["gaps"] if g["id"] == "GAP-rows-unknown")["items"])
        gap = [g for g in data["gaps"] if g["id"] == "GAP-intent-cannot-tell"]
        self.assertNotIn("PLN-0008", gap[0]["items"] if gap else [])
        joined = lead_of(data, "eval rows-left")
        self.assertFalse([r for r in joined["beside"] if "cannot tell" in r["text"]], joined["beside"])
        self.assertIn("Scored", [r["label"] for r in joined["beside"]])

    def test_the_documents_pass_both_checkers_alone_and_with_their_inputs(self):
        from learnlib import phasecmd
        from .test_phase_eval import judged
        for name, intents in (("graded", INTENTS), ("older", None)):
            with self.subTest(name):
                ledger_path = fx.ledger(self.dir, self.plan, self.guide, SCORES, fx.T1, f"ledger-{name}.toml", intents=intents)
                given = [*self.base, ledger_path]
                _, text = phasecmd.document([str(p) for p in given], "C-0001", fx.T1)
                out = self.dir / f"LEARN_{name}_20261208T090000Z.md"
                out.write_text(text, encoding="utf-8")
                self.assertEqual(judged(self, out, given), [])


class TheShippedIntentExample(unittest.TestCase):
    """`learnlib/data/phase-examples-intent`: a small cycle whose ledger carries the intent grade; the ten-item example beside it is the
    older shape (no grade). Both are made by running the library."""
    SHIPPED = REPO / "learnlib" / "data" / "phase-examples-intent"
    OLDER = REPO / "learnlib" / "data" / "phase-examples"

    def test_making_it_again_gives_the_same_bytes(self):
        from . import make_phase_examples
        made = make_phase_examples.build_intent(tmp(self) / "again")
        theirs = sorted(p.relative_to(self.SHIPPED) for p in self.SHIPPED.rglob("*") if p.is_file())
        self.assertEqual(sorted(p.relative_to(made) for p in made.rglob("*") if p.is_file()), theirs)
        for name in theirs:
            self.assertEqual((made / name).read_bytes(), (self.SHIPPED / name).read_bytes(), str(name))

    def test_one_lead_shows_both_grades_and_every_pair_that_matters_is_in_it(self):
        from learnlib.spine import phasedoc
        first = phasedoc.parse(self.SHIPPED / "documents" / "LEARN_20261208T090000Z.md")[0]
        by = {phase.split_key(i)[1]: i for i in items_of(first, "lead")}
        wrong = by["lead plans PLN-0001"]
        self.assertEqual([(r["label"], r["text"]) for r in wrong["beside"]][1:],
                         [("Scored", "done"), ("Intent grade", "does not meet intent: The checklist exists, but no log source was ever onboarded with it.")])
        self.assertIn("did not serve the intent", wrong["text"])
        self.assertIn("served the intent only in part", by["lead plans PLN-0003"]["text"])
        self.assertIn("met without this work as planned", by["lead plans PLN-0004"]["text"])
        self.assertNotIn("lead plans PLN-0002", by)                                     # done and met: no lead
        self.assertEqual([g["items"] for g in first["gaps"] if g["id"] == "GAP-intent-cannot-tell"], [["PLN-0005"]])
        props = [i for i in items_of(first, "proposal") if i["text"].startswith("Look at retiring")]
        self.assertEqual([(i["asks"], i["for"]) for i in props], [("change", "plans")])

    def test_the_second_cycle_retires_the_leads_whose_intent_is_now_met_and_the_count_changes(self):
        from learnlib.spine import phasedoc
        second = phasedoc.parse(self.SHIPPED / "documents" / "LEARN_20261215T090000Z.md")[0]
        retired = sorted(phase.split_key(i)[1] for i in items_of(second, "lead") if i["state"] == "retired")
        self.assertEqual(retired, ["lead plans PLN-0001", "lead plans PLN-0004"])
        self.assertIn("Intent graded: 8 meets intent, 1 partly meets intent, 0 does not meet intent, 1 cannot tell.", second["headline"])

    def test_it_stays_within_two_screens_and_the_older_example_has_no_grade(self):
        from learnlib.spine import phasedoc
        for path in sorted((self.SHIPPED / "documents").iterdir()):
            self.assertLessEqual(phasedoc.screens(path.read_text(encoding="utf-8")), 2, path.name)
        for path in sorted((self.OLDER / "documents").iterdir()):
            data = phasedoc.parse(path)[0]
            self.assertNotIn("Intent graded", data["headline"])
            self.assertIn("ASM-no-intent", {a["id"] for a in data["assumptions"]})
            self.assertFalse([r for i in data["items"] for r in i.get("beside", []) if r["label"] == "Intent grade"])

    def test_both_checkers_pass_each_document_alone_and_with_its_inputs_and_it_holds_no_real_path_or_address(self):
        import re
        from .test_phase_eval import judged
        inputs_ = sorted((self.SHIPPED / "inputs").iterdir())
        first, second = sorted((self.SHIPPED / "documents").iterdir())
        self.assertEqual(judged(self, first, [p for p in inputs_ if p.name != "ledger-2.toml"]), [])
        self.assertEqual(judged(self, second, [p for p in inputs_ if p.name != "ledger-1.toml"] + [first]), [])
        text = "".join(p.read_text(encoding="utf-8") for p in self.SHIPPED.rglob("*") if p.is_file())
        for pattern in ("/" + "home" + "/", "/" + "Users" + "/", r"[A-Za-z]:\\", r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", r"@[A-Za-z0-9-]+\.", r"https?://"):
            self.assertIsNone(re.search(pattern, text), pattern)


@unittest.skipUnless((REPO.parent / "HUB" / "hublib" / "conformance.py").is_file(), "HUB is not beside this repository")
class TheKitWithTheIntentGrade(unittest.TestCase):
    def test_every_rule_that_can_hold_for_learn_holds_with_a_ledger_that_carries_the_intent_grade(self):
        import shutil
        import sys
        sys.path.append(str(REPO.parent / "HUB"))
        from hublib import conformance, registry
        from .test_phase_r5 import LESSON_RULES
        dirs = tmp(self)
        small, changed, work = dirs / "small", dirs / "changed", dirs / "work"
        for folder in (small, changed, work):
            folder.mkdir()
        plan_path, plan = fx.plan_document(small)
        guide_path, guide = fx.guide_document(small, plan)
        led = fx.ledger(small, plan, guide, SCORES, fx.T1, "ledger-1.toml", measure=fx.MET, intents=INTENTS)
        paths = [plan_path, guide_path, led]
        for path in paths:
            shutil.copy(path, changed / path.name)
        fx.ledger(changed, plan, guide, {**SCORES, "PLN-0004": ("done", "")}, fx.T2, "ledger-1.toml", measure=fx.MET,
                  intents={**INTENTS, "PLN-0002": (M, "Now it does.")})
        results = conformance.run([sys.executable, "-B", "-m", "learnlib"], paths, work, changed=[changed / p.name for p in paths],
                                  registry=registry.load(), env={"PYTHONPATH": str(REPO)})
        self.assertEqual(len(results), len(conformance.RULES))
        failed = [r for r in results if not r.ok]
        self.assertEqual([r.name for r in failed if r.name not in LESSON_RULES], [], failed)


if __name__ == "__main__":
    unittest.main()
