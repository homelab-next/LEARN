"""The private overlay (task 14, design 8, L25): `learn/catalogues/<token>.json` and `learn/deciders.toml` under --context or
FAMILY_PRIVATE_DIR. It adds caution and never lowers a gate; an answer that read it is private; hostile files are read as
hostile; no path of the machine is shown."""
import json
import os
import unittest

from learnlib import canon
from .support import EXAMPLES, REPO, examples_copy, run, run_json, tmp, write

HUNT = REPO / "learnlib" / "data" / "catalogues" / "hunt-example.json"
STALE = "stale: the target content has changed since this proposal was written"


def overlay(test, *, hunt=True, deciders=None):
    """A private folder with a learn/ folder: the hunt snapshot, and a deciders file when a list of names is given."""
    root = tmp(test)
    write(root, "learn/README", "a private folder for the tests")
    if hunt:
        write(root, "learn/catalogues/hunt.json", HUNT.read_bytes())
    if deciders is not None:
        write(root, "learn/deciders.toml", "deciders = [" + ", ".join(json.dumps(n) for n in deciders) + "]\n")
    return root


def states(argv, **kw):
    code, found, _ = run_json(argv, **kw)
    return code, {r["id"]: r["state"] for r in found["data"]["items"]}, found


class Snapshots(unittest.TestCase):
    def test_a_snapshot_of_the_overlay_is_used_and_the_answer_is_private(self):
        code, _, found = states(["list", "--context", overlay(self)])
        self.assertEqual((code, found["private"]), (3, True))
        self.assertIn(f"PRP-0006: {STALE}", found["notes"])
        code, _, without = states(["list"])
        self.assertFalse(without["private"])
        self.assertNotIn(f"PRP-0006: {STALE}", without["notes"])

    def test_the_command_line_wins_for_the_same_library(self):
        # a snapshot given on the command line, whatever it holds, is the one used: the overlay's does not fill the library
        other = json.loads(HUNT.read_text(encoding="utf-8"))
        other["version"] = "9.9.9"
        other["items"] = [i for i in other["items"] if i["id"] != "T1543.003"]
        other["content_sha256"] = canon.sha256({k: v for k, v in other.items() if k != "content_sha256"})
        mine = write(tmp(self), "hunt.json", other)
        _, _, found = states(["list", "--context", overlay(self), "--catalogue", str(mine)])
        self.assertIn("PRP-0006: stale: the item is no longer in the hunt catalogue", found["notes"])
        self.assertNotIn(f"PRP-0006: {STALE}", found["notes"])

    def test_the_environment_names_the_folder_and_the_argument_wins(self):
        folder = overlay(self)
        code, out, err = run(["list", "--json"], env={"FAMILY_PRIVATE_DIR": str(folder)})
        self.assertIn(f"PRP-0006: {STALE}", json.loads(out)["notes"])
        empty = tmp(self)
        write(empty, "learn/readme", "x")
        code, out, err = run(["list", "--json", "--context", str(empty)], env={"FAMILY_PRIVATE_DIR": str(folder)})
        self.assertNotIn(f"PRP-0006: {STALE}", json.loads(out)["notes"])

    def test_only_the_learn_folder_is_read(self):
        root = tmp(self)
        write(root, "catalogues/hunt.json", HUNT.read_bytes())
        write(root, "other/learn/catalogues/hunt.json", HUNT.read_bytes())
        write(root, "deciders.toml", 'deciders = ["Nobody"]\n')
        code, _, found = states(["list", "--context", str(root)])
        self.assertTrue(any("no learn/ folder" in n for n in found["notes"]))
        self.assertNotIn(f"PRP-0006: {STALE}", found["notes"])
        code, out, _ = run(["accept", "PRP-0001", "--by", "Somebody", "--date", "2026-05-01", "--verification-seen", "--json",
                            "--context", str(root)])
        self.assertEqual(code, 3)       # the deciders.toml outside learn/ is not read: anyone may be named

    def test_describe_reads_nothing_and_stays_public(self):
        code, out, _ = run(["describe", "--json", "--context", "/nowhere/at/all"])
        self.assertEqual(code, 0)
        self.assertEqual(out, run(["describe", "--json"])[1])
        self.assertFalse(json.loads(out).get("private", False))

    def test_check_uses_the_overlay_snapshot_too(self):
        code, found, _ = run_json(["check", "--context", overlay(self)])
        self.assertEqual((code, found["private"]), (3, True))
        self.assertTrue(any("stale" in n for n in found["notes"]))


