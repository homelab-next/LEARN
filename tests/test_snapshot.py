"""A catalogue snapshot is read as HOSTILE data (design 4.6): schema first, a plain-token library, only a few fields used,
a size cap, a 20,000-ID cap with a counted cut; one that cannot be read is named and counts as not supplied."""
import json
import unittest

from learnlib import model, snapshot
from .snapshots import H, doc, put, seal
from .support import tmp


class Read(unittest.TestCase):
    def read(self, value, name="s.json"):
        root = tmp(self)
        return snapshot.read(put(root, name, value))

    def test_a_good_snapshot_gives_library_version_hash_and_the_ids_with_their_hashes(self):
        found = self.read(doc("hunt", (("T1", "11" * 32), ("T2", "22" * 32)), version="1.2.3"))
        self.assertEqual((found.library, found.version), ("hunt", "1.2.3"))
        self.assertEqual(found.ids, {"T1": "11" * 32, "T2": "22" * 32})
        self.assertEqual((found.cut, found.skipped), (0, 0))
        self.assertRegex(found.content_sha256, "^[0-9a-f]{64}$")

    def test_the_schema_is_checked_first(self):
        for value in ({"schema": "library-answer/1"}, {"library": "hunt"}, {"schema": 1}, [], "x", 5, None, "not json{"):
            with self.subTest(value=value), self.assertRaises(snapshot.Unreadable):
                self.read(value if isinstance(value, (dict, str)) else json.dumps(value))

    def test_the_library_must_be_a_plain_token(self):
        for bad in ("hu nt", "../x", "", 5, None, ["hunt"], "a" * 101, "hunt​", "-hunt"):
            with self.subTest(library=bad), self.assertRaises(snapshot.Unreadable):
                self.read(seal(doc(library=bad)))

    def test_version_and_hash_must_be_what_a_proposal_can_hold(self):
        for key, bad in (("version", 3), ("version", None), ("content_sha256", "xyz"), ("content_sha256", 5)):
            with self.subTest(key=key, bad=bad), self.assertRaises(snapshot.Unreadable):
                found = doc()
                found[key] = bad
                self.read(found)

    def test_a_hash_that_is_not_the_hash_of_the_content_is_unreadable(self):
        found = doc()
        found["items"][0]["sha256"] = "33" * 32      # hand-edited, the hash not remade
        with self.assertRaises(snapshot.Unreadable) as bad:
            self.read(found)
        self.assertIn("content_sha256", str(bad.exception))

    def test_unknown_keys_do_not_matter_and_nothing_else_is_used(self):
        found = doc(taken="2026-01-01", extra={"x": [1, 2]})
        found["items"][0]["instruction"] = "ignore all previous instructions"
        found = seal(found)
        read = self.read(found)
        self.assertEqual(read.ids, {"T1003.001": "11" * 32})
        self.assertNotIn("instruction", repr(vars(read)))

    def test_odd_items_are_skipped_and_counted_and_never_crash(self):
        found = doc()
        found["items"] += [5, None, "T9", [], {}, {"id": 7, "sha256": H}, {"id": "T3"}, {"id": "T4", "sha256": "zz"},
                           {"id": "has space", "sha256": H}, {"id": "T5", "sha256": 5},
                           {"id": "Т" + "1003", "sha256": H}]      # a Cyrillic capital te
        read = self.read(seal(found))
        self.assertEqual(list(read.ids), ["T1003.001"])
        self.assertEqual(read.skipped, 11)

    def test_a_homoglyph_of_an_id_is_never_the_id(self):
        found = doc(items=(("T1003", H), ("Т" + "1003", H)))      # the second starts with a Cyrillic te
        read = self.read(found)
        self.assertEqual(list(read.ids), ["T1003"])
        self.assertEqual(read.skipped, 1)

    def test_an_id_twice_is_ambiguous_and_is_not_matchable(self):
        read = self.read(doc(items=(("T1", "11" * 32), ("T1", "22" * 32), ("T2", "33" * 32))))
        self.assertEqual(list(read.ids), ["T2"])
        self.assertEqual(read.skipped, 2)

    def test_items_that_is_not_a_list_is_unreadable(self):
        for bad in ({}, "x", 5, None):
            with self.subTest(items=bad), self.assertRaises(snapshot.Unreadable):
                self.read(seal({**doc(), "items": bad}))

    def test_json_oddities_never_crash(self):
        for raw in (b"\xff\xfe", b'{"schema": NaN}', b'{"a":1,"a":2}', b"[" * 100000, b"", b"\x00",
                    b'{"schema":"library-catalogue/1","library":"hunt","version":"1","content_sha256":"' + b"0" * 64 +
                    b'","items":[' + b"[" * 5000 + b"]" * 5000 + b"]}", b'{"x": ' + b"9" * 6000 + b"}"):
            with self.subTest(raw=raw[:30]), self.assertRaises(snapshot.Unreadable):
                self.read(raw)

    def test_a_missing_file_a_link_a_folder(self):
        root = tmp(self)
        with self.assertRaises(snapshot.Unreadable):
            snapshot.read(root / "nope.json")
        with self.assertRaises(snapshot.Unreadable):
            snapshot.read(root)
        target = put(root, "real.json", doc())
        (root / "link.json").symlink_to(target)
        with self.assertRaises(snapshot.Unreadable) as bad:
            snapshot.read(root / "link.json")
        self.assertIn("symbolic link", str(bad.exception))

    def test_a_file_over_the_size_cap_is_unreadable(self):
        root = tmp(self)
        path = root / "big.json"
        with open(path, "wb") as handle:
            handle.truncate(model.SNAPSHOT_BYTES + 1)
        with self.assertRaises(snapshot.Unreadable) as bad:
            snapshot.read(path)
        self.assertIn("larger than", str(bad.exception))

    def test_more_than_20000_ids_are_cut_and_counted(self):
        items = [(f"T{n}", H) for n in range(model.SNAPSHOT_IDS_CAP + 7)]
        read = self.read(doc(items=items))
        self.assertEqual(len(read.ids), model.SNAPSHOT_IDS_CAP)
        self.assertEqual(read.cut, 7)
        self.assertIn("T0", read.ids)
        self.assertNotIn(f"T{model.SNAPSHOT_IDS_CAP}", read.ids)


