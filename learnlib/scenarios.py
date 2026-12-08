"""Scenarios (design 11.4): invented end-to-end runs, each with deliberate breaks of the folder it makes.

Each folder under data/scenarios/ holds `scenario.toml` (the steps, with the exit each must give, and the states and standings
the run must end in) and the improvement files and catalogue snapshots the steps name (`@path` is relative to the scenario's
folder). A step is run in this process with `--json` and `--data` a temporary folder; its answer is passed through the
independent checker (`lint.check_answer`); at the end the states `list` shows must equal `lint.derive_states` and the folder
must check clean. Then each break below is made on a copy of the folder that run stored, and the checker must refuse it (a hard
problem of the code named), or, for an edited proposal, say the decision is stale. Nothing here reads a clock or the network.
"""

import contextlib
import copy
import io
import json
import os
import shutil
import sys
import tempfile
import tomllib

from . import contract, lint
from .canon import dumps

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "scenarios")
MIN_BREAKS = 6


def names():
    return sorted(n for n in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, n, "scenario.toml")))


# ---- breaks of a stored folder ---------------------------------------------------------------------------------------

def _files(folder, sub):
    path = os.path.join(folder, sub)
    return sorted(os.path.join(path, n) for n in os.listdir(path)) if os.path.isdir(path) else []


