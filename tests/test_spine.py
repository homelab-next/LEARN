"""The vendored spine follows HUB's rule (HUB docs/adopting.md, section 10): the spine code is HUB's, byte for byte (import lines apart); the
registry copy is a CONSISTENT PART of HUB's (every entry the copy holds equals HUB's; HUB may hold more; an entry HUB lacks, or one that
differs, fails); `contract-17.md` is HUB's while both report the same part 17 revision and patch. No other HUB document is copied. The tests
that need HUB are skipped, with the reason printed, where HUB is not beside this repository."""
import re
import tomllib
import unittest

from learnlib.spine import phasedoc

from .support import REPO, tmp

HUB = REPO.parent / "HUB"
CODE = ("phasedoc.py", "records.py", "inputs.py", "canon.py", "text.py", "danger.py", "registry.py")
FILES = CODE + ("data/registry.toml",)
SPINE = REPO / "learnlib" / "spine"
HUB_THERE = (HUB / "hublib" / "phasedoc.py").is_file()
GONE = "HUB is not beside this repository"


def normal(text):
    """A vendored file with its import paths read as HUB writes them."""
    return re.sub(r"from (?:learnlib\.spine|hublib)(\.| import)", r"from \1", text)


def hub_part17():
    """The revision and patch of part 17 that HUB's own spine reports (read from its source, never imported)."""
    text = (HUB / "hublib" / "phasedoc.py").read_text(encoding="utf-8")
    return tuple(int(re.search(rf"^{name}\s*=\s*(\d+)", text, re.M).group(1)) for name in ("REVISION", "PATCH"))


def consistent(ours, theirs, where):
    """What in `ours` is not in `theirs` or differs. A list is CONTAINED in HUB's: a table list is matched by its `token`, a list of
    plain values by each value; `theirs` may hold more. Nested tables follow the same rule; every other value must be equal."""
    if isinstance(ours, dict) and isinstance(theirs, dict):
        out = []
        for key, value in ours.items():
            out += [f"{where}.{key} is not in HUB's"] if key not in theirs else consistent(value, theirs[key], f"{where}.{key}")
        return out
    if isinstance(ours, list) and isinstance(theirs, list):
        if all(isinstance(v, dict) and "token" in v for v in ours + theirs):
            held = {v["token"]: v for v in theirs}
            out = []
            for v in ours:
                out += [f"{where}[{v['token']}] is not in HUB's"] if v["token"] not in held else consistent(v, held[v["token"]], f"{where}[{v['token']}]")
            return out
        return [f"{where}[{v}] is not in HUB's" for v in ours if v not in theirs]
    return [] if ours == theirs else [f"{where} differs"]


def entries(path):
    return tomllib.loads(path.read_text(encoding="utf-8"))


@unittest.skipUnless(HUB_THERE, GONE)
class SpineEqualsHub(unittest.TestCase):
    def test_the_spine_code_is_hubs_import_lines_apart(self):
        for name in CODE:
            with self.subTest(name):
                self.assertEqual(normal((SPINE / name).read_text(encoding="utf-8")), normal((HUB / "hublib" / name).read_text(encoding="utf-8")))

    def test_the_registry_is_a_consistent_part_of_hubs(self):
        """HUB may hold more entries than this copy; an entry this copy holds that HUB lacks or holds differently fails."""
        ours, theirs = entries(SPINE / "data" / "registry.toml"), entries(HUB / "hublib" / "data" / "registry.toml")
        self.assertEqual(consistent(ours, theirs, "registry"), [])

    def test_a_doctored_copy_of_the_registry_fails(self):
        """The check is real: a copy with an entry HUB lacks, one that differs and one HUB no longer holds each fail; a copy with fewer
        entries than HUB's passes."""
        theirs = entries(HUB / "hublib" / "data" / "registry.toml")
        text = (SPINE / "data" / "registry.toml").read_text(encoding="utf-8")
        folder = tmp(self)
        cases = {
            "extra": (text + '\n[[module]]\ntoken = "zzz"\nname = "ZZZ"\npackage = "zzz"\ncommand = "zzz"\nlanguage = "python"\nstatus = "built"\n'
                      'title = "an entry HUB does not hold"\naliases = []\nschemas = []\n[module.kinds]\n[module.acts]\n', "is not in HUB's"),
            "item": (text.replace('schemas = ["eval-ledger/1"]', 'schemas = ["eval-ledger/1", "zzz-not-in-hub/1"]', 1), "is not in HUB's"),
            "differs": (text.replace('name = "LEARN"', 'name = "LEARNING"', 1), "differs"),
        }
        for name, (doctored, said) in cases.items():
            with self.subTest(name):
                self.assertNotEqual(doctored, text)
                path = folder / f"{name}.toml"
                path.write_text(doctored, encoding="utf-8")
                found = consistent(entries(path), theirs, "registry")
                self.assertTrue(found and all(said in line for line in found), found)
        shorter = folder / "shorter.toml"
        shorter_text = text.replace('schemas = ["improvement/1", ', 'schemas = [', 1)
        self.assertNotEqual(shorter_text, text)
        shorter.write_text(shorter_text, encoding="utf-8")
        self.assertEqual(consistent(entries(shorter), theirs, "registry"), [])
        fewer = folder / "fewer.toml"
        fewer.write_text(text[:text.index("[[module]]", text.index("[[module]]") + 1)], encoding="utf-8")
        self.assertEqual(consistent(entries(fewer), theirs, "registry"), [])

    def test_contract_17_is_hubs_while_both_report_the_same_revision_and_patch(self):
        theirs = hub_part17()
        if theirs != (phasedoc.REVISION, phasedoc.PATCH):
            self.skipTest(f"HUB reports part 17 revision {theirs[0]} patch {theirs[1]}; this copy is {phasedoc.REVISION} patch {phasedoc.PATCH}")
        self.assertEqual((REPO / "docs" / "contract-17.md").read_bytes(), (HUB / "docs" / "contract-17.md").read_bytes())


