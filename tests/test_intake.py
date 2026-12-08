"""Intake (design 2): improvement/1 files become learn-lesson/1 records; what is kept, defaulted, left out, found twice and cut."""
import json
import os
import unittest
import unittest.mock
from pathlib import Path

from learnlib import canon, intake, model, serve, store, write
from .support import run, run_json, tmp, write as put_file

GOOD = '''schema = "improvement/1"
id = "IMP-1"
author = "A. Analyst"
library = "hunt"
kind = "detection-gap"
phase = "hunt"
subject = "T1003.001 hunt plan misses a renamed dumper"
plan_sha256 = "%s"
steps = ["the steps were followed"]
ledger = [3, 4]
evidence = ["a renamed copy ran"]
lessons = "The hunt looked at the file name only."
lacked = "A step that looks at behaviour."

[[proposal]]
library = "hunt"
change = "Add a step that looks at behaviour."
''' % ("ab" * 32)
MINIMAL = '''schema = "improvement/1"
id = "IMP-2"
author = "A. Analyst"
library = "hunt"
kind = "detection-gap"
subject = "a subject"
lessons = "a lesson"
'''


def good(**changes):
    """GOOD with a line replaced: changes maps a key to its new right-hand side (raw TOML), or None to drop the key."""
    lines = []
    for line in GOOD.splitlines():
        key = line.split(" = ")[0]
        if key in changes:
            if changes[key] is not None:
                lines.append(f"{key} = {changes[key]}")
            continue
        lines.append(line)
    return "\n".join(lines) + "\n"


def files(test, **named):
    root = tmp(test)
    return root, [put_file(root / "in", name, body) for name, body in named.items()]


def stored(root):
    folder = root / "lessons"
    return sorted(p.name for p in folder.iterdir()) if folder.is_dir() else []


def lesson_of(root, n=1):
    return json.loads((root / "lessons" / f"LRN-{n:04d}.json").read_text(encoding="utf-8"))


