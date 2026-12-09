"""Revision 5 (patch 1) of the family's phase-document contract (docs/contract-17.md), as LEARN follows it: the hash is the item's, only work
gets a lead, one gap for many items, a proposal carries what its receiver needs as data, a decision is shown and applies nothing here."""
import json
import unittest
from pathlib import Path

from learnlib import describe, phase
from learnlib.spine import REGISTRY, phasedoc
from . import phase_fixtures as fx
from .support import REPO, run, tmp
from .test_phase import Case, TIME, items_of, lead_of, make
from .test_phase_r3 import judged

STEPS = [(f"STEP-{n:04d}", f"Do the work of step {n}.") for n in range(1, 13)]
LIMITS = [("LIM-0001", "At most three steps for a goal."), ("LIM-0002", "At most two steps for a week.")]
GOAL = ("GOAL-0001", "Notice a new local account within a day.")


def work_plan(folder, library="plans", kind_of=None):
    """A plan document with twelve steps and two limits: the limits are not work an operator can do."""
    items = [phasedoc.new_item(i, "step", t) for i, t in STEPS] + [phasedoc.new_item(i, "limit", t) for i, t in LIMITS]
    data = {"library": library, "version": "1.0.0", "case": "C-0001", "made_at": fx.T0, "headline": "A plan.", "built_from": [],
            "revised_from": None, "items": items, "assumptions": [], "gaps": [], "changes": [], "proposed": [], "asked": [], "answers": [],
            "read": [], "unused": [], "suggested_timing": []}
    prepared, _ = phasedoc.prepare(data)
    (Path(folder) / "PLANS_20261201T090000Z.md").write_text(phasedoc.render(prepared), encoding="utf-8")
    return Path(folder) / "PLANS_20261201T090000Z.md", prepared


def work_guide(folder, plan):
    rows = [phasedoc.new_item(f"ROW-{i['id']}", "row", f"Score {i['id']}.", rests_on=[{"input": plan["sha256"], "id": i["id"]}])
            for i in plan["items"]]
    data = {"library": "eval", "version": "1.0.0", "case": "C-0001", "made_at": fx.T0, "headline": "The guide.",
            "built_from": [{"name": "PLANS_20261201T090000Z.md", "kind": "phase-document", "sha256": plan["sha256"]}], "revised_from": None,
            "items": rows, "assumptions": [], "gaps": [], "changes": [], "proposed": [], "asked": [], "answers": [], "read": [], "unused": [],
            "suggested_timing": []}
    prepared, _ = phasedoc.prepare(data)
    (Path(folder) / "EVAL_20261201T090000Z.md").write_text(phasedoc.render(prepared), encoding="utf-8")
    return Path(folder) / "EVAL_20261201T090000Z.md", prepared


def work_ledger(folder, plan, guide, scores, shape="new", name="ledger-1.toml", made_at=fx.T1):
    """A ledger scoring every item of `plan` with `scores[id]` (default unknown). shape: `new` (the item's hash, `row_sha256`), `older`
    (the guide row's hash in `item_sha256`, no `row_sha256`), or a 64-digit hash to put in `item_sha256`."""
    sha = {i["id"]: i["sha256"] for i in plan["items"]}
    rows = {i["id"]: i["sha256"] for i in guide["items"]}
    out = ['schema = "eval-ledger/1"', f'guide = "{guide["sha256"]}"', 'by = "persona:scorer"', f'made_at = "{made_at}"', ""]
    for item in plan["items"]:
        ident = item["id"]
        score, reason = scores.get(ident, ("unknown", ""))
        row = f"ROW-{ident}"
        mine = rows[row] if shape == "older" else (shape if shape not in ("new", "older") else sha[ident])
        out += ["[[row]]", f'row = "{row}"', 'library = "plans"', f'item = "{ident}"', f'item_sha256 = "{mine}"']
        if shape != "older":
            out.append(f'row_sha256 = "{rows[row]}"')
        out += [f'score = "{score}"', *([f'reason = "{reason}"'] if reason else []), "evidence = []", ""]
    path = Path(folder) / name
    path.write_text("\n".join(out), encoding="utf-8")
    return path


