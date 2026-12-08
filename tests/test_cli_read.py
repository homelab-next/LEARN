"""The answers (design 6): get, list, gaps, catalogue, describe, over a data folder; errors; damaged folders; hostile text."""
import json
import os
import unittest

from learnlib import canon
from .records import analysis, decision, lesson, proposal, put
from .support import EXAMPLES, run, run_json, stale_examples, tmp, write


def data(test, *records):
    return put(tmp(test), *records)


class Get(unittest.TestCase):
    def test_a_lesson_is_served_with_its_state_and_status_line_first(self):
        code, found, _ = run_json(["get", "LRN-0003"])
        self.assertEqual(code, 0)
        self.assertEqual((found["schema"], found["command"], found["ok"], found["cut"], found["private"]),
                         ("library-answer/1", "get", True, False, False))
        self.assertEqual(found["trust"], {"status": "drafted", "scope": None, "line": "status: drafted; state: proposed"})
        d = found["data"]
        self.assertEqual((d["id"], d["kind"], d["state"], d["section"], d["missing"]), ("LRN-0003", "lesson", "proposed", None, []))
        self.assertIn("Summary\n  library: harden", d["text"])
        self.assertEqual(d["related"], [{"id": "PRP-0001", "kind": "proposal", "word": "proposed"}])
        self.assertRegex(d["sha256"], r"[0-9a-f]{64}")
        self.assertEqual(d["record"]["library"], "harden")
        self.assertNotIn("state", d["record"])

    def test_the_text_form_starts_with_the_status_line(self):
        code, out, _ = run(["get", "LRN-0003"])
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("status: drafted; state: proposed\n"), out)

    def test_each_kind_has_its_sections(self):
        for ident, sections in (("LRN-0001", ["summary", "lesson", "lacked", "evidence", "gaps", "proposed"]),
                                ("PRP-0002", ["summary", "change", "verification", "lessons", "affected", "gaps"]),
                                ("ANC-0001", ["summary", "clusters"]), ("DEC-0002", ["summary", "reason"])):
            with self.subTest(ident):
                _, found, _ = run_json(["get", ident])
                self.assertEqual(found["data"]["sections"], sections)

    def test_one_section_and_a_section_with_nothing_under_it(self):
        _, found, _ = run_json(["get", "LRN-0001", "--section", "lacked"])
        self.assertEqual((found["data"]["section"], found["data"]["missing"]), ("lacked", []))
        self.assertIn("looks at what the process does", found["data"]["text"])
        _, found, _ = run_json(["get", "LRN-0003", "--section", "lacked"])
        self.assertEqual((found["data"]["text"], found["data"]["missing"]), ("", ["lacked"]))

    def test_an_unknown_section_is_exit_2_with_the_sections(self):
        code, found, _ = run_json(["get", "LRN-0001", "--section", "nope"])
        self.assertEqual(code, 2)
        self.assertEqual(found["error"]["code"], "unknown-section")
        self.assertEqual(found["error"]["nearest"][0], "summary")
        self.assertIs(found["ok"], False)
        self.assertNotIn("data", found)

    def test_an_unknown_id_is_exit_2_with_the_nearest_ids(self):
        code, found, err = run_json(["get", "LRN-0009"])
        self.assertEqual(code, 2)
        self.assertEqual((found["ok"], found["error"]["code"]), (False, "unknown-id"))
        self.assertEqual(found["error"]["nearest"], ["LRN-0007", "LRN-0006", "LRN-0005"])
        self.assertIn("LRN-0007", found["error"]["message"])

    def test_another_spelling_is_refused_with_the_nearest_never_substituted(self):
        code, found, _ = run_json(["get", "lrn-0003"])
        self.assertEqual((code, found["error"]["code"], found["error"]["nearest"][0]), (2, "unknown-id", "LRN-0003"))
        code, found, _ = run_json(["get", "PRP-0099"])
        self.assertEqual(found["error"]["nearest"], ["PRP-0006", "PRP-0005", "PRP-0004"])
        code, found, _ = run_json(["get", "hello"])
        self.assertEqual(code, 2)

    def test_an_id_that_is_not_a_plain_token_is_bad_input(self):
        for given in ("LRN 0001", "../x", "a" * 101, "x\ny"):
            code, found, _ = run_json(["get", given])
            self.assertEqual((code, found["error"]["code"]), (2, "bad-input"), given)
            self.assertNotIn(given, json.dumps(found))

    def test_a_decision_states_that_it_is_a_claim_in_a_file(self):
        said = "stated: this decision is a claim written in a file, not an authenticated record"
        for ident in ("LRN-0004", "LRN-0005", "PRP-0002", "PRP-0003", "DEC-0001", "DEC-0003"):
            with self.subTest(ident):
                code, found, _ = run_json(["get", ident])
                self.assertEqual(code, 0)
                self.assertIn(said, found["notes"])
        _, found, _ = run_json(["get", "LRN-0003"])
        self.assertNotIn(said, found["notes"])

    def test_a_stale_decision_is_served_with_a_note_and_exit_3(self):
        said = "stale: the decision was written against a different version of the proposal"
        root = stale_examples(self)
        for ident in ("DEC-0005", "PRP-0006", "LRN-0007"):
            with self.subTest(ident):
                code, found, _ = run_json(["get", ident, "--data", root])
                self.assertEqual(code, 3)
                self.assertIs(found["ok"], True)
                self.assertIn(said, found["notes"])
        _, found, _ = run_json(["get", "DEC-0005", "--data", root])
        self.assertEqual(found["data"]["standing"], "stale")

    def test_a_superseded_proposal_and_a_decision_on_it(self):
        _, found, _ = run_json(["get", "PRP-0004"])
        self.assertEqual(found["data"]["state"], "superseded")
        self.assertTrue(any(n.startswith("superseded: PRP-0005") for n in found["notes"]))
        _, found, _ = run_json(["get", "DEC-0004"])
        self.assertEqual(found["data"]["standing"], "superseded")
        _, found, _ = run_json(["get", "LRN-0006"])
        self.assertEqual(found["data"]["state"], "proposed")

    def test_a_checked_proposal_says_its_staleness_is_not_known(self):
        _, found, _ = run_json(["get", "PRP-0001"])
        self.assertEqual(found["data"]["staleness"], "not-known")
        self.assertTrue(any(n.startswith("staleness not known") for n in found["notes"]))
        _, found, _ = run_json(["get", "PRP-0002"])
        self.assertEqual(found["data"]["staleness"], "not-applicable")
        self.assertFalse(any("staleness" in n for n in found["notes"]))

    def test_trust_words_are_only_the_four(self):
        for ident in ("LRN-0001", "LRN-0003", "PRP-0001", "ANC-0001", "DEC-0001"):
            _, found, _ = run_json(["get", ident])
            self.assertIn(found["trust"]["status"], ("skeleton", "drafted", "reviewed", "tested"))
        _, found, _ = run_json(["get", "LRN-0001", "--data", data(self, lesson(1))])
        self.assertEqual(found["trust"]["status"], "skeleton")

    def test_a_state_key_in_a_record_is_reported_and_ignored(self):
        root = data(self, lesson(1, state="accepted-stated", trust_status="tested"))
        code, found, _ = run_json(["get", "LRN-0001", "--data", root])
        self.assertEqual(code, 3)
        self.assertEqual(found["data"]["state"], "open")
        self.assertEqual(found["trust"]["status"], "skeleton")
        self.assertIn("2 unknown keys in LRN-0001 ignored: state, trust_status", found["notes"])
        self.assertTrue(found["private"])


