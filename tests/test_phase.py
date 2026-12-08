"""`learn phase`: the phase spec (docs/phase-spec.md), row by row, and the family contract's part 17 for this module."""
import json
import re
import shutil
import sys
import unittest
from pathlib import Path

from learnlib import cli, describe, phase, phasecmd
from learnlib.spine import REGISTRY, inputs, phasedoc
from . import phase_fixtures as fx
from .support import REPO, registry_file, run, tmp

HUB = REPO.parent / "HUB"
CAUSAL = re.compile(r"\b(because|caused|causes|due to|owing to|as a result|therefore|root cause|led to|results? from|stems? from|"
                    r"explains?|the reason (is|was)|is why|which is why)\b", re.I)
TIME = "2026-12-08T09:00:00Z"


def make(paths, case="C-0001", made_at=TIME, token=None):
    """(the data, the text, the exit code) of a call in this process."""
    data, text = phasecmd.document([str(p) for p in paths], case, made_at, token)
    return data, text, phasedoc.exit_code(data)


def items_of(data, kind):
    return [i for i in data["items"] if i["kind"] == kind]


def to_of(item):
    return phase.split_key(item)[0]


class Case(unittest.TestCase):
    """A first cycle of invented inputs in a folder of its own."""

    def setUp(self):
        self.dir = tmp(self)
        self.paths, self.plan, self.guide = fx.first_cycle(self.dir)
        self.by_name = {p.name: p for p in self.paths}

    def without(self, *names):
        return [p for p in self.paths if p.name not in names]

    def only(self, *names):
        return [self.by_name[n] for n in names]


class Leads(Case):
    def test_one_lead_for_each_item_not_done_or_met_and_none_for_the_rest(self):
        data, _, code = make(self.paths)
        self.assertEqual(code, 0)
        leads = {phase.split_key(i)[1]: i for i in items_of(data, "lead")}
        # PLN-0003 done-differently, 0004 not-done (and a measure), 0005 partly, 0006 not-done, 0007 not-done, a lesson, and the
        # one lead that joins the two rows left unknown: seven leads from twelve rows
        self.assertEqual(sorted(leads), ["lead eval rows-left", "lead plans PLN-0003", "lead plans PLN-0004", "lead plans PLN-0005",
                                         "lead plans PLN-0006", "lead plans PLN-0007", "lead plans lesson:IMP-0001"])
        for done in ("PLN-0001", "PLN-0002", "PLN-0010"):
            self.assertNotIn(f"lead plans {done}", leads)

    def test_a_lead_groups_every_row_and_every_issue_of_its_item_in_time_order(self):
        data, _, _ = make(self.paths)
        steps = [i for i in items_of(data, "look") if "look plans PLN-0004 " in i["detail"]]
        kinds = [phase.split_key(i)[1].split(" ")[3] for i in steps]
        self.assertEqual(kinds[0], "a-planned")
        self.assertEqual([k for k in kinds if k.startswith("b-row")], ["b-row-0", "b-row-2"])     # the item's row, then the measure's
        self.assertEqual(kinds[-1][0], "c")
        issues = [i for i in items_of(data, "look") if "look plans PLN-0004 c-" in i["detail"]]
        self.assertEqual(len(issues), 1)
        later = self.dir / "issue-4.toml"
        fx.issue(self.dir, "issue-4.toml", "slow", "The answer took a week.", "PLN-0004", self.plan, made_at="2026-12-03T10:00:00Z")
        data, _, _ = make([*self.paths, later])
        mine = [i for i in items_of(data, "look") if "look plans PLN-0004 c-" in i["detail"]]
        self.assertEqual([phase.split_key(i)[1].split(" ")[3] for i in mine], sorted(phase.split_key(i)[1].split(" ")[3] for i in mine))
        self.assertIn("2026-12-03", mine[0]["text"])

    def test_a_lead_is_addressed_to_the_library_of_its_ledger_row_and_shows_the_score_and_reason_as_carried_text(self):
        data, text, _ = make(self.paths)
        lead = next(i for i in items_of(data, "lead") if i["detail"].endswith("lead plans PLN-0007"))
        self.assertEqual(lead["detail"].split(" ")[0], "addressed_to:plans")
        self.assertEqual({r["label"]: r["text"] for r in lead["shown"]}, {"For": "plans", "Score": "not-done", "Issues": "1"})
        row = next(i for i in items_of(data, "look") if "b-row-0 R-07" in i["detail"])
        self.assertTrue(row["carried"])
        self.assertEqual({r["label"]: r["text"] for r in row["shown"]}, {"Score": "not-done", "Reason": "The restore could not be started."})
        self.assertEqual(row["group"], lead["id"])
        self.assertNotIn("addressed_to", text.split("## 9. Data")[0])
        planned = next(i for i in items_of(data, "look") if "PLN-0007 a-planned" in i["detail"])
        self.assertIn("Test the restore of the reporting database from backup.", planned["text"])

    def test_where_to_look_first_is_the_issues_then_the_outcome_then_what_the_item_rests_on(self):
        outcome = self.dir / "outcome-1.toml"
        outcome.write_text(
            'schema = "phase-outcome/1"\nresult = "not-done"\nby = "person:duty analyst"\nmade_at = "2026-12-07T10:00:00Z"\n'
            f'\n[item]\nlibrary = "plans"\nid = "PLN-0007"\nsha256 = "{self.plan["items"][6]["sha256"]}"\n', encoding="utf-8")
        data, _, _ = make([*self.paths, outcome])
        mine = [i for i in items_of(data, "look") if "look plans PLN-0007 " in i["detail"]]
        self.assertEqual([phase.split_key(i)[1].split(" ")[3][0] for i in mine], ["a", "b", "c", "d"])
        recommended = [i for i in mine if i.get("recommended")]
        self.assertEqual([phase.split_key(i)[1].split(" ")[3][0] for i in recommended], ["c", "d"])
        self.assertTrue(all("because" in i for i in recommended))
        self.assertIn(outcome.name, [r["name"] for r in data["unused"]])
        self.assertFalse(next(r for r in data["unused"] if r["name"] == outcome.name)["fault"])

    def test_rows_left_unknown_with_nothing_behind_them_join_one_lead_not_one_each(self):
        data, _, _ = make(self.paths)
        joined = [i for i in items_of(data, "lead") if "rows-left" in i["detail"]]
        self.assertEqual(len(joined), 1)
        self.assertEqual(to_of(joined[0]), "eval")
        self.assertIn("2 items", joined[0]["text"])
        self.assertIn("PLN-0008", next(i for i in items_of(data, "look") if "rows-left" in i["detail"])["text"])
        self.assertIn("GAP-rows-unknown", {g["id"] for g in data["gaps"]})

    def test_an_unknown_row_with_an_issue_behind_it_is_a_lead_of_its_own(self):
        issue = fx.issue(self.dir, "issue-9.toml", "unclear", "Nobody knows who should train them.", "PLN-0008", self.plan)
        data, _, _ = make([*self.paths, issue])
        keys = [phase.split_key(i)[1] for i in items_of(data, "lead")]
        self.assertIn("lead plans PLN-0008", keys)
        self.assertIn("PLN-0009", next(i for i in items_of(data, "look") if "rows-left" in i["detail"])["text"])
        self.assertNotIn("PLN-0008", next(i for i in items_of(data, "look") if "rows-left" in i["detail"])["text"])

    def test_the_address_is_never_guessed_from_an_id_prefix(self):
        led = self.dir / "ledger-1.toml"
        led.write_text(led.read_text(encoding="utf-8").replace('library = "plans"\nitem = "PLN-0006"', 'item = "PLN-0006"'), encoding="utf-8")
        data, _, _ = make(self.paths)
        self.assertNotIn("lead plans PLN-0006", [phase.split_key(i)[1] for i in items_of(data, "lead")])
        gap = next(g for g in data["gaps"] if g["id"] == "GAP-rows-no-library")
        self.assertIn("name no library", gap["text"])
        self.assertEqual(gap["for"], "eval")
        led.write_text(led.read_text(encoding="utf-8").replace('item = "PLN-0006"', 'library = "nosuch"\nitem = "PLN-0006"'), encoding="utf-8")
        data, _, _ = make(self.paths)
        self.assertIn("GAP-rows-unknown-library", {g["id"] for g in data["gaps"]})

    def test_an_alias_of_a_library_is_addressed_to_its_token(self):
        led = self.dir / "ledger-1.toml"
        led.write_text(led.read_text(encoding="utf-8").replace('library = "plans"', 'library = "plans"').replace(
            'library = "plans"\nitem = "PLN-0004"', 'library = "hublib"\nitem = "PLN-0004"'), encoding="utf-8")
        data, _, _ = make(self.paths)
        self.assertIn("lead hub PLN-0004", [phase.split_key(i)[1] for i in items_of(data, "lead")])