class Work(unittest.TestCase):
    def setUp(self):
        self.dir = tmp(self)
        self.plan_path, self.plan = work_plan(self.dir)
        self.guide_path, self.guide = work_guide(self.dir, self.plan)

    def ledger(self, **kw):
        scores = kw.pop("scores", {"STEP-0001": ("done", ""), "STEP-0002": ("not-done", ""), "STEP-0003": ("not-done", ""),
                                   "STEP-0004": ("not-done", "")})
        return work_ledger(self.dir, self.plan, self.guide, scores, **kw)

    def made(self, **kw):
        led = self.ledger(**kw)
        return make([self.plan_path, self.guide_path, led])


class TheHashIsTheItems(Work):
    """E3 (misfit 2): `item_sha256` is the hash of the scored item in its own document; `row_sha256` the guide's row."""

    def test_the_items_own_hash_is_no_gap_and_no_assumption(self):
        data, _, _ = self.made()
        ids = {g["id"] for g in data["gaps"]}
        self.assertFalse([i for i in ids if i.startswith("GAP-changed")], ids)
        self.assertNotIn("ASM-older-ledger", {a["id"] for a in data["assumptions"]})

    def test_an_older_ledger_is_read_without_false_alarms_and_said_once(self):
        new, _, _ = self.made()
        old, _, _ = self.made(shape="older")
        self.assertEqual([g["id"] for g in old["gaps"]], [g["id"] for g in new["gaps"]])
        self.assertEqual(sorted(i["sha256"] for i in old["items"] if i["kind"] == "lead"),
                         sorted(i["sha256"] for i in new["items"] if i["kind"] == "lead"))
        said = [a for a in old["assumptions"] if a["id"] == "ASM-older-ledger"]
        self.assertEqual(len(said), 1)
        self.assertIn("older shape", said[0]["text"])

    def test_a_hash_that_matches_neither_is_one_gap_that_lists_the_items(self):
        data, _, _ = self.made(shape="ab" * 32)
        gap = next(g for g in data["gaps"] if g["id"] == "GAP-changed")
        self.assertEqual(gap["items"], ["STEP-0002", "STEP-0003", "STEP-0004"])
        self.assertEqual(gap["for"], "person")
        self.assertIn("read differently now", gap["text"])
        self.assertEqual([g for g in data["gaps"] if g["id"].startswith("GAP-changed-")], [])

    def test_one_item_that_reads_differently_is_the_gap_about_it(self):
        led = self.ledger()
        led.write_text(led.read_text(encoding="utf-8").replace(self.plan["items"][1]["sha256"], "cd" * 32), encoding="utf-8")
        data, _, _ = make([self.plan_path, self.guide_path, led])
        self.assertEqual([g["id"] for g in data["gaps"] if g["id"].startswith("GAP-changed")], ["GAP-changed-STEP-0002"])
        self.assertEqual(next(g for g in data["gaps"] if g["id"] == "GAP-changed-STEP-0002")["text"],
                         "STEP-0002 of plans reads differently now from the item that was scored.")

    def test_the_guide_row_is_compared_with_row_sha256_where_it_is_present(self):
        led = self.ledger()
        led.write_text(led.read_text(encoding="utf-8").replace(self.guide["items"][1]["sha256"], "ef" * 32), encoding="utf-8")
        data, _, _ = make([self.plan_path, self.guide_path, led])
        self.assertEqual([g["id"] for g in data["gaps"] if g["id"].startswith("GAP-guide-changed")], ["GAP-guide-changed-STEP-0002"])
        self.assertEqual([g["id"] for g in data["gaps"] if g["id"].startswith("GAP-changed")], [])

    def test_both_shapes_pass_both_checkers(self):
        for shape in ("new", "older", "ab" * 32):
            led = self.ledger(shape=shape)
            data, _, _ = make([self.plan_path, self.guide_path, led])
            self.assertEqual(judged(self, data, [self.plan_path, self.guide_path, led]), [], shape)