class SpineRuleWithoutHub(unittest.TestCase):
    def test_consistent_names_an_entry_hub_lacks_and_one_that_differs(self):
        self.assertEqual(consistent({"a": 1, "m": [{"token": "x", "k": 1}]}, {"a": 1, "b": 2, "m": [{"token": "x", "k": 1}, {"token": "y"}]}, "r"), [])
        self.assertEqual(consistent({"a": 1}, {"a": 2}, "r"), ["r.a differs"])
        self.assertEqual(consistent({"a": 1}, {}, "r"), ["r.a is not in HUB's"])
        self.assertEqual(consistent({"m": [{"token": "z"}]}, {"m": [{"token": "x"}]}, "r"), ["r.m[z] is not in HUB's"])
        self.assertEqual(consistent({"s": ["a", "b"]}, {"s": ["a", "b", "c"]}, "r"), [])
        self.assertEqual(consistent({"s": ["a"]}, {"s": []}, "r"), ["r.s[a] is not in HUB's"])

    def test_no_other_hub_document_is_copied(self):
        self.assertFalse((REPO / "docs" / "contract.md").exists())
        self.assertTrue((REPO / "docs" / "contract-17.md").is_file())

    def test_the_vendored_code_and_the_registry_are_present(self):
        for name in FILES:
            self.assertTrue((SPINE / name).is_file(), name)


class SpineStandsAlone(unittest.TestCase):
    def test_it_imports_the_standard_library_and_itself_only(self):
        for name in CODE:
            text = (SPINE / name).read_text(encoding="utf-8")
            for line in re.findall(r"^\s*(?:from|import) +([\w.]+)", text, re.M):
                self.assertTrue(line.startswith(".") or line.split(".")[0] in
                                {"json", "math", "os", "re", "tomllib", "hashlib", "datetime", "unicodedata", "pathlib", "getpass",
                                 "socket"}, f"{name}: {line}")

    def test_the_registry_the_spine_reads_is_hubs_as_packaged_and_nothing_is_patched(self):
        from learnlib import spine
        from learnlib.spine import registry
        self.assertIsNot(registry._default, spine.REGISTRY)
        self.assertEqual(spine.REGISTRY.modules, registry.load().modules)
        learn, eval_ = spine.REGISTRY.modules["learn"], spine.REGISTRY.modules["eval"]
        self.assertTrue({"lead", "look", "proposal"} <= set(learn["kinds"]))
        self.assertIn("improvement/1", learn["schemas"])
        self.assertIn("eval-ledger/1", eval_["schemas"])

    def test_the_spine_does_not_assign_a_global_default(self):
        text = (SPINE / "__init__.py").read_text(encoding="utf-8")
        self.assertNotIn("_default", text)
        self.assertNotIn("EXTRA", text)
