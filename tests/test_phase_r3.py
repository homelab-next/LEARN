"""Revision 3 of the family's phase-document contract (docs/contract-17.md), as LEARN follows it: what was handed in is beside the
lead, objectives are cited, `concerns` and `under` are read, a superseding plan is met, the legend is there, and the example is short."""
import sys
import unittest

from learnlib import describe, ledger, phase
from learnlib.spine import REGISTRY, phasedoc
from . import phase_fixtures as fx
from .support import REPO, run, tmp
from .test_phase import Case, HUB, items_of, lead_of, make


def hub_lint():
    if not (HUB / "hublib" / "lint.py").is_file():
        return None, None
    if str(HUB) not in sys.path:
        sys.path.append(str(HUB))
    from hublib import lint, registry
    return lint, registry.load().table()


def judged(test, data, given):
    """Both checkers, alone and with the inputs, on the document the data holds: the problems found, or []."""
    path = tmp(test) / phasedoc.file_name("learn", data["made_at"])
    path.write_text(phasedoc.render(data), encoding="utf-8")
    found = list(phasedoc.check(path, registry=REGISTRY)[0]) + list(phasedoc.check(path, [str(p) for p in given], registry=REGISTRY)[0])
    lint, table = hub_lint()
    if lint is not None:
        found += lint.check_file(str(path), table)[0] + lint.check_with_inputs(str(path), [str(p) for p in given], table)[0]
    return found


class Beside(Case):
    def test_every_row_is_carried_text_naming_its_input_and_the_record_id(self):
        data, _, _ = make(self.paths)
        held = {r["sha256"]: r["name"] for r in data["built_from"]}
        for lead in items_of(data, "lead"):
            for row in lead["beside"]:
                self.assertIn(row["input"], held)
                self.assertTrue(row["text"].strip())
            self.assertNotIn("shown", lead)                                   # revision 4: the module addressed is the item key `for`, not a label
            self.assertEqual(lead["for"], lead["detail"].split(" ")[0][len("addressed_to:"):])
        scored = [r for r in lead_of(data, "plans PLN-0004")["beside"] if r["label"] == "Scored"]
        self.assertTrue(all(held[r["input"]] == "ledger-1.toml" for r in scored))
        issue = next(r for r in lead_of(data, "plans PLN-0004")["beside"] if r["label"] == "Issue")
        self.assertEqual(held[issue["input"]], "issue-1.toml")
        self.assertNotIn("id", issue)                                    # the record has no id of its own

    def test_an_issue_with_an_id_of_its_own_is_cited_by_it(self):
        path = self.dir / "issue-8.toml"
        path.write_text(path_text(self.plan, "ISS-8"), encoding="utf-8")
        data, _, _ = make([*self.paths, path])
        issue = [r for r in lead_of(data, "plans PLN-0006")["beside"] if r["label"] == "Issue"]
        self.assertEqual([r.get("id") for r in issue], ["ISS-8"])

    def test_a_lead_is_byte_identical_as_an_item_across_cycles_while_the_same_thing_is_open(self):
        folder = tmp(self)
        code, out, err = run(["phase", *map(str, self.paths), "--made-at", fx.T1, "--out", str(folder)])
        self.assertEqual(code, 0, err)
        first = folder / out.strip()
        before = phasedoc.parse(first)[0]
        for number, kind in enumerate(("slow", "wrong", "other"), 1):
            fx.issue(self.dir, f"issue-x{number}.toml", kind, f"Another thing {number}.", "PLN-0005", self.plan, made_at=f"2026-12-1{number}T10:00:00Z")
        extra = [self.dir / f"issue-x{n}.toml" for n in (1, 2, 3)]
        again, _, _ = make([*self.paths, *extra, first], made_at=fx.T2)
        old = {i["id"]: i for i in before["items"]}
        for lead in items_of(again, "lead"):
            held = old[lead["id"]]
            self.assertEqual(lead["sha256"], held["sha256"])
            self.assertEqual({k: v for k, v in lead.items() if k != "beside"}, {k: v for k, v in held.items() if k != "beside"})
        self.assertEqual([c for c in again["changes"] if c["change"] == "changed"], [])

    def test_the_lesson_is_beside_its_lead_and_the_legend_is_there(self):
        data, text, _ = make(self.paths)
        lesson = lead_of(data, "plans lesson:IMP-0001")
        self.assertEqual([r["label"] for r in lesson["beside"]], ["Lesson", "Says"])
        self.assertEqual({r["id"] for r in lesson["beside"]}, {"IMP-0001"})
        legend = items_of(data, "word")
        self.assertEqual({i["legend"] for i in legend}, {True})
        said = " ".join(i["text"] for i in legend)
        for words in ("lead says where to look", "look is one more place", "changes nothing until a person takes it", "Nothing here says why"):
            self.assertIn(words, said)
        self.assertLess(text.index("### How to read this"), text.index("## 4. Assumptions"))
        self.assertGreater(text.index("### How to read this"), text.index("LED-0002"))

    def test_the_view_of_a_module_keeps_the_legend(self):
        data, _, _ = make(self.paths, token="plans")
        self.assertEqual(len(items_of(data, "word")), 4)
        data, _, _ = make(self.paths, token="eval")
        self.assertEqual(len(items_of(data, "word")), 4)

    def test_the_documents_pass_both_checkers(self):
        data, _, _ = make(self.paths)
        self.assertEqual(judged(self, data, self.paths), [])