class Deciders(unittest.TestCase):
    def accept(self, root, by, ctx, *extra, data=None):
        return run_json(["accept", "PRP-0001", "--by", by, "--date", "2026-05-01", "--verification-seen", "--context", str(ctx),
                         "--data", str(data or root), *extra])

    def test_a_name_that_is_not_listed_is_refused_and_nothing_is_written(self):
        data = examples_copy(self)
        before = sorted(os.listdir(data / "decisions"))
        ctx = overlay(self, hunt=False, deciders=["B. Reviewer", "C. Reviewer"])
        code, found, _ = self.accept(data, "Somebody Else", ctx)
        self.assertEqual((code, found["error"]["code"]), (1, "rejected"))
        self.assertNotIn("Somebody", json.dumps(found))
        self.assertEqual(sorted(os.listdir(data / "decisions")), before)
        code, found, _ = run_json(["reject", "PRP-0001", "--by", "Somebody Else", "--date", "2026-05-01", "--reason", "No.",
                                   "--context", str(ctx), "--data", str(data)])
        self.assertEqual(code, 1)

    def test_a_listed_name_is_written_and_is_still_only_stated(self):
        data = examples_copy(self)
        ctx = overlay(self, hunt=False, deciders=["B. Reviewer"])
        code, found, _ = self.accept(data, "  b.  REVIEWER ", ctx)
        self.assertEqual((code, found["data"]["word"], found["data"]["stated"], found["private"]), (0, "accepted-stated", True, True))
        self.assertTrue(any(n.startswith("stated:") for n in found["notes"]))
        self.assertTrue(any("deciders list" in n and "still a claim" in n for n in found["notes"]))
        code, got, _ = run_json(["get", "PRP-0001", "--data", str(data)])
        self.assertEqual(got["data"]["state"], "accepted-stated")      # never `accepted`

    def test_no_file_means_anyone_as_before(self):
        data = examples_copy(self)
        code, found, _ = self.accept(data, "Anybody", overlay(self, hunt=False))
        self.assertEqual(code, 0)

    def test_a_hidden_character_is_not_a_listed_name(self):
        data = examples_copy(self)
        code, found, _ = self.accept(data, "B. Review​er", overlay(self, hunt=False, deciders=["B. Reviewer"]))
        self.assertEqual(code, 1)

    def test_a_file_that_cannot_be_read_names_no_one_until_it_is_fixed(self):
        data = examples_copy(self)
        ctx = tmp(self)
        write(ctx, "learn/deciders.toml", "deciders = [")
        code, found, _ = self.accept(data, "B. Reviewer", ctx)
        self.assertEqual((code, found["error"]["code"]), (1, "rejected"))
        write(ctx, "learn/deciders.toml", 'deciders = "B. Reviewer"\n')
        self.assertEqual(self.accept(data, "B. Reviewer", ctx)[0], 1)

    def test_a_list_cut_at_200_is_counted(self):
        data = examples_copy(self)
        ctx = overlay(self, hunt=False, deciders=[f"P{n}" for n in range(250)])
        code, found, _ = self.accept(data, "P3", ctx)
        self.assertEqual(code, 3)
        self.assertTrue(found["cut"])
        self.assertTrue(any(n.startswith("cut: context: 50 names") for n in found["notes"]))


