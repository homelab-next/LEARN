"""The checker (learnlib/lint.py) against a hand-built clean folder and one-break mutations of it, one per invariant."""
import contextlib
import io
import json
import os
import unittest

from learnlib import lint
from . import lintdata as L
from .support import REPO, tmp

EXAMPLES = REPO / "learnlib" / "data" / "examples"


class Base(unittest.TestCase):
    def setUp(self):
        self.work = tmp(self)
        self.count = 0

    def folder(self, recs):
        self.count += 1
        path = os.path.join(str(self.work), f"f{self.count}")
        L.write(path, recs)
        return path

    def lint(self, recs, cats=()):
        return lint.check_folder(self.folder(recs), cats)

    def snap(self, doc=None):
        self.count += 1
        path = os.path.join(str(self.work), f"s{self.count}.json")
        L.write_snapshot(path, doc)
        return path


def codes(lines):
    return {x.split(" ", 1)[0] for x in lines}


def edit(sub, rid, fn):
    return lambda recs: L.mutated(recs, sub, rid, fn)


def setkey(key, value):
    return lambda r: r.__setitem__(key, value)


def delkey(key):
    return lambda r: r.pop(key)


class Clean(Base):
    def test_the_clean_folder_is_clean(self):
        self.assertEqual(self.lint(L.records()), ([], []))

    def test_the_clean_folder_is_clean_with_its_snapshot(self):
        self.assertEqual(self.lint(L.records(), [self.snap()]), ([], []))

    def test_states_of_the_clean_folder(self):
        path = self.folder(L.records())
        self.assertEqual(lint.derive_states(path), {
            "LRN-0001": "accepted-stated", "LRN-0002": "rejected-stated", "LRN-0003": "proposed",
            "LRN-0004": "rejected-stated", "LRN-0005": "analysed", "LRN-0006": "open",
            "PRP-0001": "accepted-stated", "PRP-0002": "rejected-stated", "PRP-0003": "proposed",
            "PRP-0004": "superseded", "PRP-0005": "rejected-stated"})
        self.assertEqual(lint.derive_standings(path), {"DEC-0001": "counts", "DEC-0002": "counts",
                                                       "DEC-0003": "superseded", "DEC-0004": "counts"})

    def test_a_folder_that_is_not_there_cannot_be_read(self):
        with self.assertRaises(lint.FolderUnreadable):
            lint.check_folder(os.path.join(str(self.work), "nothing"))

    def test_an_empty_folder_is_noted_not_refused(self):
        os.makedirs(os.path.join(str(self.work), "empty"))
        problems, notes = lint.check_folder(os.path.join(str(self.work), "empty"))
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 1)


class Fold(unittest.TestCase):
    def test_the_order_of_steps(self):
        self.assertEqual(lint.fold_line("a\u200bb\tc\u0000d  e"), "ab cd e")
        self.assertEqual(lint.fold_line("\ufb01"), "fi")
        self.assertEqual(lint.fold_line("x" * 1500), "x" * 1000)

    def test_canonical_json_and_its_hash(self):
        self.assertEqual(lint.canonical({"b": 1, "a": "é"}), '{"a":"é","b":1}')
        self.assertEqual(lint.sha({"b": 1, "a": "é"}), L.sha({"a": "é", "b": 1}))
        self.assertEqual(lint.sha("abc"), "6cc43f858fbb763301637b5af970e2a46b46f461f27e5a0f41e009c59b827b25")