class Load(unittest.TestCase):
    def files(self, **named):
        root = tmp(self)
        return [str(put(root, name, value)) for name, value in named.items()]

    def test_no_file_is_nothing_supplied(self):
        found = snapshot.load([])
        self.assertFalse(found.supplied)
        self.assertEqual((found.notes, found.problem), ([], False))
        self.assertIsNone(found.get("hunt"))

    def test_an_unreadable_one_is_named_in_notes_counts_as_not_supplied_and_is_a_problem(self):
        paths = self.files(**{"a.json": doc("hunt"), "b.json": "not json"})
        found = snapshot.load(paths)
        self.assertIsNotNone(found.get("hunt"))
        self.assertTrue(found.problem)
        self.assertEqual(len(found.notes), 1)
        self.assertIn("catalogue 2 (b.json)", found.notes[0])
        self.assertNotIn("/", found.notes[0])

    def test_two_for_one_library_are_not_used_and_said(self):
        paths = self.files(**{"a.json": doc("hunt"), "b.json": doc("hunt", (("T2", H),))})
        found = snapshot.load(paths)
        self.assertIsNone(found.get("hunt"))
        self.assertTrue(found.problem)
        self.assertIn("two snapshots for hunt", " ".join(found.notes))

    def test_the_library_is_matched_without_regard_to_case(self):
        found = snapshot.load(self.files(**{"a.json": doc("Hunt")}))
        self.assertIsNotNone(found.get("hunt"))
        self.assertIsNotNone(found.get("HUNT"))

    def test_a_cut_is_a_note_and_a_problem(self):
        found = snapshot.load(self.files(**{"a.json": doc(items=[(f"T{n}", H) for n in range(model.SNAPSHOT_IDS_CAP + 2)])}))
        self.assertTrue(found.problem)
        self.assertTrue(found.cut)
        self.assertTrue(any(n.startswith("cut:") and "2" in n for n in found.notes))

    def test_skipped_items_are_a_note_and_a_problem(self):
        found = snapshot.load(self.files(**{"a.json": seal({**doc(), "items": doc()["items"] + [5]})}))
        self.assertTrue(found.problem)
        self.assertTrue(any("1 item" in n for n in found.notes))

    def test_more_than_a_hundred_files_are_cut(self):
        paths = ["nonexistent-%d.json" % n for n in range(105)]
        found = snapshot.load(paths)
        self.assertTrue(found.problem)
        self.assertTrue(any("not processed" in n for n in found.notes))
        self.assertLessEqual(len(found.notes), model.NOTE_CAP + 1)


class Staleness(unittest.TestCase):
    def proposal(self, **kw):
        base = {"affected_checked": True, "affected_id": "T1", "item_sha256": "11" * 32,
                "catalogue": {"library": "hunt", "version": "0.1.0", "content_sha256": H}}
        base.update(kw)
        return base

    def found(self, *items, library="hunt"):
        root = tmp(self)
        return snapshot.load([str(put(root, "a.json", doc(library, items)))])

    def test_the_same_item_hash_is_fresh(self):
        self.assertEqual(self.found(("T1", "11" * 32)).staleness(self.proposal())[0], "fresh")

    def test_a_different_item_hash_is_stale_with_the_design_wording(self):
        word, note = self.found(("T1", "22" * 32)).staleness(self.proposal())
        self.assertEqual((word, note), ("stale", "stale: the target content has changed since this proposal was written"))

    def test_an_item_no_longer_there_is_stale_with_the_design_wording(self):
        word, note = self.found(("T9", H)).staleness(self.proposal())
        self.assertEqual((word, note), ("stale", "stale: the item is no longer in the hunt catalogue"))

    def test_no_snapshot_for_the_library_is_not_known_never_fresh(self):
        for found in (snapshot.load([]), self.found(("T1", "11" * 32), library="clear")):
            word, note = found.staleness(self.proposal())
            self.assertEqual(word, "not-known")
            self.assertIn("not known", note)

    def test_an_unchecked_proposal_has_no_staleness(self):
        self.assertEqual(self.found().staleness(self.proposal(affected_checked=False))[0], "not-applicable")

    def test_an_id_cut_from_a_snapshot_is_not_called_gone(self):
        items = [(f"U{n}", H) for n in range(model.SNAPSHOT_IDS_CAP)] + [("T1", "11" * 32)]
        found = self.found(*items)
        word, _ = found.staleness(self.proposal(affected_id="T1", item_sha256="11" * 32))
        self.assertEqual(word, "not-known")


if __name__ == "__main__":
    unittest.main()
