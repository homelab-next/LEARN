"""The rulings of the reconciliation of the library, the checker, the examples and the design (docs/decisions.md, 2026-12-07):
one test for each, from the design text, so that the library and the checker cannot drift apart again."""
import json
import re
import unittest

from learnlib import canon, lint
from .records import lesson, put
from .support import REPO, inproc, tmp, write

DESIGN = (REPO / "docs" / "design.md").read_text(encoding="utf-8")


def improvement(n, subject, rows=(), library="hunt", extra=""):
    body = (f'schema = "improvement/1"\nid = "R-{n}"\nauthor = "A"\nlibrary = "{library}"\nkind = "plan-defect"\n'
            f'subject = "{subject}"\nlessons = "Something."\nsteps = ["s"]\nledger = [1]\nplan_sha256 = "{"ab" * 32}"\n{extra}')
    for lib, change in rows:
        body += f'\n[[proposal]]\nlibrary = "{lib}"\nchange = "{change}"\n'
    return body


def go(*argv):
    code, document, err = inproc(argv)
    assert "Traceback" not in err, err
    return code, document


def clean(test, data):
    problems, notes = lint.check_folder(str(data))
    test.assertEqual((problems, notes), ([], []))


class Rulings(unittest.TestCase):
    def folder(self, *files, date="2026-01-01"):
        root, data = tmp(self), tmp(self)
        paths = [str(write(root, f"f{n}.toml", body)) for n, body in enumerate(files)]
        code, _ = go("intake", *paths, "--date", date, "--data", data)
        self.assertEqual(code, 0)
        return data

    def test_1_the_design_lists_the_fields_of_the_content_hash_exactly(self):
        listed = re.search(r"`content_hash` is the SHA-256 of the canonical JSON of these fields.*?: (`source_id`[^.]*)\.", DESIGN, re.S)
        self.assertIsNotNone(listed)
        self.assertEqual(re.findall(r"`(\w+)`", listed.group(1)), list(lint.LESSON_FIELDS))

    def test_1_and_the_library_hash_recomputes_by_the_checker(self):
        data = self.folder(improvement(1, "S one", [("hunt", "Do a thing.")]))
        record = json.loads((data / "lessons" / "LRN-0001.json").read_text(encoding="utf-8"))
        self.assertEqual(record["content_hash"], canon.sha256({k: record[k] for k in lint.LESSON_FIELDS}))
        clean(self, data)

    def test_2_a_lesson_only_in_superseded_proposals_falls_to_analysed_or_open(self):
        data = self.folder(improvement(1, "Subject one", [("hunt", "Do one.")]),
                           improvement(2, "Subject two", [("hunt", "Do two.")]))
        self.assertEqual(go("propose", "LRN-0001", "--date", "2026-01-02", "--data", data)[0], 0)
        code, found = go("propose", "LRN-0002", "--replaces", "PRP-0001", "--date", "2026-01-03", "--data", data)
        self.assertEqual(code, 0, found)
        states = lint.derive_states(str(data))
        self.assertEqual((states["PRP-0001"], states["LRN-0001"], states["LRN-0002"]), ("superseded", "open", "proposed"))
        _, listed = go("list", "--data", data)
        self.assertEqual({r["id"]: r["state"] for r in listed["data"]["items"]}, states)
        self.assertEqual(go("analyse", "--date", "2026-01-04", "--data", data)[0], 0)
        self.assertEqual(lint.derive_states(str(data))["LRN-0001"], "analysed")
        clean(self, data)

    def test_3_a_missing_item_is_a_problem_in_the_snapshot_named_and_a_note_in_a_later_one(self):
        from .snapshots import doc
        root = tmp(self)
        data = self.folder(improvement(1, "T1 plan", [("hunt", "Change T1.")]))
        first = write(root, "a.json", doc(items=[("T1", "11" * 32)]))
        self.assertEqual(go("propose", "LRN-0001", "--date", "2026-01-02", "--catalogue", str(first), "--data", data)[0], 0)
        later = write(root, "b.json", doc(items=[("T9", "22" * 32)], version="0.2.0"))
        problems, notes = lint.check_folder(str(data), [str(later)])
        self.assertEqual(problems, [])
        self.assertTrue(any("stale" in n for n in notes))
        _, got = go("get", "PRP-0001", "--catalogue", str(later), "--data", data)
        self.assertEqual(got["data"]["staleness"], "stale")
        path = data / "proposals" / "PRP-0001.json"
        edited = json.loads(path.read_text(encoding="utf-8"))
        edited["affected_id"], edited["target_hash"] = "T9", "22" * 32      # a hand edit to an item the snapshot it names lacks
        edited["item_sha256"] = "33" * 32
        path.write_text(json.dumps(edited), encoding="utf-8")
        problems, _ = lint.check_folder(str(data), [str(first)])
        self.assertTrue(any(p.startswith("L41") for p in problems))

    def test_4_a_proposal_stores_the_rows_that_say_why_its_item_is_not_checked(self):
        data = self.folder(improvement(1, "No catalogue here", [("hunt", "Do a thing.")]))
        code, found = go("propose", "LRN-0001", "--date", "2026-01-02", "--data", data)
        record = json.loads((data / "proposals" / "PRP-0001.json").read_text(encoding="utf-8"))
        self.assertEqual(record["defaults"], ["affected item: not checked (no catalogue for hunt)"])
        self.assertEqual((record["gap_notes"], found["data"]["proposals"][0]["defaults"]), ([], record["defaults"]))
        _, got = go("get", "PRP-0001", "--data", data)
        self.assertIn("default: affected item: not checked (no catalogue for hunt)", got["data"]["text"])
        clean(self, data)

    def test_5_a_tab_is_one_space_and_a_stored_tab_is_a_problem(self):
        data = self.folder(improvement(1, "a\\tb", [("hunt", "x\\ty")]))
        record = json.loads((data / "lessons" / "LRN-0001.json").read_text(encoding="utf-8"))
        self.assertEqual(record["subject"], "a b")
        clean(self, data)
        record["subject"] = "a\tb"
        (data / "lessons" / "LRN-0001.json").write_text(json.dumps(record), encoding="utf-8")
        self.assertTrue(any(p.startswith("L35") for p in lint.check_folder(str(data))[0]))

    def test_6_a_cluster_id_is_the_analysis_id_and_a_number_and_a_free_one_is_a_note(self):
        data = self.folder(improvement(1, "S"))
        self.assertEqual(go("analyse", "--date", "2026-01-02", "--data", data)[0], 0)
        path = data / "analysis" / "ANC-0001.json"
        record = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(record["clusters"][0]["cluster_id"], "ANC-0001-01")
        record["clusters"][0]["cluster_id"] = "free text"
        path.write_text(json.dumps(record), encoding="utf-8")
        problems, notes = lint.check_folder(str(data))
        self.assertEqual(problems, [])
        self.assertTrue(any("cluster_id" in n for n in notes))

    def test_7_the_design_says_the_checker_runs_l01_to_l44(self):
        self.assertIn("(L01–L44)", DESIGN)
        self.assertNotIn("L01–L40", DESIGN)

    def test_8_the_library_stores_a_known_phase_and_a_stored_unknown_one_is_a_note(self):
        data = self.folder(improvement(1, "S", extra='phase = "respond"\n'))
        record = json.loads((data / "lessons" / "LRN-0001.json").read_text(encoding="utf-8"))
        self.assertEqual(record["phase"], "other")
        record["phase"] = "respond"
        (data / "lessons" / "LRN-0001.json").write_text(json.dumps(record), encoding="utf-8")
        problems, notes = lint.check_folder(str(data))
        self.assertTrue(any("not a known phase" in n for n in notes))

    def test_9_root_cause_text_is_the_kind_of_the_key_for_root_cause_and_empty_otherwise(self):
        data = self.folder(improvement(1, "S"), improvement(2, "T").replace("plan-defect", "weird-kind"))
        go("analyse", "--date", "2026-01-02", "--data", data)
        go("analyse", "--by", "phase", "--date", "2026-01-03", "--data", data)
        first = json.loads((data / "analysis" / "ANC-0001.json").read_text(encoding="utf-8"))
        second = json.loads((data / "analysis" / "ANC-0002.json").read_text(encoding="utf-8"))
        self.assertEqual([c["root_cause_text"] for c in first["clusters"]], ["other", "plan-defect"])
        self.assertEqual({c["root_cause_text"] for c in second["clusters"]}, {""})
        clean(self, data)

    def test_10_a_replacement_that_unites_lessons_has_the_changes_of_their_rows_joined(self):
        data = self.folder(improvement(1, "T1 plan", [("hunt", "Say one thing.")]),
                           improvement(2, "T1 plan", [("hunt", "Say another thing.")]))
        go("propose", "LRN-0001", "--date", "2026-01-02", "--data", data)
        go("propose", "LRN-0002", "--date", "2026-01-03", "--data", data)
        record = json.loads((data / "proposals" / "PRP-0002.json").read_text(encoding="utf-8"))
        self.assertEqual(record["change"], "Say one thing.; Say another thing.")
        clean(self, data)
        record["change"] = "Something nobody wrote."
        (data / "proposals" / "PRP-0002.json").write_text(json.dumps(record), encoding="utf-8")
        self.assertTrue(any("change is not the text of a row" in n for n in lint.check_folder(str(data))[1]))

    def test_11_a_persons_item_is_kept_as_the_key_of_an_unchecked_proposal(self):
        data = self.folder(improvement(1, "No item named here", [("hunt", "Do a thing.")]))
        self.assertEqual(go("propose", "LRN-0001", "--item", "ZZ9", "--date", "2026-01-02", "--data", data)[0], 0)
        record = json.loads((data / "proposals" / "PRP-0001.json").read_text(encoding="utf-8"))
        self.assertEqual((record["affected_id"], record["affected_checked"]), ("ZZ9", False))
        problems, _ = lint.check_folder(str(data))
        self.assertEqual(problems, [])

    def test_12_a_lesson_with_no_subject_is_its_own_key(self):
        data = self.folder(improvement(1, "", [("hunt", "Do a thing.")]), improvement(2, "", [("hunt", "Do a thing.")]))
        go("propose", "LRN-0001", "--date", "2026-01-02", "--data", data)
        go("propose", "LRN-0002", "--date", "2026-01-02", "--data", data)
        keys = [json.loads((data / "proposals" / f"PRP-000{n}.json").read_text(encoding="utf-8"))["affected_id"] for n in (1, 2)]
        self.assertEqual(keys, ["lrn-0001", "lrn-0002"])
        self.assertEqual(lint.check_folder(str(data))[0], [])

    def test_13_a_token_is_matched_by_its_case_folded_one_line_reading(self):
        data = self.folder(improvement(1, "S", library="HUNT", rows=[("Hunt ", "Do.")]))
        go("analyse", "--by", "library", "--date", "2026-01-02", "--data", data)
        go("propose", "LRN-0001", "--date", "2026-01-02", "--data", data)
        self.assertEqual(lint.check_folder(str(data))[0], [])
        record = json.loads((data / "analysis" / "ANC-0001.json").read_text(encoding="utf-8"))
        self.assertEqual(record["clusters"][0]["key"], "hunt")

    def test_14_a_path_a_record_holds_is_data_a_path_of_the_machine_is_a_leak(self):
        self.assertEqual(lint.check_answer(self.answer("the author wrote /etc/hosts"), str(self.folder(improvement(1, "S")))), [])

    def answer(self, text):
        return {"schema": "library-answer/1", "library": "learn", "version": "0.1.0", "command": "get", "ok": True,
                "private": True, "notes": [], "cut": False, "trust": None, "data": {"text": text}}

    def test_15_the_words_an_error_lists_show_no_decision(self):
        code, found = go("list", "--state", "accepted")
        self.assertEqual(code, 2)
        self.assertIn("accepted-stated", found["error"]["nearest"])
        self.assertEqual(lint.check_answer(found, str(REPO / "learnlib" / "data" / "examples")), [])

    def test_16_a_record_text_cannot_imitate_the_placeholder_of_the_screen(self):
        data = self.folder(improvement(1, "S").replace("Something.", "[withheld: wipe]"))
        _, found = go("get", "LRN-0001", "--data", data)
        self.assertEqual(found["data"]["record"]["lessons"], "[withheld: obscured]")
        self.assertTrue(any(n.startswith("withheld: lessons of LRN-0001") for n in found["notes"]))


if __name__ == "__main__":
    unittest.main()
