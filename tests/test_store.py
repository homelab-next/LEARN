"""The store: four kinds of record read from a data folder; nothing readable is refused; damage is counted (design 1.6 to 1.8)."""
import os
import unittest

from learnlib import store
from .records import HEX, analysis, decision, lesson, proposal, put
from .support import tmp, write


def folder(test, *records):
    return put(tmp(test), *records)


class Reading(unittest.TestCase):
    def test_an_empty_folder_is_an_empty_store_with_no_notes(self):
        got = store.read(tmp(self))
        self.assertEqual((got.notes, got.left_out), ([], 0))
        for kind in ("lesson", "proposal", "analysis", "decision"):
            self.assertEqual(got.ordered(kind), [])

    def test_a_folder_that_cannot_be_read_is_an_error_not_an_empty_store(self):
        root = tmp(self)
        for path in (root / "nosuch", write(root, "afile", "x")):
            with self.assertRaises(store.DataFolderError):
                store.read(path)

    def test_the_four_kinds_are_read_from_their_folders(self):
        p = proposal(1)
        got = store.read(folder(self, lesson(1), p, analysis(1), decision(1, p)))
        self.assertEqual([r.id for r in got.ordered("lesson")], ["LRN-0001"])
        self.assertEqual([r.id for r in got.ordered("proposal")], ["PRP-0001"])
        self.assertEqual([r.id for r in got.ordered("analysis")], ["ANC-0001"])
        self.assertEqual([r.id for r in got.ordered("decision")], ["DEC-0001"])
        self.assertEqual(got.notes, [])
        self.assertEqual(got.get("lesson", "LRN-0001").fields["subject"], "Subject number 1")
        self.assertIsNone(got.get("lesson", "LRN-0009"))

    def test_records_are_ordered_by_their_number_not_their_text(self):
        got = store.read(folder(self, lesson(10), lesson(9), lesson(100), lesson(2)))
        self.assertEqual([r.id for r in got.ordered("lesson")], ["LRN-0002", "LRN-0009", "LRN-0010", "LRN-0100"])

    def test_a_record_holds_only_its_known_fields_read_with_their_types(self):
        got = store.read(folder(self, lesson(1, ledger=[3], lacked="nothing")))
        fields = got.get("lesson", "LRN-0001").fields
        self.assertEqual(fields["ledger"], [3])
        self.assertEqual(fields["lacked"], "nothing")
        self.assertEqual(fields["source_proposals"], [{"library": "hunt", "change": "Add a check for renamed binaries."}])

    def test_the_hash_of_a_record_is_of_its_known_keys_in_canonical_form(self):
        from learnlib import canon
        p = proposal(1, severity="high")
        got = store.read(folder(self, p))
        self.assertEqual(got.get("proposal", "PRP-0001").sha256, canon.sha256(p))