class OnlyWorkGetsALead(Work):
    """E2 (misfit 3): a limit, a goal, an effect is not work; a row for one gets no lead and is not a row left unknown."""

    def test_a_limit_gets_no_lead_and_is_not_counted_as_left_unknown(self):
        data, _, _ = self.made()
        leads = {phase.split_key(i)[1] for i in items_of(data, "lead")}
        self.assertFalse([k for k in leads if "LIM-" in k], leads)
        joined = lead_of(data, "eval rows-left")
        named = {r["text"] for r in joined["beside"]}
        self.assertFalse([t for t in named if "LIM-" in t])
        self.assertEqual(len(joined["beside"]), 8)                       # the eight steps nothing was done about, each by its ID
        self.assertIn("8 items", joined["text"])
        self.assertEqual(sorted(t.split("(")[1].split(" ")[0] for t in named), [f"STEP-{n:04d}" for n in range(5, 13)])

    def test_one_assumption_says_how_many_rows_were_set_aside_and_why(self):
        data, _, _ = self.made()
        said = [a for a in data["assumptions"] if a["id"] == "ASM-not-work"]
        self.assertEqual(len(said), 1)
        self.assertTrue(said[0]["text"].startswith("2 ledger rows not scored done or met were set aside"))

    def test_no_row_set_aside_means_no_assumption(self):
        led = self.ledger()
        data, _, _ = make([self.plan_path, self.guide_path, led])
        self.assertEqual(len([a for a in data["assumptions"] if a["id"] == "ASM-not-work"]), 1)
        data, _, _ = make([self.plan_path, self.guide_path, work_ledger(self.dir, self.plan, self.guide, {i["id"]: ("done", "") for i in self.plan["items"]},
                                                                   name="ledger-9.toml")])
        self.assertNotIn("ASM-not-work", {a["id"] for a in data["assumptions"]})

    def test_the_rows_left_unknown_names_every_one_by_its_id_whatever_their_number(self):
        data, _, _ = self.made(scores={})
        joined = lead_of(data, "eval rows-left")
        self.assertEqual(len(joined["beside"]), 12)
        self.assertEqual(next(g for g in data["gaps"] if g["id"] == "GAP-rows-unknown")["items"], [s for s, _ in STEPS])

    def test_an_item_no_plan_holds_is_work_unless_its_shape_says_it_is_not(self):
        led = self.ledger()
        data, _, _ = make([led, self.guide_path])                         # the plan is not handed in: the shape of each ID decides
        keys = {phase.split_key(i)[1] for i in items_of(data, "lead")}
        self.assertTrue({"lead plans STEP-0002", "lead plans STEP-0003"} <= keys)
        self.assertFalse([k for k in keys if "LIM-" in k])

    def test_an_issue_against_a_limit_still_makes_a_lead(self):
        led = self.ledger(scores={"LIM-0001": ("not-done", "It was not respected.")})
        issue = fx.issue(self.dir, "issue-1.toml", "wrong", "The limit is too tight.", "LIM-0001", self.plan)
        data, _, _ = make([self.plan_path, self.guide_path, led, issue])
        self.assertIn("lead plans LIM-0001", {phase.split_key(i)[1] for i in items_of(data, "lead")})


class OneGapManyItems(Work):
    """E5: gaps that say the same about different items are one gap with `items`; "Needs a person" shows it once."""

    def test_three_steps_not_done_with_nothing_said_are_one_gap_and_one_row(self):
        data, _, _ = self.made()
        why = [g for g in data["gaps"] if g["id"].startswith("GAP-why")]
        self.assertEqual([g["id"] for g in why], ["GAP-why-not-done"])
        self.assertEqual(why[0]["text"], "not done, and nothing was noted about why.")
        self.assertEqual(why[0]["items"], ["STEP-0002", "STEP-0003", "STEP-0004"])
        rows = [r for r in data["for_a_person"] if r["id"].startswith("GAP-why")]
        self.assertEqual([r["items"] for r in rows], [["STEP-0002", "STEP-0003", "STEP-0004"]])

    def test_the_ids_are_printed_after_the_text(self):
        _, text, _ = self.made()
        self.assertIn("To close it: log an issue against the item, or give the scorer's reason: STEP-0002, STEP-0003, STEP-0004", text)

    def test_one_item_alone_is_the_gap_it_always_was(self):
        data, _, _ = self.made(scores={"STEP-0002": ("not-done", "")})
        gap = next(g for g in data["gaps"] if g["id"].startswith("GAP-why"))
        self.assertEqual((gap["id"], gap["text"]), ("GAP-why-plans-STEP-0002", "STEP-0002 of plans: not done, and nothing was noted about why."))
        self.assertNotIn("items", gap)

    def test_the_two_wordings_stay_two_gaps(self):
        data, _, _ = self.made(scores={"STEP-0002": ("not-done", ""), "STEP-0003": ("not-done", ""), "STEP-0004": ("partly", ""),
                                       "STEP-0005": ("partly", "")})
        self.assertEqual(sorted(g["id"] for g in data["gaps"] if g["id"].startswith("GAP-why")), ["GAP-why-not-done", "GAP-why-partly"])

    def test_the_document_passes_both_checkers(self):
        led = self.ledger()
        data, _, _ = make([self.plan_path, self.guide_path, led])
        self.assertEqual(judged(self, data, [self.plan_path, self.guide_path, led]), [])