class Proposals(Case):
    def test_a_proposal_is_a_proposed_row_for_the_receiving_module_and_never_applied(self):
        data, text, _ = make(self.paths)
        props = items_of(data, "proposal")
        self.assertEqual(len(props), 4)                  # three issues and one lesson
        for item in props:
            self.assertEqual(item["state"], "proposed")
            self.assertEqual(to_of(item), "plans")
        self.assertEqual({r["id"] for r in data["proposed"]}, {i["id"] for i in props})
        self.assertTrue(all(r["item"] is None and r["change"] == "added" for r in data["proposed"]))
        self.assertEqual(data["changes"], [])
        self.assertIn("Proposed, not applied", text)

    def test_each_kind_of_issue_proposes_what_the_record_supports(self):
        plan = self.plan
        made = {}
        for n, kind in enumerate(("missing", "unclear", "blocked", "slow", "wrong", "other"), 1):
            fx.issue(self.dir, f"x-{kind}.toml", kind, f"Something is {kind}.", "PLN-0006", plan, made_at=f"2026-12-04T10:0{n}:00Z")
            made[kind] = self.dir / f"x-{kind}.toml"
        data, _, _ = make([*self.without("improvement-1.toml"), *made.values()])
        said = [i["text"] for i in items_of(data, "proposal") if "PLN-0006" in i["detail"]]
        self.assertEqual(len(said), 4)
        joined = " | ".join(said)
        for start in ("Add to the prerequisites of PLN-0006", "Reword PLN-0006", "Plan first, before PLN-0006",
                      "Look at the timing suggestion of PLN-0006"):
            self.assertIn(start, joined)
        self.assertNotIn("wrong", joined)
        # the two issues that support no proposal are still shown under the lead
        looks = " | ".join(i["text"] for i in items_of(data, "look") if "PLN-0006" in i["detail"])
        self.assertIn("Something is wrong.", looks)
        self.assertIn("Something is other.", looks)

    def test_a_row_with_no_issue_and_no_reason_proposes_nothing_and_is_a_gap(self):
        data, _, _ = make(self.paths)
        self.assertEqual([i for i in items_of(data, "proposal") if "PLN-0006" in i["detail"]], [])
        gap = next(g for g in data["gaps"] if g["id"] == "GAP-why-plans-PLN-0006")
        self.assertEqual(gap["text"], "PLN-0006 of plans: not done, and nothing was noted about why.")
        self.assertEqual(gap["for"], "person")

    def test_a_reason_alone_proposes_nothing(self):
        data, _, _ = make(self.paths)
        self.assertEqual([i for i in items_of(data, "proposal") if "PLN-0003" in i["detail"] or "PLN-0004 " in i["detail"][-40:]
                          and "iss" not in i["detail"]], [])

    def test_never_retire_merely_because_something_was_not_done(self):
        data, text, _ = make(self.paths)
        self.assertEqual([c for c in data["changes"] if c["change"] == "retired"], [])
        self.assertEqual([i for i in data["items"] if i["state"] == "retired"], [])
        for item in items_of(data, "proposal"):
            self.assertNotRegex(item["text"].lower(), r"\b(retire|retired|drop|remove|delete)\b")
        for row in data["proposed"]:
            self.assertNotEqual(row["change"], "retired")

    def test_no_proposal_without_a_record_that_supports_it(self):
        data, _, _ = make(self.paths)
        held = inputs.read_all(self.paths).ids_by_hash()
        for row in data["proposed"]:
            cause = row["cause"]
            if cause["kind"] == "issue":           # an issue is cited by the hash of its record (it has no id of its own)
                self.assertIn(cause["input"], held)
                self.assertNotIn("id", cause)
            else:
                self.assertEqual(cause["kind"], "lesson")
                self.assertIn(cause["id"], held[cause["input"]])
        self.assertEqual({r["cause"]["kind"] for r in data["proposed"]}, {"issue", "lesson"})
        # no issue and no lesson: a ledger alone proposes nothing at all
        data, _, _ = make(self.only("ledger-1.toml"))
        self.assertEqual((items_of(data, "proposal"), data["proposed"]), ([], []))
        self.assertTrue(items_of(data, "lead"))

    def test_a_lesson_is_a_lead_with_its_proposals_and_a_catalogue_names_its_item(self):
        data, _, _ = make(self.paths)
        gap = {g["id"] for g in data["gaps"]}
        self.assertIn("GAP-lesson-item-IMP-0001", gap)               # no catalogue: the item it concerns cannot be named
        catalogue = self.dir / "plans-catalogue.json"
        found = {"schema": "library-catalogue/1", "library": "plans", "version": "1.0.0", "vocab": {},
                 "items": [{"id": "PLN-0007", "sha256": "ab" * 32}]}
        from learnlib.canon import sha256
        found["content_sha256"] = sha256(found)
        catalogue.write_text(json.dumps(found), encoding="utf-8")
        data, _, _ = make([*self.paths, catalogue])
        self.assertNotIn("GAP-lesson-item-IMP-0001", {g["id"] for g in data["gaps"]})
        step = next(i for i in items_of(data, "look") if "a-item" in i["detail"])
        self.assertIn("PLN-0007", step["text"])
        self.assertIn("plans-catalogue.json", [r["name"] for r in data["built_from"]])


