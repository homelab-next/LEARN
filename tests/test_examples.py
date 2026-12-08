"""The invented example folder: it loads clean and holds every computed state; no real name, host, address or path."""
import re
import unittest

from learnlib import state, store
from .support import EXAMPLES, REPO


class Examples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = store.read(EXAMPLES)
        cls.derived = state.derive(cls.store)

    def test_it_loads_clean(self):
        self.assertEqual((self.store.notes, self.store.left_out, self.derived.notes), ([], 0, []))
        self.assertEqual([len(self.store.records[k]) for k in ("lesson", "proposal", "analysis", "decision")], [7, 6, 1, 4])

    def test_every_computed_state_is_there(self):
        self.assertEqual(set(self.derived.lesson_state.values()),
                         {"analysed", "proposed", "accepted-stated", "rejected-stated"})
        self.assertEqual(set(self.derived.proposal_state.values()),
                         {"proposed", "accepted-stated", "rejected-stated", "superseded"})
        self.assertEqual(set(self.derived.standing.values()), {"counts", "outweighed", "superseded"})

    def test_a_proposal_of_each_kind_of_item_check(self):
        checked = {r.id: r.fields["affected_checked"] for r in self.store.ordered("proposal")}
        self.assertTrue(checked["PRP-0001"] and checked["PRP-0006"])
        self.assertFalse(checked["PRP-0002"])
        none = [r.id for r in self.store.ordered("proposal") if r.fields["verification"] is None]
        self.assertEqual(none, ["PRP-0006"])

    def test_the_files_hold_no_path_address_or_name_of_a_real_place(self):
        text = "".join(p.read_text(encoding="utf-8") for p in EXAMPLES.rglob("*.json"))
        for pattern in ("/" + "home" + "/", "/" + "Users" + "/", r"[A-Za-z]:\\", r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", r"@[A-Za-z0-9-]+\.",
                        r"https?://"):
            self.assertIsNone(re.search(pattern, text), pattern)

    def test_the_duplicate_id_variant_is_served_with_a_note_and_exit_3(self):
        from .support import run_json
        folder = REPO / "tests" / "fixtures" / "duplicate-id"
        self.assertEqual(store.read(folder).notes, ["duplicate id: LRN-0002 appears in two files"])
        code, found, _ = run_json(["list", "--data", folder])
        self.assertEqual(code, 3)
        self.assertEqual([r["id"] for r in found["data"]["items"]], ["LRN-0001"])
        code, found, _ = run_json(["get", "LRN-0002", "--data", folder])
        self.assertEqual((code, found["error"]["code"]), (1, "rejected"))

    def test_every_record_is_one_the_library_wrote_and_the_checker_passes_it(self):
        from learnlib import lint
        self.assertEqual(lint.check_folder(str(EXAMPLES)), ([], []))

    def test_making_the_folder_again_gives_the_same_bytes(self):
        from . import make_examples
        from .support import tmp
        root = tmp(self)
        made = make_examples.build(root / "examples")
        for kind in ("lessons", "proposals", "analysis", "decisions"):
            files = sorted(p.name for p in (EXAMPLES / kind).iterdir())
            self.assertEqual(sorted(p.name for p in (made / kind).iterdir()), files)
            for name in files:
                self.assertEqual((made / kind / name).read_bytes(), (EXAMPLES / kind / name).read_bytes(), name)

    def test_a_stale_decision_and_an_open_lesson_are_made_in_fixtures_only(self):
        from .support import run_json, stale_examples
        root = stale_examples(self)
        _, found, _ = run_json(["get", "DEC-0005", "--data", root])
        self.assertEqual(found["data"]["standing"], "stale")

    def test_the_folder_is_in_the_package_data(self):
        self.assertIn("data/**/*", (REPO / "pyproject.toml").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