def _load(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def _save(path, document):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(dumps(document))


def _first(folder, sub, test=lambda d: True):
    for path in _files(folder, sub):
        document = _load(path)
        if test(document):
            return path, document
    return None, None


def _next(folder, sub, prefix):
    numbers = [int(os.path.basename(p)[4:-5]) for p in _files(folder, sub)]
    return f"{prefix}-{max(numbers or [0]) + 1:04d}"


def _drop_a_listed_lesson(folder):
    _, proposal = _first(folder, "proposals")
    if proposal is None or not proposal["lesson_ids"]:
        return False
    os.remove(os.path.join(folder, "lessons", proposal["lesson_ids"][0] + ".json"))
    return True


def _edit_after_decision(folder):
    path, decision = _first(folder, "decisions")
    if decision is None:
        return False
    target = os.path.join(folder, "proposals", decision["proposal"] + ".json")
    proposal = _load(target)
    proposal["severity"] = "low" if proposal["severity"] != "low" else "high"
    _save(target, proposal)
    return True


def _two_live_with_one_key(folder):
    path, proposal = _first(folder, "proposals")
    if proposal is None:
        return False
    ident = _next(folder, "proposals", "PRP")
    _save(os.path.join(folder, "proposals", ident + ".json"), {**proposal, "id": ident, "replaces": None})
    return True


def _stored_field(sub, key, value):
    def apply(folder):
        path, document = _first(folder, sub)
        if document is None:
            return False
        document[key] = value
        _save(path, document)
        return True
    return apply


def _decision_names_missing_proposal(folder):
    path, proposal = _first(folder, "proposals")
    if proposal is None:
        return False
    ident = _next(folder, "decisions", "DEC")
    _save(os.path.join(folder, "decisions", ident + ".json"), {
        "schema": "learn-decision/1", "id": ident, "proposal": "PRP-9999", "proposal_sha256": "0" * 64, "decision": "reject",
        "by": "R. Reviewer", "date": "2026-03-01", "reason": "Not this.", "verification_seen": False})
    return True


def _replaces_cycle(folder):
    path, proposal = _first(folder, "proposals")
    if proposal is None:
        return False
    ident = _next(folder, "proposals", "PRP")
    other = {**proposal, "id": ident, "affected_id": proposal["affected_id"] + " two", "replaces": proposal["id"]}
    _save(os.path.join(folder, "proposals", ident + ".json"), other)
    _save(path, {**proposal, "replaces": ident})
    return True


def _unchecked_claims_a_catalogue(folder):
    path, proposal = _first(folder, "proposals", lambda d: d["affected_checked"] is False)
    if proposal is None:
        return False
    proposal.update(catalogue={"library": proposal["library"], "version": "1.0.0", "content_sha256": "1" * 64},
                    gap_notes=[], defaults=[])
    _save(path, proposal)
    return True


def _checked_without_item_hash(folder):
    path, proposal = _first(folder, "proposals", lambda d: d["affected_checked"] is True)
    if proposal is None:
        return False
    proposal["item_sha256"] = None
    _save(path, proposal)
    return True


def _lesson_id_differs(folder):
    path, lesson = _first(folder, "lessons")
    if lesson is None:
        return False
    _save(path, {**lesson, "id": "LRN-9998"})
    return True


def _control_character(folder):
    path, lesson = _first(folder, "lessons")
    if lesson is None:
        return False
    _save(path, {**lesson, "lessons": lesson["lessons"] + "\x07"})
    return True


def _analysis_lists_a_missing_lesson(folder):
    path, analysis = _first(folder, "analysis")
    if analysis is None or not analysis["clusters"]:
        return False
    analysis["clusters"][0]["lesson_ids"] = analysis["clusters"][0]["lesson_ids"] + ["LRN-9999"]
    _save(path, analysis)
    return True


def _duplicate_lesson(folder):
    _, lesson = _first(folder, "lessons")
    if lesson is None:
        return False
    ident = _next(folder, "lessons", "LRN")
    _save(os.path.join(folder, "lessons", ident + ".json"), {**lesson, "id": ident})
    return True


def _unlisted_decision_word(folder):
    path, decision = _first(folder, "decisions")
    if decision is None:
        return False
    _save(path, {**decision, "decision": "accepted", "by": ""})
    return True


# name, what the checker must say, how it is made; "problem": a hard problem of that code; "note": a note of that code
BREAKS = (
    ("drops a lesson a proposal lists", "problem", "L33", _drop_a_listed_lesson),
    ("edits a proposal after its decision", "note", "L09", _edit_after_decision),
    ("two live proposals with one key", "problem", "L43", _two_live_with_one_key),
    ("a stored state field", "problem", "L07", _stored_field("lessons", "state", "accepted-stated")),
    ("a stored trust_status on a proposal", "problem", "L07", _stored_field("proposals", "trust_status", "tested")),
    ("a decision names a missing proposal", "problem", "L34", _decision_names_missing_proposal),
    ("a replaces cycle", "problem", "L37", _replaces_cycle),
    ("a content_hash that does not recompute", "problem", "L05", _stored_field("lessons", "content_hash", "0" * 64)),
    ("an unchecked proposal claims a catalogue", "problem", "L42", _unchecked_claims_a_catalogue),
    ("a checked proposal without its item hash", "problem", "L41", _checked_without_item_hash),
    ("a lesson whose id is not its file's", "problem", "L01", _lesson_id_differs),
    ("a control character in a stored text", "problem", "L35", _control_character),
    ("an analysis lists a lesson that is not stored", "problem", "L33", _analysis_lists_a_missing_lesson),
    ("two lessons with one content hash", "problem", "L06", _duplicate_lesson),
    ("a date that is not a date", "problem", "SCHEMA", _stored_field("proposals", "created", "2026-13-45")),
    ("a decision word the design does not give", "problem", "SCHEMA", _unlisted_decision_word),
)


def _refused(folder, kind, code):
    problems, notes = lint.check_folder(folder)
    return any(line.startswith(code) for line in (problems if kind == "problem" else notes))


# ---- running a scenario ----------------------------------------------------------------------------------------------

def command(argv):
    """(exit code, the parsed answer or None) of one command of the library, run in this process."""
    from . import cli
    out = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = cli.main(list(argv))
    out.flush()
    try:
        return code, json.loads(out.buffer.getvalue().decode("utf-8"))
    except ValueError:
        return code, None


def _argv(step, base, data):
    out = [os.path.join(base, a[1:]) if a.startswith("@") else a for a in step["run"]]
    return [*out, "--json", "--data", data]


def _catalogues(argv):
    return [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == "--catalogue"]


def run_one(name):
    """The result of one scenario: {name, title, steps, answers, breaks, refused, problems, ok}."""
    base = os.path.join(ROOT, name)
    with open(os.path.join(base, "scenario.toml"), "rb") as handle:
        spec = tomllib.load(handle)
    problems, answers = [], 0
    with tempfile.TemporaryDirectory() as work:
        data = os.path.join(work, "data")
        os.mkdir(data)
        for number, step in enumerate(spec["step"], 1):
            argv = _argv(step, base, data)
            code, document = command(argv)
            label = f"step {number} ({step['run'][0]})"
            if code != step["exit"]:
                problems.append(f"{label} exited {code}, expected {step['exit']}")
            if document is None:
                problems.append(f"{label} printed no answer")
                continue
            answers += 1
            for found in lint.check_answer(document, data, _catalogues(argv)):
                problems.append(f"{label}: the checker disagrees with the answer: {found}")
        found, notes = lint.check_folder(data)
        problems += [f"the stored folder does not check: {p}" for p in found]
        derived = lint.derive_states(data)
        standing = lint.derive_standings(data)
        for table, have in (("states", derived), ("standing", standing)):
            for ident, want in sorted(spec.get("expect", {}).get(table, {}).items()):
                if have.get(ident) != want:
                    problems.append(f"{ident} is {have.get(ident)}, expected {want}")
        code, listed = command(["list", "--json", "--data", data])
        for row in (listed or {}).get("data", {}).get("items", []):
            if derived.get(row["id"]) != row["state"]:
                problems.append(f"list shows {row['id']} as {row['state']}, the checker derives {derived.get(row['id'])}")
        breaks = []
        for title, kind, code_wanted, make in BREAKS:
            copy_of = os.path.join(work, "broken")
            shutil.copytree(data, copy_of)
            try:
                if not make(copy_of):
                    continue
                breaks.append({"name": title, "code": code_wanted, "refused": _refused(copy_of, kind, code_wanted)})
            finally:
                shutil.rmtree(copy_of, ignore_errors=True)
    for item in breaks:
        if not item["refused"]:
            problems.append(f"the checker did not refuse: {item['name']} ({item['code']})")
    if len(breaks) < MIN_BREAKS:
        problems.append(f"only {len(breaks)} breaks apply to this scenario, {MIN_BREAKS} are needed")
    return {"name": name, "title": spec.get("title", ""), "steps": len(spec["step"]), "answers": answers,
            "breaks": breaks, "refused": len([b for b in breaks if b["refused"]]), "problems": problems,
            "ok": not problems}


def run_all(only=None):
    return [run_one(n) for n in names() if only is None or n == only]


def answer(results, private=False):
    """(the answer, the exit code) of `learn scenarios`."""
    failed = [r for r in results if not r["ok"]]
    if failed:
        problems = [f"{r['name']}: {p}" for r in failed for p in r["problems"]][:200]
        document = contract.failure("scenarios", "rejected", f"{len(failed)} of {len(results)} scenarios failed",
                                    problems=problems, private=private)
        return document, contract.exit_of(document)
    rows = [{"name": r["name"], "title": r["title"], "steps": r["steps"], "answers_checked": r["answers"],
             "breaks": len(r["breaks"]), "refused": r["refused"]} for r in results]
    data = {"scenarios": rows, "total": len(rows), "failed": 0, "more": 0,
            "text": "\n".join(f"{r['name']}  steps {r['steps']}  breaks refused {r['refused']}/{len(r['breaks'])}"
                              for r in results)}
    document = contract.answer("scenarios", data, private=private)
    return document, contract.exit_of(document)