def path_text(plan, ident):
    sha = next(i["sha256"] for i in plan["items"] if i["id"] == "PLN-0006")
    return ('schema = "phase-issue/1"\nid = "%s"\nphase = "plans"\nkind = "other"\nwhat = "Nobody had the key."\nby = "person:duty analyst"\n'
            'made_at = "2026-12-04T10:00:00Z"\n\n[item]\nlibrary = "plans"\nid = "PLN-0006"\nsha256 = "%s"\n' % (ident, sha))


class Objectives(Case):
    def objective_ledger(self, score="partly-met", key=None):
        lines = ['schema = "eval-ledger/1"', f'guide = "{self.guide["sha256"]}"', 'by = "persona:scorer"', f'made_at = "{fx.T1}"', "",
                 "[[objective]]", 'row = "OBJ-s2t-O-1"', 'library = "s2t"', 'item = "O-1"', f'score = "{score}"', 'reason = "Two of three effects."',
                 'read = ["R-01"]', ""]
        if key:
            lines.insert(-1, f'key = "{key}"')
        path = self.dir / "ledger-obj.toml"
        path.write_text("\n".join(lines), encoding="utf-8")
        return path

    def test_an_objective_scored_not_met_or_partly_met_has_a_lead_resting_on_its_row(self):
        path = self.objective_ledger()
        data, _, _ = make([path])
        lead = lead_of(data, "s2t O-1")
        ledger_hash = next(r["sha256"] for r in data["built_from"] if r["name"] == path.name)
        self.assertEqual(lead["rests_on"], [{"input": ledger_hash, "id": "OBJ-s2t-O-1"}])
        self.assertEqual([(r["label"], r["text"], r["id"]) for r in lead["beside"]],
                         [("Scored", "partly-met (OBJ-s2t-O-1)", "OBJ-s2t-O-1"), ("Reason", "Two of three effects.", "OBJ-s2t-O-1")])
        self.assertEqual(judged(self, data, [path]), [])

    def test_an_objective_scored_met_has_none_and_a_keyed_row_is_cited_by_row_and_key(self):
        data, _, _ = make([self.objective_ledger("met")])
        self.assertEqual(items_of(data, "lead"), [])
        data, _, _ = make([self.objective_ledger(key="k2")])
        self.assertEqual([r["id"] for r in lead_of(data, "s2t O-1")["rests_on"]], ["OBJ-s2t-O-1#k2"])

    def test_the_cause_of_a_new_lead_is_the_ledger_row_and_an_issue_is_also(self):
        folder = tmp(self)
        code, out, err = run(["phase", *map(str, self.paths), "--made-at", fx.T1, "--out", str(folder)])
        self.assertEqual(code, 0, err)
        first = folder / out.strip()
        new = fx.ledger(self.dir, self.plan, self.guide, {**fx.SCORES, "PLN-0002": ("not-done", "It was not started.")}, fx.T2, "ledger-2.toml")
        issue = fx.issue(self.dir, "issue-7.toml", "unclear", "Nobody said who starts it.", "PLN-0002", self.plan)
        given = [*self.without("ledger-1.toml"), new, issue, first]
        data, _, _ = make(given, made_at=fx.T2)
        lead = lead_of(data, "plans PLN-0002")
        change = next(c for c in data["changes"] if c["item"] == lead["id"])
        self.assertEqual((change["cause"]["kind"], [c["kind"] for c in change["also"]]), ("ledger-row", ["issue"]))
        self.assertEqual(judged(self, data, given), [])


class Concerns(Case):
    def test_a_lead_carries_forward_the_concerns_of_its_item_and_what_it_sits_under(self):
        folder = tmp(self)
        from pathlib import Path
        items = [phasedoc.new_item(i, "item", text, concerns=["hunt:T1059", "reporting"] if i == "PLN-0004" else None,
                                   under=["PLN-0001"] if i == "PLN-0004" else None) for i, text in fx.PLAN_ITEMS]
        data = {"library": "plans", "version": "1.0.0", "case": "C-0001", "made_at": fx.T0, "headline": "Ten planned items.", "built_from": [],
                "revised_from": None, "items": items, "assumptions": [], "gaps": [], "changes": [], "proposed": [], "asked": [],
                "answers": [], "read": [], "unused": [], "suggested_timing": []}
        plan, _ = phasedoc.prepare(data)
        plan_path = Path(folder) / "PLANS_20261201T090000Z.md"
        plan_path.write_text(phasedoc.render(plan), encoding="utf-8")
        guide_path, guide = fx.guide_document(folder, plan)
        led = fx.ledger(folder, plan, guide, fx.SCORES, fx.T1, "ledger-1.toml")
        issue = fx.issue(folder, "issue-1.toml", "missing", "The directory team had not been asked for the list.", "PLN-0004", plan)
        given = [plan_path, guide_path, led, issue]
        out, _, _ = make(given)
        lead = lead_of(out, "plans PLN-0004")
        self.assertEqual(lead["concerns"], ["hunt:T1059", "plans:PLN-0001", "plans:PLN-0004", "reporting"])
        self.assertEqual(lead_of(out, "plans PLN-0003").get("concerns"), ["plans:PLN-0003"])
        proposal = next(i for i in items_of(out, "proposal") if "PLN-0004" in i["detail"])
        self.assertEqual(proposal["concerns"], lead["concerns"])
        self.assertNotIn("concerns", " ".join(i.get("detail", "") for i in out["items"]))
        self.assertEqual(judged(self, out, given), [])