class Masks(Case):
    def test_a_word_that_reads_as_applied_is_shown_as_written_and_nothing_is_assumed_about_it(self):
        path = fx.issue(self.dir, "issue-6.toml", "missing", "The list was done late and then accepted.", "PLN-0006", self.plan)
        data, text, _ = make([*self.paths, path])
        said = next(i["text"] for i in items_of(data, "proposal") if "PLN-0006" in i["detail"])
        self.assertIn("The list was done late and then accepted.", said)
        self.assertNotIn("\u00b7", text)
        self.assertNotIn("ASM-dot", {a["id"] for a in data["assumptions"]})
        self.assertIn("The list was done late and then accepted.", " ".join(i["text"] for i in items_of(data, "look")))

    def test_a_proposal_that_holds_done_applied_adopted_accepted_passes_both_checkers_unchanged(self):
        said = "The change was done, applied, adopted and accepted already; ffffffff00 is the build."
        path = fx.issue(self.dir, "issue-6.toml", "missing", said, "PLN-0006", self.plan)
        data, text, _ = make([*self.paths, path])
        mine = next(i for i in items_of(data, "proposal") if "PLN-0006" in i["detail"])
        self.assertTrue(mine["carried"])
        self.assertEqual(mine["state"], "proposed")
        self.assertIn(said, mine["text"])                                # as it was written: no mark, no [hash]
        self.assertNotIn("[hash]", text)
        out = self.dir / "doc.md"
        out.write_text(text, encoding="utf-8")
        inputs_ = [*self.paths, path]
        self.assertEqual(phasedoc.check(out, [str(p) for p in inputs_], registry=REGISTRY)[0], [])
        self.assertEqual(phasedoc.check(out, registry=REGISTRY)[0], [])

    def test_a_record_the_spine_cannot_hash_is_set_aside_and_does_not_stop_the_rest(self):
        lone = self.dir / "issue-7.json"
        lone.write_bytes(b'{"schema": "phase-issue/1", "what": "\\ud800"}')
        data, _, code = make([*self.paths, lone])
        self.assertEqual(code, 3)
        self.assertIn(("issue-7.json", True), [(r["name"], r["fault"]) for r in data["unused"]])
        self.assertEqual(len(items_of(data, "lead")), 7)