class Lists(unittest.TestCase):
    def ids(self, *argv):
        code, found, _ = run_json(["list", *argv])
        return code, [row["id"] for row in found["data"]["items"]], found

    def test_lessons_and_proposals_in_order(self):
        code, ids, found = self.ids()
        self.assertEqual(code, 0)
        self.assertEqual(ids, [f"LRN-000{n}" for n in range(1, 8)] + [f"PRP-000{n}" for n in range(1, 7)])
        self.assertEqual((found["data"]["total"], found["data"]["more"], found["cut"], found["trust"]), (13, 0, False, None))
        row = found["data"]["items"][0]
        self.assertEqual(row, {"id": "LRN-0001", "kind": "lesson", "title": row["title"], "status": "drafted",
                               "state": "analysed", "library": "hunt", "phase": "hunt"})

    def test_the_filters(self):
        self.assertEqual(self.ids("--state", "open")[1], [])
        self.assertEqual(self.ids("--state", "analysed")[1], ["LRN-0001", "LRN-0002"])
        self.assertEqual(self.ids("--state", "superseded")[1], ["PRP-0004"])
        self.assertEqual(self.ids("--state", "accepted-stated")[1], ["LRN-0004", "PRP-0002"])
        self.assertEqual(self.ids("--library", "clear")[1], ["LRN-0002", "LRN-0006", "PRP-0004", "PRP-0005"])
        self.assertEqual(self.ids("--phase", "other")[1], ["LRN-0002", "LRN-0006"])
        self.assertEqual(self.ids("--library", "hunt", "--state", "proposed")[1], ["LRN-0007", "PRP-0006"])
        self.assertEqual(self.ids("--library", "HUNT", "--phase", "assess")[1], [])

    def test_a_state_that_is_not_a_state_is_exit_2_naming_the_states(self):
        code, found, _ = run_json(["list", "--state", "accepted"])
        self.assertEqual((code, found["error"]["code"]), (2, "bad-input"))
        self.assertIn("accepted-stated", found["error"]["nearest"])
        self.assertNotIn("accepted", [w for w in found["error"]["nearest"]])

    def test_a_query_finds_by_words_and_says_which_matched(self):
        code, ids, found = self.ids("--query", "Reword isolation")
        self.assertEqual(ids, ["PRP-0004", "PRP-0005"])
        self.assertEqual(found["data"]["items"][0]["matched"], ["isolation", "reword"])
        self.assertEqual(self.ids("--query", "nonexistent-word")[1], [])
        self.assertEqual(self.ids("--query", "lrn-0003")[1], ["LRN-0003"])

    def test_a_limit_cuts_and_counts(self):
        code, ids, found = self.ids("--limit", "5")
        self.assertEqual((len(ids), found["data"]["total"], found["data"]["more"], found["cut"]), (5, 13, 8, True))

    def test_a_bad_limit_or_filter_is_exit_2(self):
        for argv in (["--limit", "0"], ["--limit", "x"], ["--limit", "201"], ["--phase", "a b"], ["--query", "  "]):
            code, found, _ = run_json(["list", *argv])
            self.assertEqual((code, found["error"]["code"]), (2, "bad-input"), argv)

    def test_the_text_form_is_a_line_for_each(self):
        code, out, _ = run(["list", "--state", "analysed"])
        self.assertEqual(out.splitlines()[0], "status: none")
        self.assertIn("LRN-0001  lesson  analysed  drafted  ", out)
        self.assertTrue(out.endswith("total: 2\n"))