class NeverLowers(unittest.TestCase):
    def test_nothing_in_the_overlay_changes_a_state_or_makes_anything_accepted(self):
        ctx = tmp(self)
        write(ctx, "learn/state.json", {"state": "accepted", "gate": "none"})
        write(ctx, "learn/deciders.toml", 'deciders = ["B. Reviewer"]\nstate = "accepted"\ngate = "none"\n')
        write(ctx, "learn/catalogues/hunt.json", HUNT.read_bytes())
        _, plain, _ = states(["list"])
        _, shown, found = states(["list", "--context", str(ctx)])
        self.assertEqual(plain, shown)
        self.assertNotIn("accepted", set(shown.values()))
        self.assertTrue(set(shown.values()) <= {"analysed", "proposed", "accepted-stated", "rejected-stated", "superseded"})

    def test_a_stale_proposal_cannot_be_made_fresh_by_the_overlay(self):
        _, _, found = states(["list", "--context", overlay(self)])
        _, got, _ = run_json(["get", "PRP-0006", "--context", str(overlay(self))])
        self.assertEqual(got["data"]["staleness"], "stale")


class Hostile(unittest.TestCase):
    def test_hostile_files_are_notes_and_no_path_is_shown(self):
        ctx = tmp(self)
        write(ctx, "learn/catalogues/not a token.json", "{}")
        write(ctx, "learn/catalogues/clear.json", HUNT.read_bytes())        # a hunt snapshot named clear
        write(ctx, "learn/catalogues/harden.json", "not json")
        write(ctx, "learn/catalogues/x | sh.json", "{}")
        write(ctx, "learn/catalogues/notes.txt", "x")
        os.symlink(HUNT, ctx / "learn" / "catalogues" / "assess.json")
        code, found, _ = run_json(["list", "--context", str(ctx)])
        text = json.dumps(found)
        self.assertEqual(code, 3)
        self.assertNotIn(str(ctx), text)
        self.assertNotIn(str(HUNT.parent), text)
        self.assertTrue(any("another library than its name says" in n for n in found["notes"]))
        self.assertTrue(any("symbolic link" in n for n in found["notes"]))
        self.assertTrue(any("[withheld:" in n and "x | sh" not in n for n in found["notes"]))

    def test_a_learn_folder_that_is_a_link_is_not_followed(self):
        real = overlay(self)
        ctx = tmp(self)
        os.symlink(real / "learn", ctx / "learn")
        code, found, _ = run_json(["list", "--context", str(ctx)])
        self.assertTrue(any("no learn/ folder" in n for n in found["notes"]))
        self.assertNotIn(f"PRP-0006: {STALE}", found["notes"])

    def test_a_huge_or_odd_deciders_file_is_a_note_not_a_crash(self):
        ctx = tmp(self)
        write(ctx, "learn/deciders.toml", b"\xff\xfe" + b"x" * 100)
        data = examples_copy(self)
        code, found, _ = run_json(["accept", "PRP-0001", "--by", "B", "--date", "2026-05-01", "--verification-seen", "--context",
                                   str(ctx), "--data", str(data)])
        self.assertEqual(code, 1)
        write(ctx, "learn/deciders.toml", b"x" * (70 * 1024))
        code, found, _ = run_json(["list", "--context", str(ctx)])
        self.assertTrue(any("deciders.toml" in n for n in found["notes"]))


class Mcp(unittest.TestCase):
    def test_the_server_reads_the_overlay_from_its_environment_only(self):
        from learnlib.mcp import Server
        from unittest import mock
        folder = overlay(self)
        with mock.patch.dict(os.environ, {"FAMILY_PRIVATE_DIR": str(folder)}):
            server = Server()
        line = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                           "params": {"name": "learn_get", "arguments": {"id": "PRP-0006"}}}).encode()
        reply = server.answer(line)["result"]["structuredContent"]
        self.assertEqual((reply["private"], reply["data"]["staleness"]), (True, "stale"))
        # no tool takes a folder or a path
        bad = json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                          "params": {"name": "learn_get", "arguments": {"id": "PRP-0006", "context": "/x"}}}).encode()
        self.assertTrue(Server().answer(bad)["result"]["isError"])


if __name__ == "__main__":
    unittest.main()
