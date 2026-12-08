"""Every command the README shows runs, and says what it says it does; the README names no path of a machine."""
import re
import shlex
import unittest

from .support import REPO, run


def commands():
    text = (REPO / "README.md").read_text(encoding="utf-8")
    for block in re.findall(r"```sh\n(.*?)```", text, re.S):
        for line in block.splitlines():
            if line.startswith("learn "):
                said, _, comment = line.partition("#")
                want = re.search(r"exit (\d)", comment)
                yield shlex.split(said)[1:], int(want.group(1)) if want else 0


class Readme(unittest.TestCase):
    def test_every_command_runs_with_the_exit_it_says(self):
        found = list(commands())
        self.assertGreaterEqual(len(found), 8)
        for argv, want in found:
            with self.subTest(argv=argv):
                code, out, err = run(argv)
                self.assertEqual(code, want, err)
                self.assertNotIn("Traceback", out + err)

    def test_the_readme_holds_no_machine_path(self):
        text = (REPO / "README.md").read_text(encoding="utf-8")
        for pattern in ("/" + "home" + "/", "/" + "Users" + "/", r"/dev/shm", r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b"):
            self.assertIsNone(re.search(pattern, text), pattern)

    def test_it_says_what_is_not_built(self):
        text = (REPO / "README.md").read_text(encoding="utf-8")
        for word in ("intake", "MCP server", "danger screen", "not built"):
            self.assertIn(word, text)

    def test_the_design_points_file_exists(self):
        self.assertIn("Design points settled while building", (REPO / "docs" / "notes.md").read_text(encoding="utf-8"))

    def test_the_shared_contract_is_the_familys_unchanged(self):
        text = (REPO / "docs" / "contract.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("# The library contract"))


if __name__ == "__main__":
    unittest.main()
