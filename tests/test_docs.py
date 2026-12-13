"""Every command the README and docs/usage.md show runs, and says what it says it does; the README names no path of a machine."""
import re
import shlex
import unittest

from .support import REPO, run


def commands():
    text = "\n".join((REPO / name).read_text(encoding="utf-8") for name in ("README.md", "docs/usage.md"))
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

    def test_the_first_screen_says_what_it_is_and_is_not(self):
        first = " ".join((REPO / "README.md").read_text(encoding="utf-8").splitlines()[:24])
        first = " ".join(first.split())
        for words in ("takes no action", "changes nothing until a person applies it", "`accepted-stated` is a claim written in a file",
                      "usable for exercises only", "not been reviewed by a person", "authenticated decisions",
                      "review agent", "hand-off"):
            self.assertIn(words, first)

    def test_every_command_the_library_has_is_in_the_readme_or_says_why_not(self):
        from learnlib import describe
        text = (REPO / "README.md").read_text(encoding="utf-8")
        for command in describe.COMMANDS:
            self.assertIn(f"learn {command['name']}", text, command["name"])

    def test_the_design_points_file_exists(self):
        self.assertIn("Design points settled while building", (REPO / "docs" / "notes.md").read_text(encoding="utf-8"))

    def test_the_hub_contract_text_is_read_from_hub_and_not_copied(self):
        self.assertFalse((REPO / "docs" / "contract.md").exists())
        self.assertIn("HUB", (REPO / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
