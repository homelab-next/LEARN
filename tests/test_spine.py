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

    def test_the_registry_the_spine_reads_adds_only_the_four_things_learn_needs(self):
        from learnlib import spine
        from learnlib.spine import registry
        base = registry.load()
        got = spine.REGISTRY
        self.assertIs(registry.default(), got)
        for token, module in base.modules.items():
            now = got.modules[token]
            gone = {k: v for k, v in now.items() if k not in ("schemas", "kinds")}
            self.assertEqual(gone, {k: v for k, v in module.items() if k not in ("schemas", "kinds")})
            if token not in ("learn", "eval"):
                self.assertEqual(now, module)
        self.assertEqual(set(got.modules["learn"]["kinds"]) - set(base.modules["learn"]["kinds"]), {"lead", "look"})
        self.assertIn("eval-ledger/1", got.modules["eval"]["schemas"])
        self.assertIn("improvement/1", got.modules["learn"]["schemas"])