class HandOn(Case):
    def test_for_narrows_to_one_module_and_says_how_many_others_were_left_out(self):
        data, text, _ = make(self.paths, token="eval")
        self.assertEqual({to_of(i) for i in data["items"]}, {"eval"})
        self.assertIn("10 addressed to other modules were left out", data["headline"])
        data, text, _ = make(self.paths, token="plans")
        self.assertEqual({to_of(i) for i in data["items"]}, {"plans"})
        self.assertIn("1 addressed to other modules was left out", data["headline"])
        self.assertEqual(len([r for r in data["proposed"]]), 4)

    def test_without_for_everything_is_there_grouped_by_library(self):
        data, text, _ = make(self.paths)
        self.assertEqual({to_of(i) for i in data["items"]}, {"eval", "plans"})
        leads = {i["id"] for i in items_of(data, "lead")}
        # a lead is grouped by the library it is addressed to; a step (and a proposal for the same library) is grouped under its lead
        self.assertEqual({i["group"] for i in items_of(data, "lead")}, {"for eval", "for plans"})
        self.assertTrue(all(i["group"] in leads for i in items_of(data, "look") + items_of(data, "proposal")))
        self.assertLess(text.index("**for eval**"), text.index("**for plans**"))

    def test_the_view_of_a_module_is_itself_a_document_the_checkers_pass_alone(self):
        data, text, _ = make(self.paths, token="plans")
        path = self.dir / "view.md"
        path.write_text(text, encoding="utf-8")
        self.assertEqual(phasedoc.check(path, registry=REGISTRY)[0], [])

    def test_every_lead_and_proposal_carries_addressed_to_in_its_detail(self):
        data, _, _ = make(self.paths)
        for item in items_of(data, "lead") + items_of(data, "proposal"):
            self.assertRegex(item["detail"], r"^addressed_to:[a-z][a-z0-9]+ ")

    def test_the_command_for_prints_the_view_and_refuses_what_it_cannot(self):
        args = ["phase", *map(str, self.paths), "--made-at", TIME, "--for", "plans", "--json"]
        code, out, err = run(args)
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["headline"][:10], "For plans:")
        self.assertEqual(run(["phase", "--for", "nosuch"])[0], 2)
        out_dir = tmp(self)
        self.assertEqual(run(["phase", "--for", "plans", "--out", str(out_dir), "--made-at", TIME])[0], 2)
        self.assertEqual(list(out_dir.iterdir()), [])


class Cycles(Case):
    def first(self, name="first"):
        folder = tmp(self)
        code, out, err = run(["phase", *map(str, self.paths), "--case", "C-0001", "--made-at", fx.T1, "--out", str(folder)])
        self.assertEqual(code, 0, err)
        return folder / out.strip()

    def test_handed_its_own_document_nothing_changes(self):
        first = self.first()
        a, _, _ = make(self.paths)
        b, _, _ = make([*self.paths, first], made_at=fx.T2)
        self.assertEqual(b["revised_from"]["sha256"], phasedoc.parse(first)[0]["sha256"])
        self.assertEqual(b["items"], phasedoc.parse(first)[0]["items"])
        self.assertEqual((b["changes"], b["proposed"]), ([], phasedoc.parse(first)[0]["proposed"]))

    def test_a_lead_whose_item_is_now_done_or_met_is_retired_with_the_ledger_row_as_the_cause(self):
        first = self.first()
        before = phasedoc.parse(first)[0]
        new = fx.ledger(self.dir, self.plan, self.guide, fx.NOW_DONE, fx.T2, "ledger-2.toml", measure=fx.MET)
        data, _, _ = make([*self.without("ledger-1.toml"), new, first], made_at=fx.T2)
        old = {i["id"]: i for i in before["items"]}
        retired = {i["id"] for i in data["items"] if i["state"] == "retired"}
        gone = {i["id"] for i in before["items"] if "PLN-0004" in i["detail"] and i["kind"] != "proposal"}
        self.assertEqual({c["item"] for c in data["changes"]}, retired)
        self.assertTrue(gone <= retired)
        for change in data["changes"]:
            self.assertEqual(change["change"], "retired")
            self.assertEqual(change["cause"]["kind"], "ledger-row")
            self.assertEqual(change["cause"]["name"], "ledger-2.toml")
            self.assertIn(change["cause"]["id"], inputs.read_all([new]).ids_by_hash()[change["cause"]["input"]])
        # the lead for PLN-0007 (done-differently now) is retired too; the leads of the others are the same, byte for byte
        self.assertIn(next(i["id"] for i in before["items"] if i["detail"].endswith("lead plans PLN-0007")), retired)
        for item in data["items"]:
            if item["id"] not in retired:
                self.assertEqual(item["sha256"], old[item["id"]]["sha256"], item["id"])
        # a retired lead's proposals leave the proposed rows
        self.assertEqual({r["id"] for r in data["proposed"]} & retired, set())

    def test_a_lead_is_the_same_while_it_concerns_the_same_item(self):
        first = self.first()
        before = phasedoc.parse(first)[0]
        fx.issue(self.dir, "issue-4.toml", "slow", "The answer took a week.", "PLN-0005", self.plan, made_at="2026-12-09T10:00:00Z")
        data, _, _ = make([*self.paths, self.dir / "issue-4.toml", first], made_at=fx.T2)
        ids = {phase.split_key(i)[1]: i["id"] for i in items_of(before, "lead")}
        now = {phase.split_key(i)[1]: i["id"] for i in items_of(data, "lead")}
        self.assertEqual(ids, now)
        self.assertEqual({c["change"] for c in data["changes"]}, {"added", "changed"})
        self.assertTrue(all(c["cause"]["kind"] in ("ledger-row", "issue") for c in data["changes"]))
        self.assertEqual(len(data["proposed"]), len(before["proposed"]) + 1)      # the new issue's proposal waits, not a change

    def test_a_retired_lead_never_returns_a_new_lead_is_made_when_the_item_is_undone_again(self):
        first = self.first()
        new = fx.ledger(self.dir, self.plan, self.guide, fx.NOW_DONE, fx.T2, "ledger-2.toml", measure=fx.MET)
        second = tmp(self)
        run(["phase", *map(str, self.without("ledger-1.toml")), str(new), str(first), "--made-at", fx.T2, "--out", str(second)])
        third_ledger = fx.ledger(self.dir, self.plan, self.guide, fx.SCORES, fx.T3, "ledger-3.toml")
        data, _, _ = make([*self.without("ledger-1.toml"), third_ledger, second / "LEARN_20261215T090000Z.md"], made_at=fx.T3)
        live = [i for i in items_of(data, "lead") if i["state"] != "retired" and "PLN-0004" in i["detail"]]
        dead = [i for i in items_of(data, "lead") if i["state"] == "retired" and "PLN-0004" in i["detail"]]
        self.assertEqual((len(live), len(dead)), (1, 1))
        self.assertNotEqual(live[0]["id"], dead[0]["id"])

    def test_without_the_plan_a_new_lead_cites_the_ledger_row_and_needs_no_plan_document(self):
        first = self.first()
        new = fx.ledger(self.dir, self.plan, self.guide, {**fx.SCORES, "PLN-0002": ("not-done", "It was not started.")}, fx.T2, "ledger-2.toml")
        data, _, _ = make([*self.only("ledger-1.toml", "issue-1.toml"), new, first], made_at=fx.T2)
        lead = next(i for i in items_of(data, "lead") if i["detail"].endswith("lead plans PLN-0002"))
        change = next(c for c in data["changes"] if c["item"] == lead["id"])
        self.assertEqual((change["change"], change["cause"]["kind"], change["cause"]["name"]), ("added", "ledger-row", "ledger-2.toml"))
        self.assertIn(change["cause"]["id"], [r["id"] for r in lead["rests_on"]])
        self.assertNotIn("GAP-kept-plans-PLN-0002", {g["id"] for g in data["gaps"]})
        out = self.dir / "second.md"
        out.write_text(phasedoc.render(data), encoding="utf-8")
        given = [str(p) for p in [*self.only("ledger-1.toml", "issue-1.toml"), new, first]]
        self.assertEqual(phasedoc.check(out, given, registry=REGISTRY)[0], [])


