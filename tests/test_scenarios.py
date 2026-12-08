"""The scenarios: invented end-to-end runs, each with 6 or more deliberate breaks the checker must refuse."""
import unittest
from unittest import mock

from learnlib import lint, scenarios
from .support import run_json


class Scenarios(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results = scenarios.run_all()

    def test_there_are_six_or_more_and_every_one_passes(self):
        self.assertGreaterEqual(len(self.results), 6)
        for result in self.results:
            with self.subTest(result["name"]):
                self.assertEqual(result["problems"], [])

    def test_each_has_six_or_more_breaks_and_all_are_refused(self):
        for result in self.results:
            with self.subTest(result["name"]):
                self.assertGreaterEqual(len(result["breaks"]), 6)
                self.assertTrue(all(b["refused"] for b in result["breaks"]))

    def test_the_breaks_the_design_names_are_all_there(self):
        every = {b["name"] for r in self.results for b in r["breaks"]}
        for word in ("drops a lesson", "edits a proposal after its decision", "two live proposals with one key",
                     "a stored state field", "a decision names a missing proposal", "a replaces cycle",
                     "a content_hash that does not recompute", "an unchecked proposal claims a catalogue"):
            self.assertTrue(any(word in name for name in every), word)

    def test_a_checker_that_refuses_nothing_fails_the_run(self):
        with mock.patch.object(lint, "check_folder", return_value=([], [])):
            result = scenarios.run_one("clear-to-hunt")
        self.assertFalse(result["ok"])
        self.assertTrue(any("did not refuse" in p for p in result["problems"]))

    def test_a_wrong_expected_state_fails_the_run(self):
        real = lint.derive_states
        with mock.patch.object(lint, "derive_states", side_effect=lambda f: {**real(f), "LRN-0001": "open"}):
            result = scenarios.run_one("clear-to-hunt")
        self.assertFalse(result["ok"])

    def test_the_command(self):
        code, found, _ = run_json(["scenarios"])
        self.assertEqual((code, found["ok"], found["data"]["failed"]), (0, True, 0))
        self.assertGreaterEqual(found["data"]["total"], 6)


if __name__ == "__main__":
    unittest.main()