class Gaps(unittest.TestCase):
    def test_libraries_with_no_lessons_and_lessons_with_no_proposal(self):
        code, found, _ = run_json(["gaps"])
        self.assertEqual(code, 0)
        d = found["data"]
        self.assertEqual(d["types"], {"library-no-lessons": 11, "lesson-no-proposal": 2})
        self.assertEqual([r["id"] for r in d["items"] if r["type"] == "lesson-no-proposal"], ["LRN-0001", "LRN-0002"])
        self.assertNotIn("hunt", [r["id"] for r in d["items"]])
        self.assertEqual((d["total"], d["more"]), (13, 0))

    def test_a_limit_is_counted(self):
        _, found, _ = run_json(["gaps", "--limit", "3"])
        self.assertEqual((len(found["data"]["items"]), found["data"]["more"], found["cut"]), (3, 10, True))

    def test_an_empty_folder_has_every_library_as_a_gap(self):
        _, found, _ = run_json(["gaps", "--data", tmp(self)])
        self.assertEqual(found["data"]["types"], {"library-no-lessons": 15})


class Catalogue(unittest.TestCase):
    def test_one_item_for_each_record_with_the_keys_of_the_contract(self):
        code, found, _ = run_json(["catalogue"])
        self.assertEqual(code, 0)
        self.assertEqual((found["schema"], found["library"], found["vocab"]), ("library-catalogue/1", "learn", {}))
        self.assertEqual(len(found["items"]), 18)
        ids = [i["id"] for i in found["items"]]
        self.assertEqual(len(ids), len(set(ids)))
        for item in found["items"]:
            for key in ("id", "kind", "title", "sections", "status", "sha256"):
                self.assertIn(key, item)
            self.assertEqual(item["action_effect"], "read-only")
        self.assertEqual({i["kind"] for i in found["items"]}, {"lesson", "proposal", "analysis", "decision"})
        body = {k: v for k, v in found.items() if k not in ("content_sha256", "taken")}
        self.assertEqual(canon.sha256(body), found["content_sha256"])

    def test_the_hash_of_an_item_follows_its_state(self):
        a = {i["id"]: i for i in run_json(["catalogue"])[1]["items"]}
        root = tmp(self)
        for kind in ("lessons", "proposals", "analysis", "decisions"):
            os.makedirs(root / kind)
            for name in os.listdir(EXAMPLES / kind):
                (root / kind / name).write_bytes((EXAMPLES / kind / name).read_bytes())
        os.remove(root / "decisions" / "DEC-0001.json")
        b = {i["id"]: i for i in run_json(["catalogue", "--data", root])[1]["items"]}
        self.assertNotEqual(a["LRN-0004"]["sha256"], b["LRN-0004"]["sha256"])
        self.assertEqual(a["LRN-0001"]["sha256"], b["LRN-0001"]["sha256"])

    def test_a_damaged_folder_is_printed_whole_without_the_rejected_part_and_exit_3(self):
        root = data(self, lesson(1))
        write(root, "lessons/LRN-0002.json", "{")
        code, out, err = run(["catalogue", "--json", "--data", root])
        found = json.loads(out)
        self.assertEqual(code, 3)
        self.assertEqual([i["id"] for i in found["items"]], ["LRN-0001"])
        self.assertIn("left out: lessons/LRN-0002.json: not JSON", err)
        self.assertNotIn(str(root), err)
        self.assertNotIn("Traceback", err)


