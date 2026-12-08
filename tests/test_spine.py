"""The vendored spine is HUB's code, byte for byte, where HUB sits beside this repository (skipped cleanly where it does not)."""
import unittest

from .support import REPO

HUB = REPO.parent / "HUB"
FILES = ("phasedoc.py", "records.py", "inputs.py", "canon.py", "text.py", "danger.py", "registry.py", "data/registry.toml")
SPINE = REPO / "learnlib" / "spine"


@unittest.skipUnless((HUB / "hublib" / "phasedoc.py").is_file(), "HUB is not beside this repository")
class SpineEqualsHub(unittest.TestCase):
    def test_each_file_is_hubs(self):
        for name in FILES:
            with self.subTest(name):
                self.assertEqual((SPINE / name).read_bytes(), (HUB / "hublib" / name).read_bytes())

    def test_the_contract_is_hubs(self):
        self.assertEqual((REPO / "docs" / "contract-17.md").read_bytes(), (HUB / "docs" / "contract-17.md").read_bytes())


class SpineStandsAlone(unittest.TestCase):
    def test_it_imports_the_standard_library_and_itself_only(self):
        import re
        for name in FILES[:-1]:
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