class Inputs(Case):
    def test_handed_only_a_ledger(self):
        data, _, code = make(self.only("ledger-1.toml"))
        self.assertEqual(code, 0)
        self.assertEqual(len(items_of(data, "lead")), 6)           # no lesson
        self.assertTrue({"GAP-plan-plans", "GAP-guide"} <= {g["id"] for g in data["gaps"]})
        self.assertIn("the plan of plans was not handed in", items_of(data, "look")[1]["text"] + items_of(data, "look")[0]["text"])

    def test_handed_only_issues(self):
        data, _, code = make(self.only("issue-1.toml", "issue-2.toml", "issue-3.toml"))
        self.assertEqual(code, 0)
        self.assertEqual(len(items_of(data, "lead")), 3)
        self.assertIn("GAP-no-ledger", {g["id"] for g in data["gaps"]})
        self.assertEqual({r["label"]: r["text"] for r in items_of(data, "lead")[0]["shown"]}["Score"], "not scored")

    def test_issues_that_name_no_item_make_one_lead_for_the_module_and_a_gap(self):
        path = fx.issue(self.dir, "issue-0.toml", "other", "Something got in the way.", phase="harden")
        data, _, _ = make([path])
        self.assertEqual([phase.split_key(i)[1] for i in items_of(data, "lead")], ["lead harden no-item"])
        self.assertEqual(to_of(items_of(data, "lead")[0]), "harden")
        self.assertIn("GAP-no-item-harden", {g["id"] for g in data["gaps"]})

    def test_handed_nothing_it_says_what_it_needs_and_is_exit_0(self):
        data, text, code = make([])
        self.assertEqual((code, data["items"]), (0, []))
        gap = data["gaps"][0]
        self.assertIn("eval-ledger/1", gap["closes"])
        self.assertIn("phase-issue/1", gap["closes"])
        code, out, err = run(["phase"])
        self.assertEqual(code, 0)
        self.assertIn("GAP-input", out)

    def test_a_ledger_that_cannot_be_read_is_exit_3_and_the_rest_is_still_made(self):
        bad = self.dir / "ledger-bad.toml"
        bad.write_text('schema = "eval-ledger/1"\nmade_at = "yesterday"\n', encoding="utf-8")
        data, _, code = make([*self.paths, bad])
        self.assertEqual(code, 3)
        self.assertTrue(items_of(data, "lead"))
        self.assertIn(("ledger-bad.toml", True), [(r["name"], r["fault"]) for r in data["unused"]])

    def test_rows_that_cannot_be_read_are_left_out_and_said(self):
        led = self.dir / "ledger-1.toml"
        led.write_text(led.read_text(encoding="utf-8") + '\n[[row]]\nrow = "X-1"\nscore = "great"\nitem = "PLN-0001"\n\n[[row]]\nrow = 7\n',
                       encoding="utf-8")
        data, _, code = make(self.paths)
        self.assertEqual(code, 0)
        gap = next(g for g in data["gaps"] if g["id"] == "GAP-ledger-rows")
        self.assertIn("2 rows", gap["text"])

    def test_the_older_of_two_ledgers_is_set_aside(self):
        fx.ledger(self.dir, self.plan, self.guide, fx.NOW_DONE, fx.T2, "ledger-2.toml", measure=fx.MET)
        data, _, code = make([*self.paths, self.dir / "ledger-2.toml"])
        row = next(r for r in data["unused"] if r["name"] == "ledger-1.toml")
        self.assertEqual((row["why"], row["fault"]), ("an older ledger: the newest one is used", False))
        self.assertEqual(code, 0)

    def test_a_decision_by_a_model_counts_for_nothing_and_a_person_takes_a_proposal(self):
        data, _, _ = make(self.paths)
        prop = items_of(data, "proposal")[0]
        for who, effect, state in (("model:drafter", "counts-for-nothing", "proposed"), ("person:owner", "applied", "current")):
            path = self.dir / f"decision-{who[:3]}.toml"
            path.write_text(
                f'schema = "phase-decision/1"\nid = "D-{who[:3]}"\ndecision = "accept"\nby = "{who}"\nmade_at = "{fx.T2}"\n\n[about]\n'
                f'library = "learn"\nitem = "{prop["id"]}"\nitem_sha256 = "{prop["sha256"]}"\n', encoding="utf-8")
            after, _, _ = make([*self.paths, path])
            self.assertEqual([r["effect"] for r in after["read"] if r["kind"] == "decision"], [effect])
            self.assertEqual(next(i for i in after["items"] if i["id"] == prop["id"])["state"], state)

    def test_an_outcome_never_edits_an_item(self):
        outcome = self.dir / "outcome-9.toml"
        outcome.write_text('schema = "phase-outcome/1"\nresult = "done"\nby = "person:operator"\nmade_at = "2026-12-09T10:00:00Z"\n'
                           f'\n[item]\nlibrary = "plans"\nid = "PLN-0007"\nsha256 = "{self.plan["items"][6]["sha256"]}"\n', encoding="utf-8")
        first = tmp(self)
        run(["phase", *map(str, self.paths), "--made-at", fx.T1, "--out", str(first)])
        before = phasedoc.parse(first / "LEARN_20261208T090000Z.md")[0]
        after, _, _ = make([*self.paths, outcome, first / "LEARN_20261208T090000Z.md"], made_at=fx.T2)
        kept = {i["id"]: i["sha256"] for i in after["items"]}
        self.assertEqual({i["id"]: i["sha256"] for i in before["items"]}.items() - kept.items(), set())
        # what the person wrote is shown under the lead as one more step: no item that was there is edited
        self.assertEqual([c["change"] for c in after["changes"]], ["added"])
        self.assertIn("d-outcome", next(i for i in after["items"] if i["id"] == after["changes"][0]["item"])["detail"])


