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
        self.assertEqual([len(self.store.records[k]) for k in ("lesson", "proposal", "analysis", "decision")], [7, 6, 1, 5])

    def test_every_computed_state_is_there(self):
        self.assertEqual(set(self.derived.lesson_state.values()),
                         {"open", "analysed", "proposed", "accepted-stated", "rejected-stated"})
        self.assertEqual(set(self.derived.proposal_state.values()),
                         {"proposed", "accepted-stated", "rejected-stated", "superseded"})
        self.assertEqual(set(self.derived.standing.values()), {"counts", "outweighed", "stale", "superseded"})

    def test_a_proposal_of_each_kind_of_item_check(self):
        checked = {r.id: r.fields["affected_checked"] for r in self.store.ordered("proposal")}
        self.assertTrue(checked["PRP-0001"] and checked["PRP-0006"])
        self.assertFalse(checked["PRP-0002"])
        none = [r.id for r in self.store.ordered("proposal") if r.fields["verification"] is None]
        self.assertEqual(none, ["PRP-0005"])

    def test_the_files_hold_no_path_address_or_name_of_a_real_place(self):
        text = "".join(p.read_text(encoding="utf-8") for p in EXAMPLES.rglob("*.json"))
        for pattern in (r"/home/", r"/Users/", r"[A-Za-z]:\\", r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", r"@[A-Za-z0-9-]+\.",
                        r"https?://"):
            self.assertIsNone(re.search(pattern, text), pattern)

    def test_the_folder_is_in_the_package_data(self):
        self.assertIn("data/**/*", (REPO / "pyproject.toml").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