# (name, mutation, code, "hard" or "note")
def _cases():
    c = []
    add = lambda name, fn, code, kind="hard": c.append((name, fn, code, kind))
    add("L01 lesson id shape", lambda r: edit("lessons", "LRN-0001", setkey("id", "LRN-1"))(r), "L01")
    add("L02 proposal id shape", edit("proposals", "PRP-0001", setkey("id", "P1")), "L02")
    add("L03 analysis id shape", edit("analysis", "ANC-0001", setkey("id", "ANC-1")), "L03")
    add("L04 decision id shape", edit("decisions", "DEC-0001", setkey("id", "D1")), "L04")
    add("L05 content hash", edit("lessons", "LRN-0001", setkey("subject", "T1003.001 something else")), "L05")
    add("L05 hash set to another", edit("lessons", "LRN-0002", setkey("content_hash", "0" * 64)), "L05")
    add("L06 duplicate content", lambda r: _dup_content(r), "L06")
    for sub, rid in (("lessons", "LRN-0001"), ("proposals", "PRP-0001"), ("analysis", "ANC-0001"),
                     ("decisions", "DEC-0001")):
        for word in ("state", "trust_status", "stale"):
            add(f"L07 {sub} holds {word}", edit(sub, rid, setkey(word, "x")), "L07")
    add("L07 nested computed field", edit("lessons", "LRN-0001", lambda r: r["source_proposals"][0].__setitem__("state", 1)), "L07")
    add("L09 stale decision", edit("proposals", "PRP-0002", setkey("change", "Name someone else.")), "L09", "note")
    add("L11 accept without verification", lambda r: _accept_null(r), "L11")
    add("L11 accept verification unseen", edit("decisions", "DEC-0001", setkey("verification_seen", False)), "L11", "note")
    add("L12 reject without reason", edit("decisions", "DEC-0002", setkey("reason", None)), "L12")
    add("L12 reject blank reason", edit("decisions", "DEC-0002", setkey("reason", " ")), "L12")
    add("L12 accept with a reason", edit("decisions", "DEC-0001", setkey("reason", "why")), "L12")
    add("L12 no by", edit("decisions", "DEC-0001", delkey("by")), "SCHEMA")
    add("L12 blank by", edit("decisions", "DEC-0001", setkey("by", "  ")), "SCHEMA")
    add("L12 no date", edit("decisions", "DEC-0001", delkey("date")), "SCHEMA")
    add("L14 suggested true", edit("analysis", "ANC-0001", setkey("suggested", True)), "L14", "note")
    add("L17 gap note over 1000", edit("lessons", "LRN-0005", lambda r: r["gap_notes"].append("x" * 1001)), "L17")
    add("L17 more than 20 gap notes", edit("lessons", "LRN-0005", lambda r: r.__setitem__("gap_notes", r["gap_notes"] * 8)), "L17")
    add("L18 text not folded", edit("proposals", "PRP-0001", setkey("verification", {"observable": " a  b ", "expected": "c"})), "L18", "note")
    add("L22 bad date shape", edit("lessons", "LRN-0001", setkey("intake_date", "2026-1-2")), "SCHEMA")
    add("L22 impossible date", edit("proposals", "PRP-0001", setkey("created", "2026-02-30")), "SCHEMA")
    add("L22 a time in a date", edit("analysis", "ANC-0001", setkey("generated", "2026-02-10T10:00:00Z")), "SCHEMA")
    add("L22 decision date", edit("decisions", "DEC-0001", setkey("date", "10/03/2026")), "SCHEMA")
    add("L32 default row not the stored value", edit("lessons", "LRN-0002", setkey("priority", "monitor")), "L32")
    add("L32 default row wording", edit("lessons", "LRN-0002", setkey("defaults", ["priority: fix (by default)"])), "L32")
    add("L32 a default row for a known library", edit("lessons", "LRN-0002", lambda r: r["defaults"].append("library: unknown-library (default)")), "L32", "note")
    add("L32 gap note says what is not so", edit("lessons", "LRN-0001", lambda r: r["gap_notes"].append("names no plan: nothing says what it rests on")), "L32", "note")
    add("L32 gap note missing", edit("lessons", "LRN-0005", lambda r: r["gap_notes"].pop(0)), "L32", "note")
    add("L32 odd gap note", edit("lessons", "LRN-0005", lambda r: r["gap_notes"].append("be afraid")), "L32", "note")
    add("L32 unknown phase", edit("lessons", "LRN-0001", setkey("phase", "respond")), "L05", "hard")
    add("L33 proposal names a missing lesson", edit("proposals", "PRP-0003", setkey("lesson_ids", ["LRN-0009"])), "L33")
    add("L33 analysis names a missing lesson", edit("analysis", "ANC-0001", lambda r: r["clusters"][0]["lesson_ids"].append("LRN-0099")), "L33")
    add("L33 count", edit("analysis", "ANC-0001", lambda r: r["clusters"][0].__setitem__("count", 5)), "L33")
    add("L33 lesson in two clusters", edit("analysis", "ANC-0001", lambda r: r["clusters"][3]["lesson_ids"].append("LRN-0002")), "L33")
    add("L33 wrong key for a lesson", edit("analysis", "ANC-0001", lambda r: r["clusters"][0].__setitem__("key", "hunt")), "L33")
    add("L33 clusters out of order", edit("analysis", "ANC-0001", lambda r: r["clusters"].reverse()), "L33")
    add("L33 lesson ids out of order", edit("analysis", "ANC-0001", lambda r: r["clusters"][1]["lesson_ids"].reverse()), "L33")
    add("L33 root cause subject", edit("analysis", "ANC-0002", lambda r: r["clusters"][0]["key"].__setitem__("subject", "other text")), "L33")
    add("L34 decision on a missing proposal", edit("decisions", "DEC-0001", setkey("proposal", "PRP-0099")), "L34")
    add("L35 control character", edit("lessons", "LRN-0001", setkey("author", "A.\x07 Writer")), "L35")
    add("L35 format character", edit("proposals", "PRP-0002", setkey("change", "Name\u200b who approves.")), "L35")
    add("L35 tab", edit("decisions", "DEC-0002", setkey("reason", "a\tb")), "L35")
    add("L17 text over the cap", edit("decisions", "DEC-0002", setkey("reason", "r" * 1001)), "L17")
    add("L37 replaces a missing proposal", edit("proposals", "PRP-0005", setkey("replaces", "PRP-0099")), "L37")
    add("L37 replaces itself", edit("proposals", "PRP-0005", setkey("replaces", "PRP-0005")), "L37")
    add("L37 replaces a cycle", edit("proposals", "PRP-0004", setkey("replaces", "PRP-0005")), "L37")
    add("L41 checked without catalogue", edit("proposals", "PRP-0001", setkey("catalogue", None)), "L41")
    add("L41 checked without item hash", edit("proposals", "PRP-0001", setkey("item_sha256", None)), "L41")
    add("L41 target hash differs", edit("proposals", "PRP-0001", setkey("target_hash", "1" * 64)), "L41")
    add("L41 catalogue of another library", edit("proposals", "PRP-0001", lambda r: r["catalogue"].__setitem__("library", "clear")), "L41")
    add("L41 item not in the snapshot", edit("proposals", "PRP-0001", setkey("affected_id", "T9999")), "L41")
    add("L41 unchecked with an item hash", edit("proposals", "PRP-0002", setkey("item_sha256", "2" * 64)), "L41")
    add("L41 unchecked with a target hash", edit("proposals", "PRP-0002", setkey("target_hash", "2" * 64)), "L41")
    add("L42 unchecked with a catalogue and no reason", edit("proposals", "PRP-0002", setkey("catalogue", {"library": "clear", "version": "1", "content_sha256": "3" * 64})), "L42")
    add("L43 unchecked key is not the subject", edit("proposals", "PRP-0002", setkey("affected_id", "something else")), "L43")
    add("L43 a lesson with no row for the library", edit("proposals", "PRP-0002", setkey("library", "hunt")), "L43")
    add("L43 two live proposals one key", lambda r: _twin(r), "L43")
    add("L43 mixed lessons", edit("proposals", "PRP-0002", lambda r: r["lesson_ids"].append("LRN-0003")), "L43")
    add("severity word", edit("lessons", "LRN-0001", setkey("severity", "urgent")), "SCHEMA")
    add("priority word", edit("proposals", "PRP-0001", setkey("priority", "now")), "SCHEMA")
    add("decision word", edit("decisions", "DEC-0001", setkey("decision", "accepted")), "SCHEMA")
    add("group_by word", edit("analysis", "ANC-0001", setkey("group_by", "colour")), "SCHEMA")
    add("a missing key", edit("lessons", "LRN-0001", delkey("severity")), "SCHEMA")
    add("a wrong schema", edit("lessons", "LRN-0001", setkey("schema", "learn-lesson/2")), "SCHEMA")
    add("an unknown key", edit("lessons", "LRN-0001", setkey("colour", "red")), "NOTE", "note")
    add("a bool is not an int", edit("lessons", "LRN-0001", setkey("ledger", [True])), "SCHEMA")
    add("a ledger line below 1", edit("lessons", "LRN-0001", setkey("ledger", [0])), "SCHEMA")
    add("plan hash not hex", edit("lessons", "LRN-0001", setkey("plan_sha256", "ABC")), "SCHEMA")
    add("a list over the cap", edit("lessons", "LRN-0001", setkey("steps", ["s"] * 101)), "SCHEMA")
    return c