class Rules(Case):
    def test_replay_the_same_inputs_case_and_time_give_the_same_bytes(self):
        a = make(self.paths)[1]
        b = make(list(reversed(self.paths)))[1]
        self.assertEqual(a, b)
        self.assertEqual(run(["phase", *map(str, self.paths), "--made-at", TIME])[1], run(["phase", *map(str, self.paths), "--made-at", TIME])[1])

    def test_out_needs_made_at_and_never_overwrites(self):
        folder = tmp(self)
        self.assertEqual(run(["phase", *map(str, self.paths), "--out", str(folder)])[0], 2)
        self.assertEqual(list(folder.iterdir()), [])
        code, out, _ = run(["phase", *map(str, self.paths), "--made-at", TIME, "--out", str(folder)])
        self.assertEqual((code, out), (0, "LEARN_20261208T090000Z.md\n"))
        before = (folder / "LEARN_20261208T090000Z.md").read_bytes()
        self.assertEqual(run(["phase", *map(str, self.paths), "--made-at", TIME, "--out", str(folder)])[0], 1)
        self.assertEqual((folder / "LEARN_20261208T090000Z.md").read_bytes(), before)
        self.assertEqual(run(["phase", "--made-at", TIME, "--out", str(folder / "none")])[0], 2)

    def test_bad_arguments_and_paths_are_exit_2(self):
        self.assertEqual(run(["phase", str(self.dir / "nosuch")])[0], 2)
        self.assertEqual(run(["phase", "--made-at", "tomorrow"])[0], 2)
        self.assertEqual(run(["phase", "--nosuch"])[0], 2)

    def test_the_text_is_rendered_from_the_data_and_the_json_is_the_block(self):
        code, out, _ = run(["phase", *map(str, self.paths), "--made-at", TIME, "--json"])
        data = json.loads(out)
        text = run(["phase", *map(str, self.paths), "--made-at", TIME])[1]
        self.assertEqual(phasedoc.text_hash(phasedoc.text_above(text)), data["text_sha256"])
        self.assertEqual(out, phasedoc.canonical(data).decode("utf-8") + "\n")

    def test_no_causal_wording_outside_text_carried_from_an_input(self):
        reason = fx.issue(self.dir, "issue-5.toml", "missing", "It failed because the host was down, a result of the move.", "PLN-0006", self.plan)
        data, text, _ = make([*self.paths, reason])
        self.assertIn("because the host was down", text)             # carried as it was written
        above = phasedoc.text_above(text)
        carried = sorted({s for i in [*data["items"], *data["proposed"], *data["for_a_person"]] if i.get("carried")
                          for s in (i.get("text"),) if s}, key=len, reverse=True)
        for said in carried:
            above = above.replace(said, " ")
        for said in (r["why"] for r in data["unused"]):
            above = above.replace(said, " ")
        self.assertIsNone(CAUSAL.search(above), CAUSAL.search(above))
        for key in ("headline", "gaps", "assumptions", "suggested_timing"):
            self.assertIsNone(CAUSAL.search(json.dumps(data[key])) if key != "gaps" else None)
        for item in data["items"]:
            if not item.get("carried"):
                self.assertIsNone(CAUSAL.search(item["text"] + item.get("because", "")), item["text"])
        self.assertIn("Nothing here says why", data["headline"])

    def test_two_screens_is_a_note_here_and_the_small_case_fits(self):
        folder = tmp(self)
        paths, _, _ = fx.small_cycle(folder)
        _, text, _ = make(paths)
        self.assertLessEqual(phasedoc.screens(text), 2)