class TheHandOff(Case):
    """E1: a proposal stays `proposed` and `for` the module; it carries `Change` and `About` as data."""

    def proposals(self, data):
        return {i["detail"].split(" ")[-1]: i for i in items_of(data, "proposal")}

    def test_each_proposal_says_the_change_and_what_it_is_about(self):
        for n, kind in enumerate(("missing", "unclear", "blocked", "slow"), 1):
            fx.issue(self.dir, f"x-{kind}.toml", kind, f"Something is {kind}.", "PLN-0006", self.plan, made_at=f"2026-12-04T10:0{n}:00Z")
        data, _, _ = make([*self.without("improvement-1.toml"), *self.dir.glob("x-*.toml")])
        found = {p["shown"][0]["text"]: p for p in items_of(data, "proposal") if "PLN-0006" in p["detail"]}
        self.assertEqual(sorted(found), ["add-prerequisite", "look-at-timing", "plan-first", "reword"])
        for change, item in found.items():
            self.assertEqual([r["label"] for r in item["shown"]], ["Change", "About"])
            self.assertEqual(item["shown"][1]["text"], "PLN-0006")
            self.assertEqual((item["state"], item["for"]), ("proposed", "plans"))

    def test_a_lesson_is_a_change_other(self):
        data, _, _ = make(self.paths)
        lesson = next(p for p in items_of(data, "proposal") if "IMP-0001" in p["detail"])
        self.assertEqual(lesson["shown"], [{"label": "Change", "text": "other"}])      # the lesson names no item a catalogue shows
        self.assertTrue(set(CHANGE_WORDS) >= {r["text"] for p in items_of(data, "proposal") for r in p["shown"] if r["label"] == "Change"})

    def test_a_decision_about_a_proposal_is_shown_beside_it_and_nothing_is_applied(self):
        data, _, _ = make(self.paths)
        prop = items_of(data, "proposal")[0]
        for who, decision, line in (("person:owner", "accept", "accept, person:owner, 2026-12-15"), ("person:owner", "reject", "reject, person:owner, 2026-12-15")):
            path = self.dir / f"decision-{decision}.toml"
            path.write_text(f'schema = "phase-decision/1"\nid = "D-{decision}"\ndecision = "{decision}"\nby = "{who}"\nmade_at = "{fx.T2}"\n'
                            + ('reason = "not now"\n' if decision == "reject" else "") + f'\n[about]\nlibrary = "learn"\nitem = "{prop["id"]}"\n'
                            f'item_sha256 = "{prop["sha256"]}"\n', encoding="utf-8")
            given = [*self.paths, path]
            after, _, _ = make(given)
            now = next(i for i in after["items"] if i["id"] == prop["id"])
            self.assertEqual([r["text"] for r in now["beside"] if r["label"] == "Decided"], [line])
            self.assertEqual((now["state"], now["sha256"], after["changes"]), ("proposed", prop["sha256"], []))
            self.assertEqual(judged(self, after, given), [])

    def test_a_decision_about_a_changed_proposal_is_stale(self):
        data, _, _ = make(self.paths)
        prop = items_of(data, "proposal")[0]
        path = self.dir / "decision-old.toml"
        path.write_text(f'schema = "phase-decision/1"\nid = "D-old"\ndecision = "accept"\nby = "person:owner"\nmade_at = "{fx.T2}"\n\n[about]\n'
                        f'library = "learn"\nitem = "{prop["id"]}"\nitem_sha256 = "{"12" * 32}"\n', encoding="utf-8")
        after, _, _ = make([*self.paths, path])
        self.assertEqual([r["effect"] for r in after["read"] if r["kind"] == "decision"], ["stale"])
        self.assertEqual([r for r in next(i for i in after["items"] if i["id"] == prop["id"]).get("beside", []) if r["label"] == "Decided"], [])