def _dup_content(recs):
    out = L.mutated(recs, "lessons", "LRN-0001", lambda r: None)
    twin = dict(out["lessons"]["LRN-0001"], id="LRN-0007")
    out["lessons"]["LRN-0007"] = twin
    return out


def _accept_null(recs):
    out = L.mutated(recs, "proposals", "PRP-0003", lambda r: None)
    out["decisions"]["DEC-0009"] = L.decision(9, out["proposals"]["PRP-0003"], "accept")
    return out


def _twin(recs):
    out = L.mutated(recs, "proposals", "PRP-0003", lambda r: None)
    out["proposals"]["PRP-0006"] = dict(out["proposals"]["PRP-0003"], id="PRP-0006")
    return out


class OneBreak(Base):
    def test_every_invariant_fires_on_its_wrong_folder(self):
        for name, fn, code, kind in _cases():
            with self.subTest(name):
                problems, notes = self.lint(fn(L.records()), [self.snap()])
                got = problems if kind == "hard" else notes
                self.assertIn(code, codes(got), (problems, notes))
                if kind == "note":
                    self.assertEqual(problems, [], problems)

    def test_a_break_is_reported_once(self):
        problems, _ = self.lint(L.mutated(L.records(), "lessons", "LRN-0001", setkey("severity", "urgent")))
        self.assertEqual(len(problems), 1)

    def test_an_item_named_by_neither_text_is_a_note_without_a_snapshot(self):
        problems, notes = self.lint(L.mutated(L.records(), "proposals", "PRP-0001", setkey("affected_id", "T9999")))
        self.assertEqual(problems, [])
        self.assertIn("L41", codes(notes))

    def test_two_files_with_one_id(self):
        path = self.folder(L.records())
        with open(os.path.join(path, "lessons", "LRN-0001.json"), "rb") as fh:
            data = fh.read()
        with open(os.path.join(path, "lessons", "LRN-0001.json.bak"), "wb") as fh:
            fh.write(data)
        problems, notes = lint.check_folder(path)
        self.assertEqual(problems, [])
        self.assertTrue(notes)
        # a second file under another name for the same id: the name must match the id
        recs = L.records()
        path = self.folder(recs)
        os.rename(os.path.join(path, "lessons", "LRN-0006.json"), os.path.join(path, "lessons", "LRN-0007.json"))
        problems, _ = lint.check_folder(path)
        self.assertIn("L01", codes(problems))
        with open(os.path.join(path, "lessons", "LRN-0006.json"), "wb") as fh:
            fh.write(data)
        problems, _ = lint.check_folder(path)
        self.assertTrue(any("two files" in p for p in problems) or "L01" in codes(problems))

    def test_duplicate_id_wording(self):
        path = self.folder(L.records())
        with open(os.path.join(path, "proposals", "PRP-0003.json"), "rb") as fh:
            text = fh.read()
        # the same record under another number's name, id inside left as PRP-0003: found as a mismatch and a duplicate
        with open(os.path.join(path, "proposals", "PRP-0008.json"), "wb") as fh:
            fh.write(text)
        problems, _ = lint.check_folder(path)
        self.assertTrue(any("L02" in p and "id does not match" in p for p in problems))
        self.assertTrue(any("duplicate id: PRP-0003 appears in two files" in p for p in problems))

    def test_an_unreadable_file_is_a_problem_and_the_rest_is_read(self):
        path = self.folder(L.records())
        with open(os.path.join(path, "lessons", "LRN-0008.json"), "w") as fh:
            fh.write("{not json")
        with open(os.path.join(path, "lessons", "LRN-0009.json"), "w") as fh:
            fh.write("[1]")
        with open(os.path.join(path, "lessons", "LRN-0010.json"), "w") as fh:
            fh.write('{"a": 1, "a": 2}')
        with open(os.path.join(path, "lessons", "LRN-0011.json"), "w") as fh:
            fh.write('{"a": 1.5}')
        with open(os.path.join(path, "lessons", "LRN-0012.json"), "w") as fh:
            fh.write('{"a": NaN}')
        problems, _ = lint.check_folder(path)
        self.assertEqual(sum(p.startswith("FILE") for p in problems), 5)

    def test_a_symbolic_link_is_not_followed(self):
        path = self.folder(L.records())
        os.symlink(os.path.join(path, "lessons", "LRN-0001.json"), os.path.join(path, "lessons", "LRN-0020.json"))
        problems, _ = lint.check_folder(path)
        self.assertTrue(any(p.startswith("FILE") and "regular" in p for p in problems))

    def test_a_stray_file_is_a_note(self):
        path = self.folder(L.records())
        with open(os.path.join(path, "lessons", "readme.txt"), "w") as fh:
            fh.write("x")
        problems, notes = lint.check_folder(path)
        self.assertEqual((problems, len(notes)), ([], 1))


