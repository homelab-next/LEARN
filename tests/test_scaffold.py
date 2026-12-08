"""The package and the command exist; the constants of the design."""
import unittest

from learnlib import model
from .support import run


class Scaffold(unittest.TestCase):
    def test_the_constants(self):
        self.assertEqual(model.TOKEN, "learn")
        self.assertEqual(len(model.LIBRARIES), 15)
        self.assertIn("hunt", model.LIBRARIES)
        self.assertEqual(model.SEVERITIES, ("low", "medium", "high"))
        self.assertEqual(model.PRIORITIES, ("fix", "mitigate", "monitor"))
        self.assertEqual(model.TRUST_WORDS, ("skeleton", "drafted", "reviewed", "tested"))
        self.assertEqual((model.TEXT_CAP, model.LIST_CAP), (1000, 100))
        self.assertEqual(model.STATES, ("open", "analysed", "proposed", "rejected-stated", "accepted-stated"))

    def test_a_command_line_that_cannot_be_read_is_exit_2_without_a_traceback(self):
        for argv in ([], ["nosuch"], ["get"]):
            code, out, err = run(argv)
            self.assertEqual(code, 2, argv)
            self.assertNotIn("Traceback", err + out)

    def test_the_module_and_the_version(self):
        import learnlib
        self.assertRegex(learnlib.__version__, r"\d+\.\d+\.\d+")


if __name__ == "__main__":
    unittest.main()