class Examples(unittest.TestCase):
    """The shipped phase examples are made by running the library, and nothing in them is a real name, path or address."""
    SHIPPED = REPO / "learnlib" / "data" / "phase-examples"

    def test_making_them_again_gives_the_same_bytes(self):
        from . import make_phase_examples
        made = make_phase_examples.build(tmp(self) / "again")
        theirs = sorted(p.relative_to(self.SHIPPED) for p in self.SHIPPED.rglob("*") if p.is_file())
        self.assertEqual(sorted(p.relative_to(made) for p in made.rglob("*") if p.is_file()), theirs)
        for name in theirs:
            self.assertEqual((made / name).read_bytes(), (self.SHIPPED / name).read_bytes(), str(name))

    def test_the_second_cycle_carries_forward_and_retires_two_leads(self):
        first, second = (phasedoc.parse(self.SHIPPED / "documents" / f"LEARN_{t}.md")[0] for t in ("20261208T090000Z", "20261215T090000Z"))
        self.assertEqual(len(items_of(first, "lead")), 7)
        self.assertEqual(second["revised_from"]["sha256"], first["sha256"])
        retired = [i for i in items_of(second, "lead") if i["state"] == "retired"]
        self.assertEqual(sorted(phase.split_key(i)[1] for i in retired), ["lead plans PLN-0004", "lead plans PLN-0007"])
        before = {i["id"]: i for i in first["items"]}
        same = [i for i in second["items"] if i["id"] in before and before[i["id"]]["sha256"] == i["sha256"] and i["state"] == before[i["id"]]["state"]]
        self.assertEqual((len(first["items"]), len(second["items"]), len(same), len(second["changes"])), (28, 28, 17, 11))

    def test_they_hold_no_path_address_or_name_of_a_real_place(self):
        text = "".join(p.read_text(encoding="utf-8") for p in self.SHIPPED.rglob("*") if p.is_file())
        for pattern in ("/" + "home" + "/", "/" + "Users" + "/", r"[A-Za-z]:\\", r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", r"@[A-Za-z0-9-]+\.", r"https?://"):
            self.assertIsNone(re.search(pattern, text), pattern)


class Readme(unittest.TestCase):
    def test_the_first_screen_says_it_does_not_say_why_and_a_proposal_changes_nothing_until_applied(self):
        first = " ".join(" ".join((REPO / "README.md").read_text(encoding="utf-8").splitlines()[:24]).split())
        for words in ("LEARN takes no action", "changes nothing until a person applies it", "does not say why something failed: it says where to look"):
            self.assertIn(words, first)


class Describe(unittest.TestCase):
    def test_describe_says_what_17_7_asks_for_phase(self):
        said = describe.build()
        self.assertEqual(set(said["phase"]) - {"forms"}, set(["inputs", "item_kinds", "id_shape", "same_thing", "catalogues", "siblings",
                                                             "reference_content", "case_work", "complete_input", "view"]))
        self.assertEqual(said["part17_revision"], 2)
        self.assertEqual(said["phase"]["view"]["option"], "--for")
        self.assertTrue(set(said["phase"]["view"]["values"]) <= set(REGISTRY.modules))
        self.assertEqual(said["phase"]["item_kinds"], ["lead", "look", "proposal"])
        self.assertIn("phase", [t["command"] for t in said["tools"]])
        code, out, _ = run(["describe", "--json"])
        self.assertEqual(json.loads(out)["phase"], said["phase"])

    def test_the_id_shapes_are_the_registrys(self):
        from learnlib import spine
        said = describe.build()["phase"]["id_shape"]
        for kind, shape in said.items():
            self.assertEqual(spine.REGISTRY.modules["learn"]["kinds"][kind], shape)

    def test_the_forms_are_the_spines(self):
        code, out, _ = run(["outcome", "new", "plans", "PLN-0004", "--sha256", "ab" * 32])
        self.assertEqual(code, 0)
        self.assertIn('schema = "phase-outcome/1"', out)
        self.assertIn('id = "PLN-0004"', out)
        code, out, _ = run(["issue", "new", "--phase", "plans"])
        self.assertIn('schema = "phase-issue/1"', out)
        self.assertEqual(run(["issue", "new", "plans"])[0], 2)


class Mcp(Case):
    def test_learn_phase_is_read_only_and_answers_the_data_of_the_document(self):
        from learnlib.mcp import Server, TOOL_LIST
        tool = next(t for t in TOOL_LIST if t["name"] == "learn_phase")
        self.assertTrue(tool["annotations"]["readOnlyHint"])
        records = []
        for path in self.paths:
            if path.suffix == ".md":
                records.append(phasedoc.parse(path)[0])
            else:
                import tomllib
                records.append(tomllib.loads(path.read_text(encoding="utf-8")))
        reply = Server()._call({"name": "learn_phase", "arguments": {"documents": records, "case": "C-0001", "made_at": TIME}})
        self.assertFalse(reply["isError"])
        data = reply["structuredContent"]
        self.assertEqual(data["schema"], "phase-document/1")
        self.assertEqual(len(items_of(data, "lead")), 7)
        self.assertEqual(data["sha256"], phasedoc.data_hash(data))
        bad = Server()._call({"name": "learn_phase", "arguments": {"documents": [1]}})
        self.assertTrue(bad["isError"])
        self.assertEqual(Server()._call({"name": "learn_phase", "arguments": {"made_at": "soon"}})["isError"], True)


# ------------------------------------------------------------------------------------------------ HUB beside

def hub():
    """The hublib package of the HUB repository beside this one, with the registry the spine reads, or None."""
    if not (HUB / "hublib" / "lint.py").is_file():
        return None
    if str(HUB) not in sys.path:
        sys.path.append(str(HUB))
    import hublib.registry as registry
    return registry


@unittest.skipUnless(hub() is not None, "HUB is not beside this repository")
class WithHub(Case):
    def setUp(self):
        super().setUp()
        from hublib import registry
        self.registry_module = registry
        self.reg = registry.load()             # HUB's own registry: it lists LEARN's and EVAL's records and kinds, nothing is patched

    def judge(self, doc, inputs=None):
        from hublib import lint
        if inputs is None:
            return lint.check_file(str(doc), self.reg.table())
        return lint.check_with_inputs(str(doc), [str(p) for p in inputs], self.reg.table())

    def write(self, paths, made_at=TIME, extra=()):
        folder = tmp(self)
        code, out, err = run(["phase", *map(str, paths), "--case", "C-0001", "--made-at", made_at, "--out", str(folder), *extra])
        self.assertIn(code, (0, 3), err)
        return folder / out.strip()

    def test_every_document_passes_the_independent_checker_alone_and_with_its_inputs(self):
        first = self.write(self.paths)
        new = fx.ledger(self.dir, self.plan, self.guide, fx.NOW_DONE, fx.T2, "ledger-2.toml", measure=fx.MET)
        second_inputs = [*self.without("ledger-1.toml"), new, first]
        second = self.write(second_inputs, fx.T2)
        subsets = [self.only("ledger-1.toml"), self.only("issue-1.toml", "issue-2.toml"), [], self.without("PLANS_20261201T090000Z.md"),
                   self.without("EVAL_20261201T090000Z.md", "improvement-1.toml")]
        docs = [(first, self.paths), (second, second_inputs)] + [(self.write(s), s) for s in subsets]
        for doc, given in docs:
            with self.subTest(doc=str(doc.parent.name), inputs=len(given)):
                self.assertEqual(self.judge(doc)[0], [])
                self.assertEqual(self.judge(doc, given)[0], [])
                self.assertEqual(phasedoc.check(doc, given, registry=REGISTRY)[0], [])
        self.assertTrue(items_of(phasedoc.parse(second)[0], "lead"))

    def test_a_proposal_that_holds_done_applied_adopted_accepted_passes_the_independent_checker_too(self):
        said = "The change was done, applied, adopted and accepted already; ffffffff00 is the build."
        path = fx.issue(self.dir, "issue-6.toml", "missing", said, "PLN-0006", self.plan)
        out = self.write([*self.paths, path])
        self.assertIn(said, out.read_text(encoding="utf-8"))
        self.assertEqual(self.judge(out)[0], [])
        self.assertEqual(self.judge(out, [*self.paths, path])[0], [])

    def test_the_view_of_a_module_passes_the_independent_checker_and_is_named_when_handed_in(self):
        code, text, err = run(["phase", *map(str, self.paths), "--case", "C-0001", "--made-at", TIME, "--for", "plans"])
        self.assertEqual(code, 0, err)
        view = self.dir / "view.md"
        view.write_text(text, encoding="utf-8")
        found = phasedoc.parse(view)[0]
        full = make(self.paths)[0]
        self.assertEqual((found["view_of"], found["view_for"]), (full["sha256"], "plans"))
        self.assertEqual(self.judge(view)[0], [])
        self.assertEqual(self.judge(view, self.paths)[0], [])
        data, _, _ = make([*self.paths, view], made_at=fx.T2)
        row = next(r for r in data["built_from"] if r["name"] == "view.md")
        self.assertEqual(row["view_of"], full["sha256"])
        self.assertIsNone(data["revised_from"])
        out = tmp(self)
        code, _, err = run(["phase", *map(str, self.paths), "--made-at", TIME, "--for", "plans", "--out", str(out)])
        self.assertEqual(code, 2)
        self.assertEqual(list(out.iterdir()), [])

    def test_describe_phase_equals_hubs_registry_entry_for_learn(self):
        entry = self.reg.modules["learn"]
        said = describe.build()["phase"]
        self.assertTrue(set(said["item_kinds"]) <= set(entry["kinds"]))
        for kind in said["item_kinds"]:
            self.assertEqual(said["id_shape"][kind], entry["kinds"][kind])
        self.assertTrue({"improvement/1"} <= set(entry["schemas"]))
        self.assertTrue({"eval-ledger/1"} <= set(self.reg.modules["eval"]["schemas"]))

    def test_the_kit_runs_clean_against_learn_phase(self):
        from hublib import conformance
        small = tmp(self)
        paths, plan, guide = fx.small_cycle(small)
        changed = tmp(self)
        for path in paths:
            shutil.copy(path, changed / path.name)
        fx.ledger(changed, plan, guide, {**fx.SMALL, "PLN-0004": ("done", "")}, fx.T2, "ledger-1.toml")
        work = tmp(self)
        results = conformance.run([sys.executable, "-B", "-m", "learnlib"], paths, work, changed=[changed / p.name for p in paths],
                                  registry=self.reg, env={"PYTHONPATH": str(REPO)})
        self.assertEqual([r for r in results if not r.ok], [])
        self.assertEqual(len(results), len(conformance.RULES))

    def test_the_shipped_documents_pass_the_independent_checker_alone_and_with_their_inputs(self):
        base = REPO / "learnlib" / "data" / "phase-examples"
        inputs_ = sorted((base / "inputs").iterdir())
        first, second = sorted((base / "documents").iterdir())
        self.assertEqual(self.judge(first)[0], [])
        self.assertEqual(self.judge(second)[0], [])
        self.assertEqual(self.judge(first, [p for p in inputs_ if p.name != "ledger-2.toml"])[0], [])
        self.assertEqual(self.judge(second, [p for p in inputs_ if p.name != "ledger-1.toml"] + [first])[0], [])

    def test_hubs_describe_check_accepts_ours(self):
        from hublib import describe as hub_describe
        self.assertEqual(hub_describe.phase_problems(describe.build()), [])

    def test_the_forms_pass_hubs_record_check(self):
        from hublib import records
        for kind, args in (("outcome", ["plans", "PLN-0001"]), ("issue", ["--phase", "plans"])):
            code, out, _ = run([kind, "new", *args])
            path = self.dir / f"{kind}.toml"
            path.write_text(out, encoding="utf-8")
            record = records.read(path)[0]
            self.assertEqual(record["schema"], f"phase-{kind}/1")


if __name__ == "__main__":
    unittest.main()