class Catalogues(Base):
    def test_an_item_the_snapshot_never_held_is_a_problem(self):
        doc = L.snapshot()
        doc["items"] = doc["items"][1:]
        problems, _ = self.lint(L.records(), [self.snap(doc)])
        self.assertIn("L41", codes(problems))

    def test_an_item_hash_that_differs_in_the_same_snapshot_is_a_problem(self):
        problems, _ = self.lint(L.records(), [self.snap(L.snapshot("9" * 64))])
        self.assertIn("L41", codes(problems))

    def test_a_later_snapshot_makes_it_stale_a_note(self):
        doc = L.snapshot("9" * 64)
        doc["content_sha256"] = "8" * 64
        problems, notes = self.lint(L.records(), [self.snap(doc)])
        self.assertEqual(problems, [])
        self.assertTrue(any("stale: the target content has changed" in n for n in notes))
        doc["items"] = doc["items"][1:]
        _, notes = self.lint(L.records(), [self.snap(doc)])
        self.assertTrue(any("no longer in the hunt catalogue" in n for n in notes))

    def test_a_snapshot_that_is_not_one_is_noted_and_counts_as_none(self):
        path = os.path.join(str(self.work), "bad.json")
        with open(path, "w") as fh:
            fh.write('{"schema": "other/1"}')
        problems, notes = self.lint(L.records(), [path, os.path.join(str(self.work), "missing.json")])
        self.assertEqual(problems, [])
        self.assertEqual(len(notes), 2)