class Stored(unittest.TestCase):
    def test_a_good_file_becomes_a_lesson_the_store_reads_clean(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": GOOD})
        code, found, err = run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        self.assertEqual((code, found["ok"], found["cut"], found["private"], found["notes"]), (0, True, False, True, []))
        self.assertEqual(found["data"]["stored"], 1)
        self.assertEqual(found["data"]["files"][0]["id"], "LRN-0001")
        record = lesson_of(data)
        self.assertEqual((record["schema"], record["id"], record["source_id"], record["library"], record["kind"]),
                         ("learn-lesson/1", "LRN-0001", "IMP-1", "hunt", "detection-gap"))
        self.assertEqual((record["steps"], record["ledger"], record["evidence"], record["plan_sha256"]),
                         (["the steps were followed"], [3, 4], ["a renamed copy ran"], "ab" * 32))
        self.assertEqual(record["source_proposals"], [{"library": "hunt", "change": "Add a step that looks at behaviour."}])
        self.assertEqual((record["intake_date"], record["gap_notes"]), ("2026-02-03", []))
        for key in ("state", "trust_status", "stale"):
            self.assertNotIn(key, record)
        read = store.read(str(data))
        self.assertEqual(read.notes, [])
        self.assertIn("LRN-0001", read.records["lesson"])
        code, found, _ = run_json(["get", "LRN-0001", "--data", data])
        self.assertEqual((code, found["data"]["state"]), (0, "open"))

    def test_the_content_hash_recomputes_from_the_stored_lesson(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": GOOD})
        run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        record = lesson_of(data)
        source = {key: record[key] for key in intake.SOURCE_FIELDS}
        self.assertEqual(record["content_hash"], canon.sha256(source))

    def test_the_defaults_are_stated_with_their_exact_wording(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": GOOD})
        run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        record = lesson_of(data)
        self.assertEqual((record["severity"], record["priority"]), ("medium", "fix"))
        self.assertEqual(record["defaults"], ["severity: medium (default)", "priority: fix (default)"])
        data = tmp(self)
        run_json(["intake", path, "--date", "2026-02-03", "--data", data, "--severity", "high", "--priority", "monitor"])
        record = lesson_of(data)
        self.assertEqual((record["severity"], record["priority"], record["defaults"]), ("high", "monitor", []))

    def test_a_minimal_file_is_kept_with_the_gap_notes_of_the_design(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": MINIMAL})
        code, found, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        self.assertEqual(code, 0)
        record = lesson_of(data)
        self.assertEqual(record["gap_notes"], [
            "phase not stated or unknown, defaulted to other", "names no plan: nothing says what it rests on",
            "cites no step, ledger line or evidence", "proposes no change of content: it is a lesson only"])
        self.assertEqual((record["phase"], record["plan_sha256"], record["lacked"], record["steps"], record["ledger"],
                          record["evidence"], record["source_proposals"]), ("other", None, None, [], [], [], []))
        self.assertEqual(record["defaults"], ["severity: medium (default)", "priority: fix (default)",
                                              "phase: other (default)"])

    def test_unknown_library_kind_and_phase_are_kept_with_the_stated_rows(self):
        data = tmp(self)
        body = good(library='"Acme Tool"', kind='"made-up kind"', phase='"nowhere"')
        _, [path] = files(self, **{"a.toml": body})
        code, _, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        record = lesson_of(data)
        self.assertEqual(code, 0)
        self.assertEqual((record["library"], record["kind"], record["phase"]), ("Acme Tool", "made-up kind", "other"))
        self.assertEqual(record["gap_notes"][:3], [
            "phase not stated or unknown, defaulted to other",
            "library token not in the known list, kept as unknown-library",
            "kind not in the known list, grouped under other"])
        self.assertIn("library: unknown-library (default)", record["defaults"])
        self.assertIn("phase: other (default)", record["defaults"])

    def test_a_missing_required_field_is_a_gap_note_naming_it_and_the_file_is_kept(self):
        for field in model.REQUIRED_TEXTS:
            with self.subTest(field):
                data = tmp(self)
                _, [path] = files(self, **{"a.toml": good(**{field: None})})
                code, _, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data])
                self.assertEqual(code, 0)
                record = lesson_of(data)
                self.assertIn(f"required field missing: {field}", record["gap_notes"])
                self.assertEqual(store.read(str(data)).notes, [])

    def test_a_plan_hash_that_is_not_a_hash_is_read_as_naming_no_plan(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": good(plan_sha256='"ABC"')})
        run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        record = lesson_of(data)
        self.assertIsNone(record["plan_sha256"])
        self.assertIn("wrong type: plan_sha256 is not a sha256 in lower-case hex, read as naming no plan", record["gap_notes"])
        self.assertIn("names no plan: nothing says what it rests on", record["gap_notes"])

    def test_an_unknown_key_is_a_note_and_the_severity_in_a_file_is_not_a_field(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": 'severity = "high"\nstate = "accepted"\n' + GOOD})
        run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        record = lesson_of(data)
        self.assertEqual(record["severity"], "medium")
        self.assertNotIn("state", record)
        self.assertEqual(record["gap_notes"], ["2 unknown keys ignored: severity, state"])

    def test_the_text_form_names_each_file_and_what_became_of_it(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": GOOD})
        code, out, _ = run(["intake", path, "--date", "2026-02-03", "--data", data])
        self.assertEqual(code, 0)
        self.assertIn("1  a.toml  stored  LRN-0001", out)
        self.assertIn("stored: 1; duplicates: 0; unreadable: 0", out)


class Unreadable(unittest.TestCase):
    def test_the_three_unreadable_cases_each_with_its_reason(self):
        cases = {"notoml.toml": "this is = = not toml [", "other.toml": GOOD.replace("improvement/1", "improvement/2"),
                 "noschema.toml": GOOD.replace('schema = "improvement/1"\n', ""),
                 "wrongtype.toml": GOOD.replace('"improvement/1"', "1")}
        reasons = {"notoml.toml": "is not valid TOML", "other.toml": 'does not say schema = "improvement/1"',
                   "noschema.toml": 'does not say schema = "improvement/1"',
                   "wrongtype.toml": 'does not say schema = "improvement/1"'}
        for name, body in cases.items():
            with self.subTest(name):
                data = tmp(self)
                _, [path] = files(self, **{name: body})
                code, found, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data])
                self.assertEqual((code, found["ok"], found["error"]["code"]), (2, False, "bad-input"))
                self.assertEqual(found["error"]["problems"], [f"file 1 ({name}): {reasons[name]}"])
                self.assertEqual(stored(data), [])

    def test_several_files_with_some_unreadable_store_the_readable_ones_and_exit_3(self):
        data = tmp(self)
        _, paths = files(self, **{"a.toml": GOOD, "b.toml": "not = toml = at all", "c.toml": MINIMAL})
        code, found, _ = run_json(["intake", *paths, "--date", "2026-02-03", "--data", data])
        self.assertEqual((code, found["ok"]), (3, True))
        self.assertEqual(stored(data), ["LRN-0001.json", "LRN-0002.json"])
        self.assertIn("file 2 (b.toml): is not valid TOML", found["notes"])
        self.assertEqual((found["data"]["stored"], found["data"]["unreadable"], found["data"]["total"]), (2, 1, 3))
        self.assertEqual([row["result"] for row in found["data"]["files"]], ["stored", "unreadable", "stored"])

    def test_a_missing_file_a_directory_and_a_file_that_is_not_utf8(self):
        root = tmp(self)
        (root / "adir").mkdir()
        bad = put_file(root, "bad.toml", b'schema = "improvement/1"\nid = "\xff\xfe"\n')
        code, found, _ = run_json(["intake", root / "nosuch.toml", root / "adir", bad, "--date", "2026-02-03",
                                   "--data", tmp(self)])
        self.assertEqual(code, 2)
        self.assertEqual(found["error"]["problems"], ["file 1 (adir): is not a regular file",
                                                      "file 2 (bad.toml): is not valid TOML",
                                                      "file 3 (nosuch.toml): is not there"])
        self.assertNotIn(str(root), json.dumps(found))

    def test_no_file_given_is_nothing_stored_and_exit_0(self):
        code, found, _ = run_json(["intake", "--date", "2026-02-03", "--data", tmp(self)])
        self.assertEqual((code, found["data"]["total"]), (0, 0))
        self.assertIn("no file was given: nothing stored", found["notes"])


class Duplicates(unittest.TestCase):
    def test_the_same_content_is_not_stored_twice_and_names_the_lesson(self):
        data = tmp(self)
        _, paths = files(self, **{"a.toml": GOOD, "b.toml": "not = toml = at all", "c.toml": MINIMAL})
        code, found, _ = run_json(["intake", *paths, "--date", "2026-02-03", "--data", data])
        self.assertEqual((code, found["ok"]), (3, True))
        self.assertEqual(stored(data), ["LRN-0001.json", "LRN-0002.json"])
        self.assertIn("file 2 (b.toml): is not valid TOML", found["notes"])
        self.assertEqual((found["data"]["stored"], found["data"]["unreadable"], found["data"]["total"]), (2, 1, 3))
        self.assertEqual([row["result"] for row in found["data"]["files"]], ["stored", "unreadable", "stored"])

    def test_a_missing_file_a_directory_and_a_file_that_is_not_utf8(self):
        root = tmp(self)
        (root / "adir").mkdir()
        bad = put_file(root, "bad.toml", b'schema = "improvement/1"\nid = "\xff\xfe"\n')
        code, found, _ = run_json(["intake", root / "nosuch.toml", root / "adir", bad, "--date", "2026-02-03",
                                   "--data", tmp(self)])
        self.assertEqual(code, 2)
        self.assertEqual(found["error"]["problems"], ["file 1 (adir): is not a regular file",
                                                      "file 2 (bad.toml): is not valid TOML",
                                                      "file 3 (nosuch.toml): is not there"])
        self.assertNotIn(str(root), json.dumps(found))

    def test_no_file_given_is_nothing_stored_and_exit_0(self):
        code, found, _ = run_json(["intake", "--date", "2026-02-03", "--data", tmp(self)])
        self.assertEqual((code, found["data"]["total"]), (0, 0))
        self.assertIn("no file was given: nothing stored", found["notes"])


class Duplicates(unittest.TestCase):
    def test_the_same_content_is_not_stored_twice_and_names_the_lesson(self):
        data = tmp(self)
        reformatted = "\n".join(reversed([line for line in GOOD.split("\n\n")[0].splitlines()])) + "\n\n" \
            + GOOD.split("\n\n")[1]
        reformatted = reformatted.replace("schema", "schema", 1)
        _, paths = files(self, **{"a.toml": GOOD, "b.toml": GOOD.replace(" = ", "  =  ")})
        code, found, _ = run_json(["intake", *paths, "--date", "2026-02-03", "--data", data])
        self.assertEqual(code, 0)
        self.assertEqual(stored(data), ["LRN-0001.json"])
        self.assertIn("file 2 (b.toml): duplicate: content hash matches LRN-0001, not stored", found["notes"])
        self.assertEqual(found["data"]["files"][1], {"n": 2, "file": "b.toml", "result": "duplicate", "id": None,
                                                     "of": "LRN-0001", "reason": None, "gaps": 0})
        code, found, _ = run_json(["intake", paths[0], "--date", "2026-03-03", "--data", data])
        self.assertEqual((code, found["data"]["duplicates"], found["data"]["stored"]), (0, 1, 0))
        self.assertEqual(stored(data), ["LRN-0001.json"])

    def test_a_different_severity_given_later_is_still_the_same_content(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": GOOD})
        run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        code, found, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data, "--severity", "high"])
        self.assertEqual((code, found["data"]["duplicates"]), (0, 1))
        self.assertEqual(lesson_of(data)["severity"], "medium")


class Ids(unittest.TestCase):
    def test_ids_follow_the_sorted_file_names_whatever_the_order_given(self):
        for order in (("b.toml", "a.toml", "c.toml"), ("c.toml", "b.toml", "a.toml")):
            data = tmp(self)
            root, _ = files(self, **{"a.toml": good(id='"A"'), "b.toml": good(id='"B"'), "c.toml": good(id='"C"')})
            code, found, _ = run_json(["intake", *[root / "in" / n for n in order], "--date", "2026-02-03", "--data", data])
            self.assertEqual(code, 0)
            self.assertEqual([lesson_of(data, n)["source_id"] for n in (1, 2, 3)], ["A", "B", "C"])

    def test_the_next_id_is_the_highest_plus_one_a_gap_is_kept_and_a_left_out_file_counts(self):
        data = tmp(self)
        put_file(data, "lessons/LRN-0004.json", {"schema": "learn-lesson/1", "id": "LRN-0004"})
        put_file(data, "lessons/LRN-0009.json", "not json")
        _, [path] = files(self, **{"a.toml": GOOD})
        run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        self.assertEqual(stored(data), ["LRN-0004.json", "LRN-0009.json", "LRN-0010.json"])

    def test_two_files_with_one_id_refuse_every_write_with_exit_1(self):
        data = tmp(self)
        put_file(data, "lessons/LRN-0001.json", {"schema": "learn-lesson/1", "id": "LRN-0001"})
        put_file(data, "lessons/LRN-0001-copy.json", {"schema": "learn-lesson/1", "id": "LRN-0001"})
        _, [path] = files(self, **{"a.toml": GOOD})
        code, found, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        self.assertEqual((code, found["ok"], found["error"]["code"]), (1, False, "rejected"))
        self.assertEqual(stored(data), ["LRN-0001-copy.json", "LRN-0001.json"])


class Writing(unittest.TestCase):
    def library(self, root):
        return serve.Library(str(root), True)

    def test_a_record_is_never_written_over_another(self):
        folder = tmp(self)
        write.once(str(folder), "x.json", "one")
        with self.assertRaises(FileExistsError):
            write.once(str(folder), "x.json", "two")
        self.assertEqual((folder / "x.json").read_text(), "one")
        self.assertEqual(sorted(os.listdir(folder)), ["x.json"])

    def test_a_failure_leaves_no_half_record_and_no_temporary_file(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": GOOD})
        with unittest.mock.patch.object(write.os, "fsync", side_effect=OSError("disk full")):
            document, code = intake.run(self.library(data), str(data), [path], None, None, "2026-02-03")
        self.assertEqual((code, document["error"]["code"]), (1, "rejected"))
        self.assertEqual(os.listdir(data / "lessons"), [])
        self.assertNotIn(str(data), json.dumps(document))
        with unittest.mock.patch.object(write.os, "link", side_effect=PermissionError()), \
                unittest.mock.patch.object(write.os, "rename", side_effect=OSError("no")):
            document, code = intake.run(self.library(data), str(data), [path], None, None, "2026-02-03")
        self.assertEqual(code, 1)
        self.assertEqual(os.listdir(data / "lessons"), [])

    def test_without_hard_links_the_record_is_put_in_place_by_a_rename(self):
        folder = tmp(self)
        with unittest.mock.patch.object(write.os, "link", side_effect=PermissionError()):
            write.once(str(folder), "x.json", "one")
            with self.assertRaises(FileExistsError):
                write.once(str(folder), "x.json", "two")
        self.assertEqual(sorted(os.listdir(folder)), ["x.json"])

    def test_a_number_taken_since_the_folder_was_read_is_skipped(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": GOOD})
        library = self.library(data)
        put_file(data, "lessons/LRN-0001.json", "another writer got there first")
        document, code = intake.run(library, str(data), [path], None, None, "2026-02-03")
        self.assertEqual((code, document["data"]["files"][0]["id"]), (0, "LRN-0002"))
        self.assertEqual((data / "lessons" / "LRN-0001.json").read_text(), "another writer got there first")

    def test_without_a_data_folder_nothing_is_written_and_the_ids_are_those_it_would_take(self):
        _, [path] = files(self, **{"a.toml": GOOD})
        code, found, _ = run_json(["intake", path, "--date", "2026-02-03"])
        self.assertEqual((code, found["private"], found["data"]["written"]), (0, False, False))
        self.assertEqual(found["data"]["files"][0]["result"], "would-store")
        self.assertIn("nothing was stored: no --data folder was given; the IDs shown are those it would take", found["notes"])

    def test_a_data_folder_that_is_not_there_is_exit_2_and_is_not_made(self):
        root = tmp(self)
        _, [path] = files(self, **{"a.toml": GOOD})
        code, found, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", root / "nosuch"])
        self.assertEqual((code, found["error"]["code"]), (2, "bad-input"))
        self.assertFalse((root / "nosuch").exists())

    def test_a_lessons_folder_that_is_a_link_is_refused(self):
        data = tmp(self)
        elsewhere = tmp(self)
        os.symlink(elsewhere, data / "lessons")
        _, [path] = files(self, **{"a.toml": GOOD})
        code, found, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        self.assertEqual((code, found["error"]["code"]), (1, "rejected"))
        self.assertEqual(os.listdir(elsewhere), [])


class Arguments(unittest.TestCase):
    def test_a_bad_severity_priority_or_date_writes_nothing(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": GOOD})
        for extra in (["--severity", "urgent"], ["--priority", "never"]):
            code, found, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data, *extra])
            self.assertEqual((code, found["error"]["code"]), (2, "bad-input"))
            self.assertNotIn("urgent", json.dumps(found))
        for date in ("2026-13-01", "26-1-1", "2026-02-30", "today"):
            code, found, _ = run_json(["intake", path, "--date", date, "--data", data])
            self.assertEqual((code, found["error"]["code"]), (2, "bad-input"), date)
        self.assertEqual(stored(data), [])

    def test_the_date_is_required(self):
        _, [path] = files(self, **{"a.toml": GOOD})
        code, found, _ = run_json(["intake", path])
        self.assertEqual((code, found["error"]["code"]), (2, "unknown-argument"))


class Caps(unittest.TestCase):
    def test_files_beyond_100_are_not_processed_and_the_cut_is_counted(self):
        data = tmp(self)
        named = {f"f{n:03d}.toml": good(id=f'"I{n}"') for n in range(101)}
        _, paths = files(self, **named)
        code, found, _ = run_json(["intake", *paths, "--date", "2026-02-03", "--data", data])
        self.assertEqual((code, found["cut"], found["data"]["more"], found["data"]["stored"]), (3, True, 1, 100))
        self.assertIn("cut: 1 files not processed", found["notes"])
        self.assertEqual(len(stored(data)), 100)
        self.assertEqual(lesson_of(data, 100)["source_id"], "I99")

    def test_a_text_longer_than_the_cap_is_cut_counted_and_noted_in_the_lesson(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": good(subject='"' + "ab " * 600 + '"')})
        code, found, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        record = lesson_of(data)
        self.assertEqual((code, found["cut"], len(record["subject"])), (3, True, 1000))
        self.assertIn("cut: subject is longer than 1000 characters", record["gap_notes"])
        self.assertIn("cut: file 1 (a.toml): subject", found["notes"])

    def test_a_list_longer_than_the_cap_keeps_100_and_counts_the_cut(self):
        data = tmp(self)
        many = "[" + ", ".join(f'"s{n}"' for n in range(150)) + "]"
        _, [path] = files(self, **{"a.toml": good(steps=many)})
        code, found, _ = run_json(["intake", path, "--date", "2026-02-03", "--data", data])
        record = lesson_of(data)
        self.assertEqual((code, found["cut"], len(record["steps"])), (3, True, 100))
        self.assertIn("cut: steps has 150 entries; only 100 are kept", record["gap_notes"])

    def test_gap_notes_beyond_the_cap_are_dropped_and_counted(self):
        data = tmp(self)
        _, [path] = files(self, **{"a.toml": MINIMAL})
        with unittest.mock.patch.object(intake, "GAP_NOTES_CAP", 2):
            document, code = intake.run(serve.Library(str(data), True), str(data), [path], None, None, "2026-02-03")
        self.assertEqual((code, document["cut"]), (3, True))
        self.assertEqual(len(lesson_of(data)["gap_notes"]), 2)
        self.assertIn("cut: file 1 (a.toml): 2 gap notes", document["notes"])


class Describe(unittest.TestCase):
    def test_describe_lists_intake_as_a_command_that_changes(self):
        code, found, _ = run_json(["describe"])
        names = {c["name"]: c for c in found["commands"]}
        self.assertEqual((code, names["intake"]["action_effect"], names["list"]["action_effect"]), (0, "changes", "read-only"))
        self.assertEqual(found["vocab"]["action_effect"], ["read-only", "changes"])


if __name__ == "__main__":
    unittest.main()
