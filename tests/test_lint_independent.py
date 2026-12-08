"""The checker shares nothing with the library: it imports the standard library only, and no learnlib module."""
import ast
import sys
import unittest

from .support import REPO

LINT = REPO / "learnlib" / "lint.py"


def imported_roots(tree):
    roots = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            roots += [(a.name.split(".")[0], 0) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            roots.append(((node.module or "").split(".")[0], node.level))
    return roots


class Independent(unittest.TestCase):
    def setUp(self):
        self.tree = ast.parse(LINT.read_text(encoding="utf-8"))

    def test_only_the_standard_library_is_imported(self):
        for name, level in imported_roots(self.tree):
            with self.subTest(name):
                self.assertEqual(level, 0, "a relative import")
                self.assertIn(name, sys.stdlib_module_names)
                self.assertNotEqual(name, "learnlib")

    def test_no_import_is_hidden_in_a_call(self):
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Call):
                fn = node.func
                name = fn.id if isinstance(fn, ast.Name) else getattr(fn, "attr", "")
                self.assertNotIn(name, ("__import__", "import_module", "exec", "eval"))

    def test_it_names_no_other_module_of_the_package(self):
        for node in ast.walk(self.tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                self.assertNotRegex(node.value, r"\blearnlib\.(store|state|serve|answer|text|danger|canon|intake|analyse"
                                                r"|snapshot|propose|decide|cli|mcp|catalogue|describe|contract|model)\b")

    def test_it_runs_without_the_package_importing_any_other_module(self):
        import subprocess
        code = ("import sys; import learnlib.lint; "
                "print(sorted(m for m in sys.modules if m.startswith('learnlib.') and m != 'learnlib.lint'))")
        done = subprocess.run([sys.executable, "-B", "-c", code], cwd=str(REPO), capture_output=True, timeout=60,
                              env={"PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(REPO)})
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.decode().strip(), "[]", "importing the checker pulled in the library")


if __name__ == "__main__":
    unittest.main()