class Main(Base):
    def run_main(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            code = lint.main(list(argv))
        return code, out.getvalue()

    def test_exit_codes(self):
        clean = self.folder(L.records())
        self.assertEqual(self.run_main("--data", clean)[0], 0)
        broken = self.folder(L.mutated(L.records(), "lessons", "LRN-0001", setkey("subject", "x")))
        self.assertEqual(self.run_main("--data", broken)[0], 1)
        noted = self.folder(L.mutated(L.records(), "lessons", "LRN-0001", setkey("colour", "red")))
        self.assertEqual(self.run_main("--data", noted)[0], 3)
        self.assertEqual(self.run_main("--data", os.path.join(str(self.work), "nothing"))[0], 2)
        self.assertEqual(self.run_main("--bogus")[0], 2)

    def test_json_output_and_catalogue_option(self):
        clean = self.folder(L.records())
        code, out = self.run_main("--data", clean, "--catalogue", self.snap(), "--json")
        self.assertEqual((code, json.loads(out)), (0, {"ok": True, "problems": [], "notes": []}))

    def test_no_path_in_the_output(self):
        broken = self.folder(L.mutated(L.records(), "lessons", "LRN-0001", setkey("subject", "x")))
        _, out = self.run_main("--data", broken)
        self.assertNotIn(str(self.work), out)

    def test_as_a_module(self):
        import subprocess
        import sys
        clean = self.folder(L.records())
        env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(REPO)}
        done = subprocess.run([sys.executable, "-B", "-m", "learnlib.lint", "--data", clean], env=env, cwd=str(self.work),
                              capture_output=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)