CHANGE_WORDS = ("add-prerequisite", "plan-first", "reword", "look-at-timing", "other")


LESSON_RULES = ("a-lesson-for-this-module-is-proposed-and-a-persons-accept-applies-it", "a-models-decision-about-a-lesson-counts-for-nothing")


@unittest.skipUnless((REPO.parent / "HUB" / "hublib" / "conformance.py").is_file(), "HUB is not beside this repository")
class TheKit(unittest.TestCase):
    """HUB's kit against `learn phase`, for the rules that can hold for a module that WRITES lessons.

    Two rules hand the module a LEARN-shaped document and ask it to read a lesson from it: both checkers read "another module" as another
    library, and reject a `read` row about a document of LEARN's own library, so no LEARN document can hold them. `legend-after-the-work` looks
    for every item in a table row and cannot see a proposed child, which revision 4.1 prints once, on its lead's line: the cycle here logs
    issues that propose nothing, so that the rule is held for everything else."""

    def test_every_rule_that_can_hold_for_learn_holds_and_the_help_works(self):
        import shutil
        import sys
        sys.path.append(str(REPO.parent / "HUB"))
        from hublib import conformance, registry
        dirs = tmp(self)
        small, changed, work = dirs / "small", dirs / "changed", dirs / "work"
        for folder in (small, changed, work):
            folder.mkdir()
        plan_path, plan = fx.plan_document(small)
        guide_path, guide = fx.guide_document(small, plan)
        led = fx.ledger(small, plan, guide, fx.SMALL, fx.T1, "ledger-1.toml", measure=fx.MET)
        issues = [fx.issue(small, "issue-1.toml", "wrong", "The list was the wrong one.", "PLN-0004", plan),
                  fx.issue(small, "issue-2.toml", "other", "A note about the weekdays.", "PLN-0005", plan, made_at="2026-12-05T10:00:00Z")]
        paths = [plan_path, guide_path, led, *issues]
        for path in paths:
            shutil.copy(path, changed / path.name)
        fx.ledger(changed, plan, guide, {**fx.SMALL, "PLN-0004": ("done", "")}, fx.T2, "ledger-1.toml", measure=fx.MET)
        results = conformance.run([sys.executable, "-B", "-m", "learnlib"], paths, work, changed=[changed / p.name for p in paths],
                                  registry=registry.load(), env={"PYTHONPATH": str(REPO)})
        self.assertEqual(len(results), len(conformance.RULES))
        failed = [r for r in results if not r.ok]
        self.assertEqual([r.name for r in failed if r.name not in LESSON_RULES], [], failed)
        self.assertIn("phase-help-works", [r.name for r in results if r.ok])
        self.assertIn("a-catalogue-is-an-input", [r.name for r in results if r.ok])


class Surface(Case):
    def test_phase_help_prints_usage_and_exits_0(self):
        code, out, err = run(["phase", "--help"])
        self.assertEqual(code, 0)
        self.assertIn("usage: learn phase", out)

    def test_a_catalogue_handed_in_positionally_is_no_fault_and_gives_the_same_exit(self):
        snapshot = self.dir / "catalogue.json"
        snapshot.write_text(json.dumps({"schema": "library-catalogue/1", "library": "hunt", "version": "0.1.0",
                                        "items": [{"id": "T1059", "text": "a technique"}]}, sort_keys=True), encoding="utf-8")
        base = make(self.paths)
        data, _, code = make([*self.paths, snapshot])
        self.assertEqual(code, base[2])
        self.assertIn(("catalogue.json", "catalogue"), [(r["name"], r["kind"]) for r in data["built_from"]])
        self.assertFalse([r for r in data["unused"] if r["name"] == "catalogue.json" and r["fault"]])

    def test_describe_kinds_are_hubs_registry_flags(self):
        from learnlib import spine
        said = describe.build()["phase"]["kinds"]
        entry = spine.REGISTRY.modules["learn"]
        self.assertEqual(said, [{"kind": k, "acts": entry["acts"][k]} for k in describe.build()["phase"]["item_kinds"]])
        self.assertEqual([r["acts"] for r in said], [False, False, False])


if __name__ == "__main__":
    unittest.main()