class Superseded(Case):
    def test_a_lead_about_an_item_the_new_plan_does_not_carry_shows_the_reason_beside_it_and_proposes_nothing(self):
        folder = tmp(self)
        from pathlib import Path
        kept = [phasedoc.new_item(i, "item", text, rests_on=[{"input": self.plan["sha256"], "id": i}]) for i, text in fx.PLAN_ITEMS if i != "PLN-0004"]
        data = {"library": "plans", "version": "1.0.0", "case": "C-0001", "made_at": fx.T2, "headline": "Nine planned items.",
                "built_from": [{"name": "PLANS_20261201T090000Z.md", "kind": "phase-document", "sha256": self.plan["sha256"]}],
                "revised_from": None, "supersedes": {"name": "PLANS_20261201T090000Z.md", "sha256": self.plan["sha256"]},
                "not_carried": [{"item": "PLN-0004", "text": dict(fx.PLAN_ITEMS)["PLN-0004"], "why": "no-longer-serves-a-goal"}],
                "items": kept, "assumptions": [], "gaps": [], "changes": [], "proposed": [], "asked": [], "answers": [], "read": [],
                "unused": [], "suggested_timing": []}
        newer, _ = phasedoc.prepare(data)
        newer_path = Path(folder) / "PLANS_20261215T090000Z.md"
        newer_path.write_text(phasedoc.render(newer), encoding="utf-8")
        self.assertEqual(phasedoc.check(newer_path, [str(self.dir / "PLANS_20261201T090000Z.md")], registry=REGISTRY)[0], [])
        given = [*self.paths, newer_path]
        out, _, _ = make(given, made_at=fx.T3)
        lead = lead_of(out, "plans PLN-0004")
        rows = {r["label"]: r for r in lead["beside"]}
        self.assertEqual(rows["Not carried"]["text"], "no-longer-serves-a-goal")
        self.assertEqual(rows["Not carried"]["input"], newer["sha256"])
        self.assertEqual(rows["Planned"]["text"], dict(fx.PLAN_ITEMS)["PLN-0004"])
        self.assertEqual(lead["detail"].split(" ")[0], "addressed_to:plans")
        self.assertEqual([i for i in items_of(out, "proposal") if "PLN-0004" in i["detail"]], [])         # no proposal for a dropped item
        self.assertTrue([i for i in items_of(out, "proposal") if "PLN-0005" in i["detail"]])           # the others still propose
        self.assertEqual(judged(self, out, given), [])


class Short(unittest.TestCase):
    SHIPPED = REPO / "learnlib" / "data" / "phase-examples" / "documents"

    def test_the_ten_item_example_fits_two_screens_and_section_5_holds_no_gap_for_a_person(self):
        for path in sorted(self.SHIPPED.iterdir()):
            text = path.read_text(encoding="utf-8")
            self.assertLessEqual(phasedoc.screens(text), 2, path.name)
            five = text.split("## 5. Gaps")[1].split("## 6.")[0]
            self.assertIn('gap(s) for a person are listed under "Needs a person".', five)
            self.assertNotIn("GAP-why", five)

    def test_every_shown_and_beside_text_is_one_line_and_a_beside_row_is_not_a_table_column(self):
        for path in sorted(self.SHIPPED.iterdir()):
            data = phasedoc.parse(path)[0]
            for item in data["items"]:
                for row in [*item.get("shown", []), *item.get("beside", [])]:
                    self.assertNotIn("\n", row["text"])
            # revision 5: only a proposal has `shown` rows, the two a receiving module reads as data (docs/phase-document.md)
            self.assertEqual({r["label"] for i in data["items"] for r in i.get("shown", [])}, {"Change", "About"})
            self.assertEqual({i["kind"] for i in data["items"] if i.get("shown")}, {"proposal"})

    def test_describe_keeps_the_full_list_of_readers(self):
        self.assertEqual(describe.build()["phase"]["view"]["values"], sorted(REGISTRY.modules))
        self.assertEqual(describe.build()["part17_revision"], 6)


if __name__ == "__main__":
    unittest.main()