class Notes(unittest.TestCase):
    def notes(self, *records, extra=()):
        root = folder(self, *records)
        for name, value in extra:
            write(root, name, value)
        return store.read(root)

    def test_a_state_key_is_an_unknown_key_reported_and_ignored(self):
        got = self.notes(lesson(1, state="accepted-stated", trust_status="tested"))
        self.assertEqual(got.notes, ["2 unknown keys in LRN-0001 ignored: state, trust_status"])
        self.assertNotIn("state", got.get("lesson", "LRN-0001").fields)
        self.assertEqual(got.left_out, 0)

    def test_an_unknown_key_does_not_change_the_hash_of_a_record(self):
        from learnlib import canon
        p = proposal(1)
        got = self.notes({**p, "stale": False, "state": "accepted"})
        self.assertEqual(got.get("proposal", "PRP-0001").sha256, canon.sha256(p))

    def test_one_unknown_key_is_said_in_the_singular(self):
        got = self.notes(lesson(1, extra=1))
        self.assertEqual(got.notes, ["1 unknown key in LRN-0001 ignored: extra"])

    def test_a_missing_field_is_read_as_its_default_with_a_note(self):
        record = lesson(1)
        del record["severity"]
        got = self.notes(record)
        self.assertEqual(got.notes, ["missing field: severity of LRN-0001, read as its default"])
        self.assertEqual(got.get("lesson", "LRN-0001").fields["severity"], "medium")

    def test_a_field_of_the_wrong_type_or_word_is_read_as_its_default_with_a_note(self):
        got = self.notes(lesson(1, ledger="x", severity="critical", subject=7, evidence=[1], phase=None,
                                plan_sha256="nothex"))
        fields = got.get("lesson", "LRN-0001").fields
        self.assertEqual((fields["ledger"], fields["severity"], fields["subject"], fields["evidence"], fields["phase"],
                          fields["plan_sha256"]), ([], "medium", "", [], "other", None))
        self.assertEqual(sorted(got.notes), sorted(f"bad value: {name} of LRN-0001, read as its default" for name in
                                                   ("ledger", "severity", "subject", "evidence", "phase", "plan_sha256")))

    def test_a_bad_date_and_a_non_boolean_are_bad_values(self):
        got = self.notes(proposal(1, created="2026-02-30", affected_checked="yes"))
        fields = got.get("proposal", "PRP-0001").fields
        self.assertEqual((fields["created"], fields["affected_checked"]), ("", False))
        self.assertEqual(len(got.notes), 2)

    def test_a_checked_proposal_without_its_catalogue_or_item_hash_is_read_as_unchecked(self):
        got = self.notes(proposal(1, affected_checked=True, catalogue=None, item_sha256=HEX))
        self.assertIs(got.get("proposal", "PRP-0001").fields["affected_checked"], False)
        self.assertEqual(got.notes, ["bad value: affected_checked of PRP-0001, read as its default"])

    def test_unreadable_files_are_left_out_and_counted(self):
        root = tmp(self)
        put(root, lesson(1))
        write(root, "lessons/LRN-0002.json", "{not json")
        write(root, "lessons/LRN-0003.json", b"\xff\xfe")
        write(root, "lessons/LRN-0004.json", "[1, 2]")
        write(root, "lessons/LRN-0005.json", '{"a": 1, "a": 2}')
        write(root, "lessons/LRN-0006.json", '{"schema": "learn-lesson/1", "id": "LRN-0006", "x": NaN}')
        write(root, "lessons/LRN-0007.json", lesson(7, schema="improvement/1"))
        write(root, "lessons/LRN-0008.json", lesson(8, id="PRP-0008"))
        write(root, "lessons/LRN-0009.json", lesson(9, id="LRN-9"))
        write(root, "lessons/LRN-0010.json", lesson(10, id=["x"]))
        write(root, "lessons/LRN-0011.json", b"x" * ((1 << 20) + 1))
        got = store.read(root)
        self.assertEqual([r.id for r in got.ordered("lesson")], ["LRN-0001"])
        self.assertEqual(got.left_out, 10)
        self.assertEqual(len(got.notes), 10)
        for note in got.notes:
            self.assertTrue(note.startswith("left out: lessons/LRN-00"), note)
        self.assertIn("left out: lessons/LRN-0002.json: not JSON", got.notes)
        self.assertIn("left out: lessons/LRN-0003.json: not UTF-8", got.notes)
        self.assertIn("left out: lessons/LRN-0004.json: not an object", got.notes)
        self.assertIn("left out: lessons/LRN-0005.json: a key appears twice", got.notes)
        self.assertIn("left out: lessons/LRN-0006.json: not JSON", got.notes)
        self.assertIn("left out: lessons/LRN-0007.json: its schema is not learn-lesson/1", got.notes)
        self.assertIn("left out: lessons/LRN-0008.json: its id is not an LRN id", got.notes)
        self.assertIn("left out: lessons/LRN-0009.json: its id is not an LRN id", got.notes)
        self.assertIn("left out: lessons/LRN-0010.json: its id is not an LRN id", got.notes)
        self.assertIn("left out: lessons/LRN-0011.json: too large", got.notes)

    def test_a_record_that_cannot_be_hashed_is_left_out(self):
        root = tmp(self)
        write(root, "proposals/PRP-0001.json", '{"schema": "learn-proposal/1", "id": "PRP-0001", "change": 1e999}')
        got = store.read(root)
        self.assertEqual(got.ordered("proposal"), [])
        self.assertEqual(got.notes, ["left out: proposals/PRP-0001.json: it cannot be hashed"])

    def test_a_deeply_nested_file_is_left_out_not_a_crash(self):
        root = tmp(self)
        write(root, "lessons/LRN-0001.json", "[" * 100000 + "]" * 100000)
        got = store.read(root)
        self.assertEqual((got.ordered("lesson"), got.left_out), ([], 1))

    def test_things_that_are_not_record_files_are_left_out_and_counted(self):
        root = tmp(self)
        put(root, lesson(1))
        write(root, "lessons/README.txt", "hello")
        (root / "lessons" / "sub").mkdir()
        os.symlink(root / "lessons" / "LRN-0001.json", root / "lessons" / "LRN-0002.json")
        got = store.read(root)
        self.assertEqual([r.id for r in got.ordered("lesson")], ["LRN-0001"])
        self.assertEqual(got.notes, ["left out: lessons/LRN-0002.json: not a regular file",
                                     "left out: lessons/README.txt: not a .json file",
                                     "left out: lessons/sub: not a regular file"])

    def test_a_kind_folder_that_is_a_file_is_a_note(self):
        root = tmp(self)
        write(root, "decisions", "x")
        got = store.read(root)
        self.assertEqual(got.notes, ["left out: decisions: not a folder"])

    def test_a_file_whose_name_is_not_its_id_is_served_with_a_note(self):
        root = tmp(self)
        write(root, "lessons/other.json", lesson(1))
        got = store.read(root)
        self.assertEqual([r.id for r in got.ordered("lesson")], ["LRN-0001"])
        self.assertEqual(got.notes, ["file name differs from its id: LRN-0001 in lessons/other.json"])

    def test_a_name_that_is_hostile_text_is_one_short_printable_line(self):
        root = tmp(self)
        write(root, "lessons/a\nb‮" + "z" * 200 + ".json", "{")
        got = store.read(root)
        self.assertEqual(len(got.notes), 1)
        self.assertTrue(got.notes[0].isprintable())
        self.assertLess(len(got.notes[0]), 200)

    def test_the_notes_hold_no_absolute_path(self):
        root = tmp(self)
        write(root, "lessons/LRN-0001.json", "{")
        got = store.read(root)
        self.assertNotIn(str(root), "".join(got.notes))

    def test_too_many_files_are_cut_and_counted(self):
        root = tmp(self)
        from unittest import mock
        put(root, *(lesson(n) for n in range(1, 6)))
        with mock.patch.object(store, "FILES_CAP", 3):
            got = store.read(root)
        self.assertEqual(len(got.ordered("lesson")), 3)
        self.assertEqual(got.notes, ["cut: 2 files not read in lessons"])
        self.assertEqual(got.left_out, 2)


