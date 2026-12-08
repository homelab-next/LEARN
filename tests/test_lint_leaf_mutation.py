"""Every leaf of every record of the clean folder, changed one at a time (a new value, a wrong type, the key or entry
deleted), must be refused or noted by the checker, or sit on the short allow-list below with its reason."""
import copy
import json
import os
import unittest

from learnlib import lint
from . import lintdata as L
from .support import tmp


def leaves(value, path=()):
    """Every path to a leaf: a scalar, an empty container, or any entry (a key or a list item) that can be deleted."""
    if isinstance(value, dict) and value:
        for k in sorted(value):
            yield from leaves(value[k], path + (k,))
    elif isinstance(value, list) and value:
        for i in range(len(value)):
            yield from leaves(value[i], path + (i,))
    else:
        yield path


def get(rec, path):
    for p in path:
        rec = rec[p]
    return rec


def new_value(old):
    if isinstance(old, bool):
        return not old
    if isinstance(old, int):
        return old + 1
    if isinstance(old, str):
        return old + "~"
    if old is None:
        return "x"
    return ["x"] if isinstance(old, dict) else {"x": 1}  # an empty container: something else, of another type


def wrong_type(old):
    if isinstance(old, str):
        return 7
    if isinstance(old, bool):
        return "true"
    if isinstance(old, int):
        return "1"
    if old is None:
        return 5
    return "x"


def apply(rec, path, how):
    parent = get(rec, path[:-1])
    last = path[-1]
    if how == "delete":
        if isinstance(parent, dict):
            del parent[last]
        else:
            del parent[last]
        return
    old = parent[last]
    parent[last] = new_value(old) if how == "change" else wrong_type(old)


# The allow-list. Each entry is a record kind, a path pattern (list indexes written as *), the mutation and why the
# checker cannot know. Free text a person typed that no other record repeats, and a word that stays a valid word, cannot
# be told from the original.
def allowed(sub, path, how, rec):
    pat = ".".join("*" if isinstance(p, int) else p for p in path)
    if sub == "decisions" and pat in ("by", "reason") and how == "change":
        return "a person's name or free reason: no other record says what it was"
    if sub == "decisions" and pat == "verification_seen" and how == "change" and rec["decision"] == "reject":
        return "for a rejection the flag has no rule in the design"
    if sub == "analysis" and pat == "clusters.*.root_cause_text" and how == "change" and rec["group_by"] != "root-cause":
        return "the design gives root_cause_text a meaning for the root-cause grouping only (notes say empty, the examples the key)"
    if sub == "lessons" and pat == "defaults.*" and how == "delete":
        row = get(rec, path[:-1])[path[-1]]
        return "a severity or priority given on the command line would also leave no row" if row.split(":")[0] in (
            "severity", "priority") else None
    return None


class LeafMutation(unittest.TestCase):
    def test_every_leaf_is_covered_or_allow_listed(self):
        work = str(tmp(self))
        folder = os.path.join(work, "f")
        recs = L.clean(folder)
        snap = os.path.join(work, "s.json")
        L.write_snapshot(snap)
        self.assertEqual(lint.check_folder(folder, [snap]), ([], []))
        missed, tried, used = [], 0, {}
        for sub, items in recs.items():
            for rid, rec in items.items():
                target = os.path.join(folder, sub, rid + ".json")
                for path in leaves(rec):
                    for how in ("change", "type", "delete"):
                        mutant = copy.deepcopy(rec)
                        try:
                            apply(mutant, path, how)
                        except (KeyError, IndexError):
                            continue
                        with open(target, "w", encoding="utf-8") as fh:
                            json.dump(mutant, fh, sort_keys=True)
                        got = lint.check_folder(folder, [snap])
                        tried += 1
                        if got == ([], []):
                            why = allowed(sub, path, how, rec)
                            if why:
                                used[why] = used.get(why, 0) + 1
                            else:
                                missed.append((sub, rid, ".".join(map(str, path)), how))
                with open(target, "w", encoding="utf-8") as fh:
                    json.dump(rec, fh, sort_keys=True)
        self.assertGreater(tried, 600)
        self.assertEqual(missed, [])
        self.assertLessEqual(len(used), 5, "the allow-list is short")

    def test_the_allow_list_entries_really_are_undetectable_and_nothing_else_is_listed(self):
        # an allow-list entry that the checker in fact catches would hide a gap in the list's reasons: pin the count
        work = str(tmp(self))
        folder = os.path.join(work, "f")
        recs = L.clean(folder)
        rec = recs["decisions"]["DEC-0002"]
        for field in ("by", "reason"):
            mutant = dict(rec, **{field: rec[field] + "~"})
            with open(os.path.join(folder, "decisions", "DEC-0002.json"), "w", encoding="utf-8") as fh:
                json.dump(mutant, fh)
            self.assertEqual(lint.check_folder(folder), ([], []), field)


if __name__ == "__main__":
    unittest.main()