class Describe(unittest.TestCase):
    def test_it_reads_no_data_folder(self):
        code, found, _ = run_json(["describe", "--data", "/nonexistent-folder-for-the-test"])
        self.assertEqual(code, 0)
        self.assertEqual(found["schema"], "library-describe/1")
        self.assertEqual(run_json(["describe"])[1], found)

    def test_what_it_says(self):
        _, found, _ = run_json(["describe"])
        self.assertEqual((found["library"], found["contract"]), ("learn", 1))
        self.assertEqual([c["name"] for c in found["commands"]], ["describe", "catalogue", "get", "list", "gaps", "check", "scenarios", "intake", "analyse", "propose", "accept", "reject"])
        self.assertEqual([t["name"] for t in found["tools"]], ["learn_describe", "learn_find", "learn_gaps", "learn_get", "learn_list", "learn_phase"])
        self.assertEqual([w["word"] for w in found["vocab"]["status"]], ["skeleton", "drafted", "reviewed", "tested"])
        self.assertEqual(found["vocab"]["action_effect"], ["read-only", "changes"])
        self.assertEqual(found["vocab"]["gates"], ["none", "approve", "two-person"])
        self.assertEqual(sorted(found["exit"]), ["0", "1", "2", "3"])
        for name in ("library-answer/1", "library-describe/1", "library-catalogue/1", "learn-lesson/1", "learn-analysis/1",
                     "learn-proposal/1", "learn-decision/1"):
            self.assertIn(name, found["schemas"])
        self.assertEqual(found["private_inputs"], ["--data", "--context", "FAMILY_PRIVATE_DIR"])

    def test_the_text_form_names_the_commands(self):
        code, out, _ = run(["describe"])
        self.assertEqual(code, 0)
        self.assertIn("get LRN-0004", out)