class States(Base):
    def test_the_table(self):
        recs = L.records()
        # a stale decision does not count: the proposal goes back to proposed
        out = L.mutated(recs, "proposals", "PRP-0001", setkey("change", "Add another step."))
        s = lint.derive_states(self.folder(out))
        self.assertEqual((s["PRP-0001"], s["LRN-0001"]), ("proposed", "proposed"))
        self.assertEqual(lint.derive_standings(self.folder(out))["DEC-0001"], "stale")

    def test_the_later_decision_wins_and_a_tie_goes_to_the_higher_number(self):
        recs = L.records()
        p = recs["proposals"]["PRP-0003"]
        recs["decisions"]["DEC-0005"] = L.decision(5, p, "reject", reason="no", date="2026-04-01")
        recs["decisions"]["DEC-0006"] = L.decision(6, p, "accept", date="2026-04-01")
        recs["decisions"]["DEC-0007"] = L.decision(7, p, "reject", reason="earlier", date="2026-03-01")
        path = self.folder(recs)
        self.assertEqual(lint.derive_states(path)["PRP-0003"], "accepted-stated")
        self.assertEqual(lint.derive_standings(path)["DEC-0005"], "outweighed")
        recs["decisions"]["DEC-0008"] = L.decision(8, p, "reject", reason="later", date="2026-05-01")
        self.assertEqual(lint.derive_states(self.folder(recs))["PRP-0003"], "rejected-stated")

    def test_the_weakest_of_several_proposals(self):
        recs = L.records()
        # LRN-0001 also in an undecided live proposal: it stays proposed
        extra = L.proposal(6, ["LRN-0001"], "hunt", "Add a step that looks at behaviour.", "other-key")
        recs["proposals"]["PRP-0006"] = extra
        self.assertEqual(lint.derive_states(self.folder(recs))["LRN-0001"], "proposed")
        recs["decisions"]["DEC-0006"] = L.decision(6, extra, "reject", reason="no")
        self.assertEqual(lint.derive_states(self.folder(recs))["LRN-0001"], "rejected-stated")

    def test_a_hand_added_field_changes_nothing(self):
        recs = L.records()
        recs["lessons"]["LRN-0006"]["state"] = "accepted-stated"
        recs["proposals"]["PRP-0003"]["state"] = "accepted-stated"
        s = lint.derive_states(self.folder(recs))
        self.assertEqual((s["LRN-0006"], s["PRP-0003"]), ("open", "proposed"))
        problems, _ = self.lint(recs)
        self.assertIn("L07", codes(problems))

    def test_a_decision_on_a_superseded_proposal_counts_for_nothing(self):
        s = lint.derive_states(self.folder(L.records()))
        self.assertEqual(s["PRP-0004"], "superseded")
        self.assertEqual(s["LRN-0004"], "rejected-stated")

    def test_orphan_and_unrecognised_standings(self):
        recs = L.records()
        recs["decisions"]["DEC-0005"] = dict(recs["decisions"]["DEC-0001"], id="DEC-0005", proposal="PRP-0099")
        recs["decisions"]["DEC-0006"] = dict(recs["decisions"]["DEC-0001"], id="DEC-0006", decision="accepted")
        st = lint.derive_standings(self.folder(recs))
        self.assertEqual((st["DEC-0005"], st["DEC-0006"]), ("orphan", "unrecognised"))


