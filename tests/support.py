"""Helpers of the tests: temporary folders that are removed by their exact path, and a fresh process of the command."""

import atexit
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
EXAMPLES = REPO / "learnlib" / "data" / "examples"
_made = []


def place():
    """Where the test folders go: the folder TMPDIR names, else /dev/shm, else the default place."""
    return os.environ.get("TMPDIR") or ("/dev/shm" if os.path.isdir("/dev/shm") else None)


def tmp(test=None):
    """A new folder; removed by its exact path when `test` ends (else at the end of the process)."""
    path = Path(tempfile.mkdtemp(dir=place()))
    _made.append(path)
    if test is not None:
        test.addCleanup(release, path)
    return path


def release(path):
    shutil.rmtree(path, ignore_errors=True)
    if path in _made:
        _made.remove(path)


atexit.register(lambda: [release(path) for path in list(_made)])


def write(folder, name, value):
    """A JSON file `name` (a path under folder) holding value, or the bytes/text given."""
    path = Path(folder) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, bytes):
        path.write_bytes(value)
    elif isinstance(value, str):
        path.write_text(value, encoding="utf-8")
    else:
        path.write_text(json.dumps(value, indent=1, sort_keys=True), encoding="utf-8")
    return path


def inproc(argv):
    """(exit code, the parsed answer, standard error) of a command run in this process (much faster than a fresh one). The
    command is given --json; a refusal to print one is an AssertionError."""
    import io
    from unittest import mock
    from learnlib import cli
    out, err = io.TextIOWrapper(io.BytesIO(), encoding="utf-8"), io.StringIO()
    with mock.patch("sys.stdout", out), mock.patch("sys.stderr", err):
        code = cli.main([*map(str, argv), "--json"])
    out.flush()
    raw = out.buffer.getvalue().decode("utf-8")
    return code, json.loads(raw), err.getvalue()


def examples_copy(test):
    """A copy of the shipped examples in a temporary folder that is removed when the test ends."""
    root = tmp(test)
    for kind in ("lessons", "proposals", "analysis", "decisions"):
        shutil.copytree(EXAMPLES / kind, root / kind)
    return root


def stale_examples(test):
    """A copy of the examples with one decision stale, as only a hand edit can make it (the library never edits a record):
    PRP-0006 is rejected through the command, then its severity is changed in the file. DEC-0005 is that decision."""
    root = examples_copy(test)
    code, _, err = run(["reject", "PRP-0006", "--by", "B. Reviewer", "--date", "2026-03-12", "--reason", "Not now.",
                        "--data", root])
    assert code == 0, err
    path = root / "proposals" / "PRP-0006.json"
    path.write_text(path.read_text(encoding="utf-8").replace('"severity": "medium"', '"severity": "high"'), encoding="utf-8")
    return root


def run(argv, env=None, cwd=None):
    """(exit code, stdout, stderr) of a fresh process of the command."""
    base = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONPATH": str(REPO)}
    done = subprocess.run([sys.executable, "-B", "-m", "learnlib", *map(str, argv)], capture_output=True,
                          env={**base, **(env or {})}, cwd=cwd or REPO, timeout=300)
    return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")


def _after(argv, name):
    """The values of an option the command line holds."""
    return [str(argv[i + 1]) for i, a in enumerate(argv[:-1]) if a == name]


def run_json(argv, unchecked=False, **kw):
    """(exit code, the parsed answer, standard error). The answer is passed through the independent checker over the data
    folder it was made from (L08, L10, L13, L19, L20, L28 to L30, L36, L38, L44): a disagreement is a failure of the test."""
    code, out, err = run([*argv, "--json"], **kw)
    document = json.loads(out)
    if isinstance(document, dict) and document.get("schema") == "library-answer/1" and not unchecked:
        from learnlib import lint
        folder = (_after(argv, "--data") or [str(EXAMPLES)])[-1]
        catalogues = _after(argv, "--catalogue")
        for private in _after(argv, "--context"):       # the overlay's snapshots are snapshots on this read too
            found = Path(private) / "learn" / "catalogues"
            catalogues += [str(p) for p in sorted(found.glob("*.json"))] if found.is_dir() and not found.is_symlink() else []
        try:
            problems = lint.check_answer(document, folder, catalogues)
        except lint.FolderUnreadable:
            problems = []
        if problems:
            raise AssertionError("the checker disagrees with the answer of " + " ".join(map(str, argv[:2])) + ": "
                                 + "; ".join(problems[:5]))
    return code, document, err


def registry_file(folder):
    """The registry the spine reads (HUB's data and the four additions of learnlib.spine) as a TOML file, for the checkers that
    read the registry as data."""
    from learnlib import spine
    out = ["# the registry as learnlib.spine reads it"]
    for module in spine.REGISTRY.modules.values():
        out.append("\n[[module]]")
        for key in ("token", "name", "package", "command", "language", "status", "title"):
            out.append(f"{key} = {json.dumps(module[key])}")
        out.append(f"aliases = {json.dumps(module['aliases'])}")
        out.append(f"schemas = {json.dumps(module['schemas'])}")
        out.append("[module.kinds]")
        out += [f"{kind} = {json.dumps(shape)}" for kind, shape in module["kinds"].items()]
    path = Path(folder) / "registry.toml"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    return path