class Damaged(unittest.TestCase):
    def test_a_damaged_folder_is_served_with_counted_notes_and_exit_3(self):
        root = data(self, lesson(1), lesson(2), proposal(1, lessons=(1, 9)))
        write(root, "lessons/LRN-0003.json", "{")
        write(root, "lessons/LRN-0002-copy.json", lesson(2))
        for argv in (["get", "LRN-0001"], ["list"], ["gaps"], ["catalogue"]):
            with self.subTest(argv):
                code, out, err = run([*argv, "--json", "--data", root])
                self.assertEqual(code, 3)
                self.assertNotIn("Traceback", out + err)
                self.assertNotIn(str(root), out + err)
                if argv[0] != "catalogue":
                    notes = json.loads(out)["notes"]
                    self.assertIn("duplicate id: LRN-0002 appears in two files", notes)
                    self.assertIn("left out: lessons/LRN-0003.json: not JSON", notes)
                    self.assertIn("PRP-0001 lists LRN-0009, which is not stored", notes)

    def test_a_duplicated_id_is_not_served_by_either_file_and_get_says_so(self):
        root = data(self, lesson(1))
        write(root, "lessons/other.json", lesson(1, subject="Other"))
        code, found, _ = run_json(["get", "LRN-0001", "--data", root])
        self.assertEqual((code, found["error"]["code"]), (1, "rejected"))

    def test_a_folder_of_nothing_but_odd_things_is_still_served(self):
        root = tmp(self)
        for kind in ("lessons", "proposals", "analysis", "decisions"):
            write(root, f"{kind}/x.json", "[]")
            write(root, f"{kind}/y.json", b"\xff")
        for argv in (["list"], ["gaps"], ["catalogue"]):
            code, out, err = run([*argv, "--json", "--data", root])
            self.assertEqual(code, 3, argv)
            self.assertNotIn("Traceback", err)

    def test_a_data_folder_that_is_not_one_is_exit_2(self):
        root = tmp(self)
        write(root, "afile", "x")
        for given in (root / "nosuch", root / "afile"):
            code, found, err = run_json(["list", "--data", given])
            self.assertEqual((code, found["error"]["code"]), (2, "bad-input"))
            self.assertNotIn(str(root), json.dumps(found) + err)

    def test_a_private_folder_that_is_not_there_is_a_note_and_its_path_is_not_shown(self):
        code, found, _ = run_json(["list", "--context", "/somewhere"])
        self.assertEqual((code, found["private"]), (3, True))
        self.assertTrue(any("cannot be read" in n for n in found["notes"]))
        self.assertNotIn("/somewhere", json.dumps(found))


class Hostile(unittest.TestCase):
    def test_a_text_is_one_printable_line_and_cut_with_a_note(self):
        hostile = "line one\nline two\ttail " + "xx " * 500
        root = data(self, lesson(1, subject=hostile, lessons="a\r\nb", steps=["s\x07" * 3] * 150, author="p q"))
        _, found, _ = run_json(["get", "LRN-0001", "--data", root])
        d = found["data"]
        self.assertTrue(d["title"].startswith("line one line two tail xx xx"))
        self.assertEqual(len(d["title"]), 1000)
        self.assertIn("cut: the title of LRN-0001 is longer than 1000 characters", found["notes"])
        self.assertIn("cut: steps of LRN-0001 has 150 entries; 100 are shown", found["notes"])
        for path, value in walk(found):
            if isinstance(value, str) and path != "data.text":
                self.assertTrue(value.isprintable(), (path, value[:40]))
        for line in d["text"].splitlines():
            self.assertTrue(line.isprintable(), line[:40])
        self.assertEqual(len(d["record"]["steps"]), 100)

    def test_a_hostile_id_given_on_the_command_line_is_not_echoed(self):
        code, found, _ = run_json(["get", "x‮\ny"])
        self.assertEqual(code, 2)
        self.assertNotIn("‮", json.dumps(found, ensure_ascii=False))


def walk(value, path=""):
    yield path, value
    if isinstance(value, dict):
        for key, inner in value.items():
            yield from walk(inner, f"{path}.{key}" if path else key)
    elif isinstance(value, list):
        for inner in value:
            yield from walk(inner, f"{path}[]")


class Arguments(unittest.TestCase):
    def test_a_command_line_that_cannot_be_read_is_unknown_argument_in_json(self):
        for argv in (["nosuch", "--json"], ["get", "--json"], ["list", "--bogus", "secret-value", "--json"],
                     ["get", "LRN-0001", "extra", "--json"], ["--json"]):
            code, out, err = run(argv)
            found = json.loads(out)
            self.assertEqual((code, found["ok"], found["error"]["code"]), (2, False, "unknown-argument"), argv)
            self.assertNotIn("secret-value", out)
            self.assertNotIn("Traceback", err)
        self.assertEqual(json.loads(run(["get", "--json"])[1])["command"], "get")

    def test_a_prefix_of_an_option_is_not_taken(self):
        self.assertEqual(run(["list", "--stat", "open", "--json"])[0], 2)

    def test_the_same_bytes_twice(self):
        for argv in (["get", "LRN-0007"], ["list"], ["gaps"], ["catalogue"], ["describe"], ["get", "LRN-9999"]):
            self.assertEqual(run([*argv, "--json"]), run([*argv, "--json"]))


if __name__ == "__main__":
    unittest.main()