class Answer(Base):
    def ok(self, **data):
        return {"schema": "library-answer/1", "library": "learn", "version": "0.1.0", "command": "get", "ok": True,
                "private": True, "trust": None, "data": data, "notes": [], "cut": False}

    def check(self, doc, cats=()):
        return lint.check_answer(doc, self.folder(L.records()), cats)

    def test_a_good_answer(self):
        doc = self.ok(id="LRN-0003", state="proposed", title="x")
        self.assertEqual(self.check(doc), [])
        self.assertEqual(self.check(json.dumps(doc)), [])

    def test_envelope_keys(self):
        for key in ("schema", "library", "version", "command", "ok", "private", "notes", "cut"):
            doc = self.ok()
            del doc[key]
            self.assertTrue(any(p.startswith("L28") for p in self.check(doc)), key)
        doc = self.ok()
        doc["ok"] = "yes"
        self.assertTrue(self.check(doc))
        self.assertTrue(self.check([1]))
        self.assertTrue(self.check("{"))

    def test_an_error_answer(self):
        doc = {"schema": "library-answer/1", "library": "learn", "version": "0.1.0", "command": "get", "ok": False,
               "private": False, "trust": None, "notes": [], "cut": False,
               "error": {"code": "unknown-id", "message": "no such id", "problems": [], "nearest": []}}
        self.assertEqual(self.check(doc), [])
        doc["error"]["code"] = "oops"
        self.assertTrue(any(p.startswith("L29") for p in self.check(doc)))
        del doc["error"]
        self.assertTrue(any(p.startswith("L29") for p in self.check(doc)))
        doc["error"] = {"code": "rejected", "message": "m"}
        doc["data"] = {}
        self.assertTrue(any("holds `data`" in p for p in self.check(doc)))

    def test_a_state_shown_equals_the_derived_state(self):
        bad = self.ok(id="LRN-0003", state="accepted-stated")
        bad["notes"] = [lint.STATED_NOTE]
        self.assertTrue(any(p.startswith("L08") for p in self.check(bad)))
        bad = self.ok(items=[{"id": "LRN-0006", "state": "proposed"}, {"id": "PRP-0004", "state": "proposed"}])
        self.assertEqual(sum(p.startswith("L08") for p in self.check(bad)), 2)
        good = self.ok(items=[{"id": "LRN-0006", "state": "open"}, {"id": "PRP-0004", "state": "superseded"}])
        self.assertEqual(self.check(good), [])

    def test_the_reserved_words(self):
        self.assertTrue(any(p.startswith("L10") for p in self.check(self.ok(id="LRN-0001", state="accepted"))))

    def test_a_stated_decision_is_never_shown_without_the_word(self):
        doc = self.ok(id="LRN-0001", state="accepted-stated")
        self.assertTrue(any(p.startswith("L10") for p in self.check(doc)))
        doc["notes"] = [lint.STATED_NOTE]
        self.assertEqual(self.check(doc), [])
        shown = self.ok(decision={"id": "DEC-0001", "proposal": "PRP-0001", "decision": "accept",
                                  "proposal_sha256": L.sha(L.records()["proposals"]["PRP-0001"])})
        self.assertTrue(any(p.startswith("L10") for p in self.check(shown)))

    def test_a_stale_decision_needs_its_note(self):
        d = {"id": "DEC-0001", "proposal": "PRP-0001", "decision": "accept", "proposal_sha256": "0" * 64}
        doc = self.ok(decision=d)
        self.assertTrue(any(p.startswith("L09") for p in self.check(doc)))
        doc["notes"] = [lint.STALE_DECISION_NOTE]
        self.assertEqual(self.check(doc), [])

    def test_trust_words(self):
        self.assertTrue(any(p.startswith("L13") for p in self.check(self.ok(trust_status="tested"))))
        doc = self.ok()
        doc["trust"] = {"status": "reviewed"}
        self.assertTrue(any(p.startswith("L13") for p in self.check(doc)))
        self.assertEqual(self.check(self.ok(trust_status="drafted")), [])
        self.assertTrue(any(p.startswith("L13") for p in self.check(self.ok(trust_status="shiny"))))

    def test_nothing_names_a_path_host_user_or_time(self):
        for text in ("/home/ann/data", "see ~/x", "C:\\Users\\a", "2026-03-01T10:20:30Z", "at 10:20:30", "/srv/xyz"):
            self.assertTrue(any(p.startswith("L36") for p in self.check(self.ok(text=text))), text)
        folder = self.folder(L.records())
        self.assertTrue(any(p.startswith("L36") for p in lint.check_answer(self.ok(text=f"in {folder}"), folder)))
        import getpass
        import socket
        for who in (getpass.getuser(), socket.gethostname()):
            if len(who) >= 4:
                self.assertTrue(any(p.startswith("L36") for p in self.check(self.ok(text=f"run by {who}"))), who)
        self.assertEqual(self.check(self.ok(text="a date 2026-03-01 is data")), [])

    def test_a_cut_is_counted(self):
        doc = self.ok(items=[])
        doc["cut"] = True
        self.assertTrue(any(p.startswith("L30") for p in self.check(doc)))
        doc["data"]["more"] = 3
        self.assertEqual(self.check(doc), [])
        doc["cut"] = False
        self.assertTrue(any(p.startswith("L38") for p in self.check(doc)))
        doc = self.ok(items=[])
        doc["notes"] = ["cut: 2 files not processed"]
        self.assertTrue(any(p.startswith("L38") for p in self.check(doc)))

    def test_a_checked_proposal_is_never_shown_fresh(self):
        doc = self.ok(id="PRP-0001", affected_checked=True)
        self.assertTrue(any(p.startswith("L44") for p in self.check(doc)))
        doc["notes"] = ["stale: not known, no catalogue was given"]
        self.assertEqual(self.check(doc), [])
        doc["data"]["stale"] = False
        self.assertTrue(any(p.startswith("L44") for p in self.check(doc)))

    def test_hidden_characters_tracebacks_and_withheld_text(self):
        self.assertTrue(any(p.startswith("L35") for p in self.check(self.ok(text="a\u200bb"))))
        self.assertTrue(any(p.startswith("L20") for p in self.check(self.ok(text="Traceback (most recent call last)"))))
        doc = self.ok(text="[withheld: wipe]")
        self.assertTrue(any(p.startswith("L19") for p in self.check(doc)))
        doc["notes"] = ["withheld: lessons of LRN-0001 (wipe)"]
        self.assertEqual(self.check(doc), [])
        self.assertTrue(any(p.startswith("L19") for p in self.check(self.ok(text="[withheld: rude]"))))


