"""`learn check`: the independent checker as a command."""
import json
import unittest

from .support import EXAMPLES, examples_copy, run, run_json, tmp, write


class Check(unittest.TestCase):
    def test_the_examples_are_clean(self):
        code, found, _ = run_json(["check"])
        self.assertEqual((code, found["ok"], found["data"]["problems"], found["notes"]), (0, True, 0, []))
        code, out, _ = run(["check"])
        self.assertEqual((code, out.splitlines()[-1]), (0, "0 problems, 0 notes"))

    def test_a_problem_is_exit_1_and_named_with_the_reason(self):
        root = examples_copy(self)
        path = root / "lessons" / "LRN-0001.json"
        path.write_text(path.read_text(encoding="utf-8").replace('"severity": "high"', '"severity": "high", "state": "open"'),
                        encoding="utf-8")
        code, found, _ = run_json(["check", "--data", root])
        self.assertEqual((code, found["ok"], found["error"]["code"], found["private"]), (1, False, "rejected", True))
        self.assertTrue(any(p.startswith("L07") and "lessons/LRN-0001.json" in p for p in found["error"]["problems"]))
        self.assertNotIn(str(root), json.dumps(found))

    def test_only_notes_is_exit_3(self):
        root = examples_copy(self)
        write(root, "lessons/stray.json", "{}")
        code, found, _ = run_json(["check", "--data", root])
        self.assertEqual((code, found["ok"]), (3, True))
        self.assertTrue(found["notes"])

    def test_a_catalogue_makes_a_changed_item_a_note(self):
        code, found, _ = run_json(["check", "--catalogue", EXAMPLES.parent / "catalogues" / "hunt-example.json"])
        self.assertEqual(code, 3)
        self.assertTrue(any("stale" in n for n in found["notes"]))

    def test_a_folder_that_is_not_there_is_exit_2(self):
        code, found, _ = run_json(["check", "--data", tmp(self) / "none"])
        self.assertEqual((code, found["error"]["code"]), (2, "bad-input"))


if __name__ == "__main__":
    unittest.main()
