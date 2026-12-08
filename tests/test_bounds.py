"""The caps of the design (11.5), held in time and in size. At each cap the work is done and nothing is lost silently; one past
it, the cut is counted. Each time budget is 3 times what the work takes on a slow machine, so a slow run does not fail it but
a loop that grew too long does."""
import json
import time
import unittest

from learnlib import canon, lint
from learnlib.mcp import TEXT_CAP as MCP_TEXT, Server
from .records import lesson, put
from .support import inproc, run_json, tmp, write
from . import snapshots

TOML = '''schema = "improvement/1"
id = "B-{n}"
author = "A. Analyst"
library = "hunt"
kind = "plan-defect"
subject = "Subject number {n}"
lessons = "{lessons}"
steps = [{steps}]
'''


def improvement(n, lessons="Something was missed.", steps=""):
    return TOML.format(n=n, lessons=lessons, steps=steps)


class Timed:
    def __enter__(self):
        self.start = time.monotonic()
        return self

    def __exit__(self, *exc):
        self.seconds = time.monotonic() - self.start


class Files(unittest.TestCase):
    def files(self, root, count):
        return [str(write(root / "in", f"f{n:04d}.toml", improvement(n))) for n in range(count)]

    def test_100_files_are_taken_and_the_101st_is_counted_not_silent(self):
        root = tmp(self)
        data = tmp(self)
        paths = self.files(root, 101)
        with Timed() as took:
            code, found, _ = inproc(["intake", *paths, "--date", "2026-01-01", "--data", data])
        self.assertEqual((code, found["data"]["stored"], found["data"]["more"], found["cut"]), (3, 100, 1, True))
        self.assertIn("cut: 1 files not processed", found["notes"])
        self.assertLess(took.seconds, 3 * 15)
        with Timed() as took:
            problems, _ = lint.check_folder(str(data))
        self.assertEqual(problems, [])
        self.assertLess(took.seconds, 3 * 2)

    def test_a_text_at_the_cap_is_kept_whole_and_one_past_it_is_cut_and_said(self):
        root, data = tmp(self), tmp(self)
        at = write(root, "a.toml", improvement(1, "x" * 1000))
        past = write(root, "b.toml", improvement(2, "y" * 1001))
        code, found, _ = inproc(["intake", str(at), str(past), "--date", "2026-01-01", "--data", data])
        self.assertEqual(code, 3)
        stored = {n: json.loads((data / "lessons" / f"LRN-000{n}.json").read_text(encoding="utf-8")) for n in (1, 2)}
        self.assertEqual(len(stored[1]["lessons"]), 1000)
        self.assertEqual(len(stored[2]["lessons"]), 1000)
        self.assertEqual(stored[1]["gap_notes"], [g for g in stored[1]["gap_notes"] if not g.startswith("cut:")])
        self.assertTrue(any(g.startswith("cut: lessons") for g in stored[2]["gap_notes"]))
        self.assertTrue(found["cut"] and found["data"]["more"] >= 1)

    def test_a_list_at_100_is_kept_and_at_101_is_cut(self):
        root, data = tmp(self), tmp(self)
        hundred = write(root, "a.toml", improvement(1, steps=", ".join('"s"' for _ in range(100))))
        more = write(root, "b.toml", improvement(2, steps=", ".join('"s"' for _ in range(101))))
        inproc(["intake", str(hundred), str(more), "--date", "2026-01-01", "--data", data])
        one = json.loads((data / "lessons" / "LRN-0001.json").read_text(encoding="utf-8"))
        two = json.loads((data / "lessons" / "LRN-0002.json").read_text(encoding="utf-8"))
        self.assertEqual((len(one["steps"]), len(two["steps"])), (100, 100))
        self.assertTrue(any(g.startswith("cut: steps") for g in two["gap_notes"]))
        self.assertFalse(any(g.startswith("cut: steps") for g in one["gap_notes"]))

    def test_gap_notes_stop_at_20(self):
        root, data = tmp(self), tmp(self)
        body = 'schema = "improvement/1"\nid = "x"\nlibrary = "x"\nkind = "x"\nphase = "x"\n' + "steps = [" + ", ".join(
            '"s"' for _ in range(101)) + "]\nledger = [" + ", ".join(["0"] * 101) + "]\nevidence = [" + ", ".join(
            '"' + "z" * 1001 + '"' for _ in range(3)) + "]\n"
        code, found, _ = inproc(["intake", str(write(root, "a.toml", body)), "--date", "2026-01-01", "--data", data])
        one = json.loads((data / "lessons" / "LRN-0001.json").read_text(encoding="utf-8"))
        self.assertLessEqual(len(one["gap_notes"]), 20)
        self.assertEqual(lint.check_folder(str(data))[0], [])


class Folders(unittest.TestCase):
    def test_2000_lessons_are_listed_200_at_a_time_with_the_rest_counted(self):
        data = tmp(self)
        for n in range(1, 2001):
            put(data, lesson(n, subject=f"subject {n}"))
        with Timed() as took:
            code, found, _ = inproc(["list", "--data", data])
        self.assertEqual((len(found["data"]["items"]), found["data"]["more"], found["data"]["total"]), (200, 1800, 2000))
        self.assertLess(took.seconds, 3 * 10)

    def test_a_snapshot_of_20000_items_is_read_and_one_more_is_counted(self):
        root, data = tmp(self), tmp(self)
        put(data, lesson(1, subject="T00001"))
        found = snapshots.doc(items=[(f"T{n:05d}", "11" * 32) for n in range(20000)])
        path = write(root, "big.json", found)
        with Timed() as took:
            code, answer, _ = inproc(["gaps", "--data", data, "--catalogue", str(path)])
        self.assertEqual((code, answer["notes"]), (0, []))
        self.assertLess(took.seconds, 3 * 5)
        more = snapshots.doc(items=[(f"T{n:05d}", "11" * 32) for n in range(20001)])
        path = write(root, "bigger.json", more)
        code, answer, _ = inproc(["gaps", "--data", data, "--catalogue", str(path)])
        self.assertEqual(code, 3)
        self.assertTrue(any(n.startswith("cut:") for n in answer["notes"]), answer["notes"])


class Mcp(unittest.TestCase):
    def test_a_text_is_cut_at_the_cap(self):
        data = tmp(self)
        put(data, lesson(1, subject="s", steps=["x" * 1000] * 100, evidence=["y" * 1000] * 100))
        server = Server(str(data))
        line = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "learn_get",
                                                                                        "arguments": {"id": "LRN-0001"}}})
        with Timed() as took:
            reply = server.answer(line.encode("utf-8"))
        self.assertLessEqual(len(reply["result"]["content"][0]["text"]), MCP_TEXT + 200)
        self.assertLess(len(json.dumps(reply).encode("utf-8")), 1_000_000)
        self.assertLess(took.seconds, 3 * 2)


if __name__ == "__main__":
    unittest.main()