class Examples(Base):
    """The shipped invented examples. They do not lint clean; each disagreement with the design is pinned here and
    reported in docs/notes.md (the design is judged right in each)."""

    def test_the_examples_disagree_with_the_design_exactly_here(self):
        problems, notes = lint.check_folder(str(EXAMPLES))
        got = sorted({(p.split()[0], p.split()[1].rstrip(":")) for p in problems})
        want = [("L05", f"lessons/LRN-000{n}.json") for n in range(1, 8)]
        want += [("L43", f"proposals/PRP-000{n}.json") for n in (2, 3, 4, 5)]
        self.assertEqual(got, sorted(want))
        self.assertEqual(codes(notes) - {"L09", "L32", "L41", "NOTE"}, set())

    def test_the_states_of_the_examples(self):
        s = lint.derive_states(str(EXAMPLES))
        self.assertEqual({k: v for k, v in s.items() if k.startswith("LRN")}, {
            "LRN-0001": "open", "LRN-0002": "analysed", "LRN-0003": "proposed", "LRN-0004": "accepted-stated",
            "LRN-0005": "rejected-stated", "LRN-0006": "proposed", "LRN-0007": "proposed"})
        self.assertEqual(s["PRP-0004"], "superseded")
        self.assertEqual(lint.derive_standings(str(EXAMPLES))["DEC-0005"], "stale")


if __name__ == "__main__":
    unittest.main()
