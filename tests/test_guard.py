"""Every write is checked before it is kept (task 13): the checker runs over the folder as it would be, and a hard problem the
write would bring is a refusal (exit 1, the reasons shown) with nothing written."""
import io
import json
import os
import unittest
from unittest import mock

from learnlib import canon, cli, write
from .support import REPO, examples_copy, tmp

IMPROVEMENT = REPO / "learnlib" / "data" / "improvements" / "example-1.toml"


def inproc(argv):
    """(exit code, the parsed answer) of the command run in this process."""
    out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    with mock.patch("sys.stdout", out), mock.patch("sys.stderr", io.StringIO()):
        code = cli.main([*argv, "--json"])
    out.flush()
    return code, json.loads(out.buffer.getvalue().decode("utf-8"))


def files(root):
    return sorted(os.path.join(d, f) for d, _, names in os.walk(root) for f in names)


def with_a_state(record):
    return canon.dumps({**record, "state": "accepted-stated"})


class Guard(unittest.TestCase):
    def test_a_clean_record_passes_and_a_wrong_one_is_named(self):
        root = examples_copy(self)
        clean = json.loads((root / "lessons" / "LRN-0001.json").read_text(encoding="utf-8"))
        clean = dict(clean, id="LRN-0008", subject="another subject", content_hash="0" * 64)
        with self.assertRaises(write.Refused) as caught:
            write.guard(root, [("lessons", "LRN-0008.json", canon.dumps(clean))])
        self.assertTrue(any(p.startswith("L05") for p in caught.exception.problems))
        clean["content_hash"] = canon.sha256({k: clean[k] for k in (
            "source_id", "author", "library", "kind", "phase", "subject", "plan_sha256", "steps", "ledger", "evidence",
            "lessons", "lacked", "source_proposals")})
        write.guard(root, [("lessons", "LRN-0008.json", canon.dumps(clean))])

    def test_a_problem_the_folder_already_had_is_not_this_writes(self):
        root = examples_copy(self)
        (root / "lessons" / "LRN-0003.json").write_text("{", encoding="utf-8")
        code, found = inproc(["reject", "PRP-0006", "--by", "B", "--date", "2026-03-12", "--reason", "No.", "--data", str(root)])
        self.assertIn(code, (0, 3))
        self.assertTrue(found["ok"])


class EveryCommand(unittest.TestCase):
    """A library that wrote a record the checker refuses (here: one with a stored `state`) cannot store it."""

    def refused(self, module, argv, root):
        before = files(root)
        with mock.patch(f"learnlib.{module}.dumps", with_a_state):
            code, found = inproc([*argv, "--data", str(root)])
        self.assertEqual(code, 1, found)
        self.assertEqual((found["ok"], found["error"]["code"]), (False, "rejected"))
        self.assertTrue(any(p.startswith("L07") for p in found["error"]["problems"]), found["error"]["problems"])
        self.assertEqual(files(root), before)
        self.assertNotIn(str(root), json.dumps(found))

    def test_intake(self):
        root = examples_copy(self)
        other = tmp(self) / "x.toml"
        other.write_text(IMPROVEMENT.read_text(encoding="utf-8").replace("renamed", "copied"), encoding="utf-8")
        self.refused("intake", ["intake", str(other), "--date", "2026-08-01"], root)

    def test_analyse(self):
        self.refused("analyse", ["analyse", "--by", "phase", "--date", "2026-08-01"], examples_copy(self))

    def test_propose(self):
        self.refused("propose", ["propose", "LRN-0001", "--date", "2026-08-01"], examples_copy(self))

    def test_decide(self):
        self.refused("decide", ["reject", "PRP-0006", "--by", "B", "--date", "2026-08-01", "--reason", "No."],
                     examples_copy(self))

    def test_the_same_commands_store_when_nothing_is_wrong(self):
        root = examples_copy(self)
        code, found = inproc(["propose", "LRN-0001", "--date", "2026-08-01", "--data", str(root)])
        self.assertEqual((code, found["data"]["stored"]), (0, 1))


if __name__ == "__main__":
    unittest.main()