class Duplicates(unittest.TestCase):
    def test_two_files_with_one_id_are_both_left_out_and_reported(self):
        root = folder(self, lesson(1), lesson(2))
        write(root, "lessons/LRN-0002-copy.json", lesson(2, subject="Another"))
        got = store.read(root)
        self.assertEqual([r.id for r in got.ordered("lesson")], ["LRN-0001"])
        self.assertEqual(got.notes, ["duplicate id: LRN-0002 appears in two files"])
        self.assertEqual(got.duplicates["lesson"], {"LRN-0002"})
        self.assertEqual(got.left_out, 2)

    def test_three_files_say_how_many(self):
        root = folder(self, lesson(2))
        write(root, "lessons/a.json", lesson(2))
        write(root, "lessons/b.json", lesson(2))
        self.assertEqual(store.read(root).notes, ["duplicate id: LRN-0002 appears in 3 files"])

    def test_the_same_number_in_two_kinds_is_not_a_duplicate(self):
        got = store.read(folder(self, lesson(1), proposal(1)))
        self.assertEqual(got.notes, [])


class Ids(unittest.TestCase):
    def test_the_first_id_of_an_empty_folder(self):
        got = store.read(tmp(self))
        self.assertEqual([got.next_id(k) for k in ("lesson", "proposal", "analysis", "decision")],
                         ["LRN-0001", "PRP-0001", "ANC-0001", "DEC-0001"])

    def test_the_highest_number_plus_one_and_a_gap_is_never_reused(self):
        got = store.read(folder(self, lesson(1), lesson(2), lesson(4)))
        self.assertEqual(got.next_id("lesson"), "LRN-0005")

    def test_a_number_of_a_duplicate_or_an_unreadable_file_still_counts(self):
        root = folder(self, lesson(1), lesson(2))
        write(root, "lessons/dup.json", lesson(2))
        write(root, "lessons/LRN-0007.json", "{")
        self.assertEqual(store.read(root).next_id("lesson"), "LRN-0008")

    def test_a_number_past_four_digits_goes_on(self):
        got = store.read(folder(self, lesson(9999), lesson(12345)))
        self.assertEqual(got.next_id("lesson"), "LRN-12346")

    def test_ids_are_given_in_the_order_of_the_sorted_file_names_by_counting_on(self):
        got = store.read(folder(self, lesson(3)))
        first = got.next_id("lesson")
        self.assertEqual(got.next_id("lesson"), first)    # asking does not take the number


class Determinism(unittest.TestCase):
    def test_the_same_folder_gives_the_same_notes_in_the_same_order(self):
        root = tmp(self)
        for name in ("z", "a", "m"):
            write(root, f"lessons/{name}.json", "{")
        a, b = store.read(root).notes, store.read(root).notes
        self.assertEqual(a, b)
        self.assertEqual(a, sorted(a))


if __name__ == "__main__":
    unittest.main()
