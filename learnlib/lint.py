"""The independent checker of a LEARN data folder.

Written from the design (docs/design.md, its invariants L01 to L44, and the notes on it) alone. It imports the standard
library only and shares no code with the library it checks: the canonical JSON, the hashes, the one-line reading of text,
the IDs and the derived states are all stated again here.

    check_folder(path, catalogues=()) -> (problems, notes)
    derive_states(folder)            -> {id: state} for every lesson and proposal
    derive_standings(folder)         -> {decision id: standing}
    check_answer(document, folder, catalogues=()) -> problems
    python3 -m learnlib.lint --data DIR [--catalogue FILE]... [--json]

A problem is a break of something the design says plainly. A note is a point the design leaves open, an odd thing that is
not forbidden, or a stale reference: nothing a person must fix. Each line starts with the invariant it concerns (`L05`) or
with `FILE`, `SCHEMA`, `NOTE`.
Exit: 0 clean, 1 a problem, 3 only notes, 2 the folder cannot be read.
"""
import argparse
import datetime
import getpass
import hashlib
import json
import os
import re
import socket
import sys
import tempfile
import unicodedata

# ---- the design's words, stated again -------------------------------------------------------------------------------

LIBRARIES = ("hunt", "clear", "harden", "assess", "strat2task", "path", "case", "learn", "asq", "loadout", "goals",
             "plans", "publish", "detect", "dissect")
KNOWN_KINDS = ("plan-defect", "order-defect", "procedure-defect", "detection-gap", "control-gap", "comms-gap")
KNOWN_PHASES = ("hunt", "clear", "harden", "assess", "other")
SEVERITIES = ("low", "medium", "high")
PRIORITIES = ("fix", "mitigate", "monitor")
GROUP_BY = ("root-cause", "library", "phase")
DECISION_WORDS = ("accept", "reject")
LESSON_STATES = ("open", "analysed", "proposed", "rejected-stated", "accepted-stated")
PROPOSAL_STATES = ("proposed", "rejected-stated", "accepted-stated", "superseded")
TRUST_WORDS = ("skeleton", "drafted", "reviewed", "tested")
DANGER_CLASSES = ("fetch-and-run", "obscured", "instruction", "weakens-defence", "grants-access", "wipe",
                  "command-shape")
COMPUTED_KEYS = ("state", "trust_status", "stale")
TEXT_CAP = 1000
LIST_CAP = 100
GAP_CAP = 20
FILE_BYTES = 1 << 20
SNAPSHOT_ITEMS_CAP = 20000
STATED_NOTE = "stated: this decision is a claim written in a file, not an authenticated record"
STALE_DECISION_NOTE = "stale: the decision was written against a different version of the proposal"

KINDS = (("lesson", "lessons", "LRN", "learn-lesson/1"), ("proposal", "proposals", "PRP", "learn-proposal/1"),
         ("analysis", "analysis", "ANC", "learn-analysis/1"), ("decision", "decisions", "DEC", "learn-decision/1"))

GAP = {
    "phase": "phase not stated or unknown, defaulted to other",
    "library": "library token not in the known list, kept as unknown-library",
    "kind": "kind not in the known list, grouped under other",
    "no_plan": "names no plan: nothing says what it rests on",
    "stale": "stale: the plan it rests on has changed since",
    "no_cites": "cites no step, ledger line or evidence",
    "no_proposal": "proposes no change of content: it is a lesson only",
}
LESSON_FIELDS = ("source_id", "author", "library", "kind", "phase", "subject", "plan_sha256", "steps", "ledger",
                 "evidence", "lessons", "lacked", "source_proposals")
REQUIRED_TEXTS = ("source_id", "author", "library", "kind", "subject", "lessons")
GAP_FIELD_PATTERNS = ("required field missing: {f}", "wrong type: {f} is not a text, read as missing",
                      "wrong type: {f} is not a list, read as empty",
                      "wrong type: {f} is not a sha256 in lower-case hex, read as naming no plan",
                      "{f}: invisible or control characters were removed", "cut: {f} is longer than 1000 characters")
GAP_FIELD_NAMES = ("id", "author", "library", "kind", "phase", "subject", "plan_sha256", "steps", "ledger", "evidence",
                   "lessons", "lacked", "proposal", "source_id", "source_proposals")

HEX64 = re.compile(r"[0-9a-f]{64}\Z")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}\Z")
TOKEN = re.compile(r"[a-z][a-z0-9]{1,15}\Z")
ITEM_PIECES = re.compile(r"[^A-Za-z0-9._:@-]+")


class FolderUnreadable(Exception):
    """The data folder itself cannot be read (exit 2)."""


# ---- canonical JSON, hashes, the one-line reading -------------------------------------------------------------------

def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def sha(value):
    return hashlib.sha256(canonical(value).encode("utf-8")).hexdigest()


def fold_line(text, cap=TEXT_CAP):
    """Design 7.1 in the order of notes point 5: NFKC; format characters out; white space folded; other control
    characters and lone surrogates out; white space folded again; cut at the cap."""
    t = unicodedata.normalize("NFKC", text)
    t = "".join(c for c in t if unicodedata.category(c) != "Cf")
    t = " ".join(t.split())
    t = "".join(c for c in t if unicodedata.category(c) not in ("Cc", "Cs"))
    t = " ".join(t.split())
    return t[:cap]


def tok(text):
    """The key a token or a subject is matched by (design 7.1): the one-line reading, lower-cased by case folding, cut at the
    cap. A library, kind or phase is known when its key is in the design's list."""
    return fold_line(text).casefold()[:TEXT_CAP] if isinstance(text, str) else ""


def _hidden(text):
    return any(unicodedata.category(c) in ("Cc", "Cf", "Cs") for c in text)


def _isint(x):
    return isinstance(x, int) and not isinstance(x, bool)


def _isstr(x):
    return isinstance(x, str)


def _date(x):
    if not (_isstr(x) and DATE.match(x)):
        return False
    try:
        datetime.date.fromisoformat(x)
    except ValueError:
        return False
    return True


def _number(rid):
    m = re.search(r"(\d+)\Z", rid)
    return int(m.group(1)) if m else -1


def item_pieces(text):
    """Design 4.6: split at every character that is not A-Z a-z 0-9 . _ : @ -, strip one trailing dot from each piece."""
    out = []
    for piece in ITEM_PIECES.split(text):
        if piece.endswith("."):
            piece = piece[:-1]
        if piece:
            out.append(piece)
    return out


# ---- reading the folder ---------------------------------------------------------------------------------------------

class _Report:
    def __init__(self):
        self.problems = set()
        self.notes = set()

    def hard(self, code, where, message):
        self.problems.add(f"{code} {where}: {message}")

    def soft(self, where, message, code="NOTE"):
        self.notes.add(f"{code} {where}: {message}")


def _no_float(text):
    raise ValueError("a floating-point number (design: JSON types only, no float)")


def _no_constant(text):
    raise ValueError("NaN or Infinity (not JSON)")


def _pairs(pairs):
    seen = {}
    for key, value in pairs:
        if key in seen:
            raise ValueError("a key twice: " + fold_line(str(key))[:40])
        seen[key] = value
    return seen


class _Folder:
    """The records of a data folder, read as data. `recs[kind]` maps an ID to (file, record) for the first file by name."""

    def __init__(self, path, rep=None, extra=None):
        self.path = path
        self.extra = dict(extra or {})     # "folder/NAME.json" -> the text of a record not yet written
        self.rep = rep or _Report()
        self.recs = {k[0]: {} for k in KINDS}
        self.files = {k[0]: [] for k in KINDS}   # (file, id from file, record or None)
        try:
            if not os.path.isdir(path):
                raise FolderUnreadable("not a folder")
            os.listdir(path)
        except OSError as e:
            raise FolderUnreadable(e.__class__.__name__)
        found = False
        for kind, sub, prefix, schema in KINDS:
            base = os.path.join(path, sub)
            if os.path.islink(base) or (os.path.exists(base) and not os.path.isdir(base)):
                self.rep.hard("FILE", sub, "not a folder of records")
                continue
            planned = [f[len(sub) + 1:] for f in self.extra if f.startswith(sub + "/")]
            if not os.path.isdir(base) and not planned:
                continue
            found = True
            try:
                names = sorted(set(os.listdir(base) if os.path.isdir(base) else []) | set(planned))
            except OSError:
                raise FolderUnreadable(sub)
            for name in names:
                self._file(kind, sub, prefix, schema, base, name)
        if not found:
            self.rep.soft(".", "no record folder (lessons, proposals, analysis, decisions) is there")
        for kind in self.recs:
            for file, rid, rec in self.files[kind]:
                if rec is None:
                    continue
                key = rec.get("id") if _isstr(rec.get("id")) else rid
                if key in self.recs[kind]:
                    first = self.recs[kind][key][0]
                    self.rep.hard(_idcode(kind), file, f"duplicate id: {key} appears in two files ({first})")
                else:
                    self.recs[kind][key] = (file, rec)

    def _file(self, kind, sub, prefix, schema, base, name):
        file = f"{sub}/{name}"
        full = os.path.join(base, name)
        if not re.match(rf"{prefix}-\d{{4,}}\.json\Z", name):
            self.rep.soft(file, "a file that is not a record name of this folder, not read")
            return
        if file not in self.extra and (os.path.islink(full) or not os.path.isfile(full)):
            self.rep.hard("FILE", file, "not a regular file")
            return
        try:
            if file in self.extra:
                raw = self.extra[file].encode("utf-8")
                if len(raw) > FILE_BYTES:
                    self.rep.hard("FILE", file, "larger than 1 MiB")
                    return
            else:
                if os.path.getsize(full) > FILE_BYTES:
                    self.rep.hard("FILE", file, "larger than 1 MiB")
                    return
                with open(full, "rb") as fh:
                    raw = fh.read()
            text = raw.decode("utf-8")
            if text.startswith("﻿"):
                text = text[1:]
            rec = json.loads(text, object_pairs_hook=_pairs, parse_float=_no_float, parse_constant=_no_constant)
        except (OSError, ValueError, RecursionError) as e:
            self.rep.hard("FILE", file, "unreadable: " + fold_line(e.__class__.__name__ + " " + str(e))[:120])
            return
        if not isinstance(rec, dict):
            self.rep.hard("FILE", file, "not a JSON object")
            return
        self.files[kind].append((file, name[:-5], rec))
        if rec.get("schema") != schema:
            self.rep.hard("SCHEMA", file, f"schema is not {schema}")
        rid = rec.get("id")
        if rid != name[:-5]:
            self.rep.hard(_idcode(kind), file, "id does not match the file name")
        elif not re.match(rf"{prefix}-\d{{4,}}\Z", str(rid)):
            self.rep.hard(_idcode(kind), file, "id has the wrong shape")

    def ids(self, kind):
        return sorted(self.recs[kind], key=lambda i: (_number(i), i))

    def get(self, kind, rid):
        hit = self.recs[kind].get(rid)
        return hit[1] if hit else None


def _idcode(kind):
    return {"lesson": "L01", "proposal": "L02", "analysis": "L03", "decision": "L04"}[kind]


# ---- derived states (design 5.1) ------------------------------------------------------------------------------------

def _proposal_hashes(prop):
    """The hash of a proposal's canonical JSON; also over its defined keys only (a hand-added key changes nothing)."""
    known = ("schema", "id", "library", "change", "affected_id", "lesson_ids", "verification", "severity", "priority",
             "target_hash", "created", "replaces", "affected_checked", "catalogue", "item_sha256", "defaults",
             "gap_notes")
    try:
        return {sha(prop), sha({k: v for k, v in prop.items() if k in known})}
    except (ValueError, TypeError, RecursionError):
        return set()


def _replaced(fold):
    out = set()
    for pid in fold.ids("proposal"):
        target = fold.get("proposal", pid).get("replaces")
        if _isstr(target) and target != pid and target in fold.recs["proposal"]:
            out.add(target)
    return out


def _decision_key(fold, did):
    d = fold.get("decision", did)
    date = d.get("date") if _isstr(d.get("date")) and _date(d.get("date")) else ""
    return (date, _number(did))


def _valid_decisions(fold, pid):
    prop = fold.get("proposal", pid)
    hashes = _proposal_hashes(prop)
    out = []
    for did in fold.ids("decision"):
        d = fold.get("decision", did)
        if d.get("proposal") == pid and d.get("decision") in DECISION_WORDS and d.get("proposal_sha256") in hashes:
            out.append(did)
    return out


def _proposal_state(fold, pid, replaced):
    if pid in replaced:
        return "superseded"
    valid = _valid_decisions(fold, pid)
    if not valid:
        return "proposed"
    win = max(valid, key=lambda d: _decision_key(fold, d))
    return "accepted-stated" if fold.get("decision", win)["decision"] == "accept" else "rejected-stated"


def _states(fold):
    replaced = _replaced(fold)
    out = {}
    pstate = {pid: _proposal_state(fold, pid, replaced) for pid in fold.ids("proposal")}
    out.update(pstate)
    analysed = set()
    for aid in fold.ids("analysis"):
        clusters = fold.get("analysis", aid).get("clusters")
        for c in clusters if isinstance(clusters, list) else []:
            ids = c.get("lesson_ids") if isinstance(c, dict) else None
            analysed.update(i for i in (ids if isinstance(ids, list) else []) if _isstr(i))
    for lid in fold.ids("lesson"):
        got = []
        for pid in fold.ids("proposal"):
            ids = fold.get("proposal", pid).get("lesson_ids")
            if isinstance(ids, list) and lid in ids and pstate[pid] != "superseded":
                got.append(pstate[pid])
        if got:
            out[lid] = min(got, key=lambda s: ("proposed", "rejected-stated", "accepted-stated").index(s))
        elif lid in analysed:
            out[lid] = "analysed"
        else:
            out[lid] = "open"
    return out


def derive_states(folder):
    """{id: state} of every lesson (open, analysed, proposed, rejected-stated, accepted-stated) and every proposal
    (proposed, rejected-stated, accepted-stated, superseded), derived from the records alone. A folder that cannot be
    read raises FolderUnreadable."""
    return _states(_Folder(folder))


def derive_standings(folder):
    """{decision id: standing}: counts, outweighed, stale, superseded, orphan or unrecognised."""
    fold = _Folder(folder)
    replaced = _replaced(fold)
    out = {}
    for did in fold.ids("decision"):
        d = fold.get("decision", did)
        pid = d.get("proposal")
        if not _isstr(pid) or pid not in fold.recs["proposal"]:
            out[did] = "orphan"
        elif d.get("decision") not in DECISION_WORDS:
            out[did] = "unrecognised"
        elif pid in replaced:
            out[did] = "superseded"
        elif d.get("proposal_sha256") not in _proposal_hashes(fold.get("proposal", pid)):
            out[did] = "stale"
        else:
            valid = _valid_decisions(fold, pid)
            win = max(valid, key=lambda x: _decision_key(fold, x))
            out[did] = "counts" if win == did else "outweighed"
    return out


# ---- the checks over records ----------------------------------------------------------------------------------------

def _walk(value, path=""):
    """Every (path, value) leaf, strings and all, with dict keys met on the way."""
    if isinstance(value, dict):
        for k, v in value.items():
            yield from _walk(v, f"{path}.{k}" if path else str(k))
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from _walk(v, f"{path}[{i}]")
    else:
        yield path, value


def _keys(value):
    if isinstance(value, dict):
        for k, v in value.items():
            yield k
            yield from _keys(v)
    elif isinstance(value, list):
        for v in value:
            yield from _keys(v)


def _generic(rep, file, rec):
    for key in _keys(rec):
        if key in COMPUTED_KEYS:
            rep.hard("L07", file, f"holds a computed field `{key}`")
    for path, value in _walk(rec):
        if _isstr(value):
            if _hidden(value):
                rep.hard("L35", file, f"{path} holds a control or format character")
            elif fold_line(value, 10 ** 9) != value:
                rep.soft(file, f"{path} is not one folded line (design 7.1)", "L18")
            if len(value) > TEXT_CAP:
                rep.hard("L17", file, f"{path} is longer than {TEXT_CAP} characters")
        elif isinstance(value, float):
            rep.hard("L40", file, f"{path} is a floating-point number")


def _shape(rep, file, rec, spec, optional=()):
    """spec: field -> predicate over the value. A missing field or a wrong type is a problem; an unknown key a note."""
    for field, ok in spec.items():
        if field not in rec:
            rep.hard("SCHEMA", file, f"missing key `{field}`")
        elif not ok(rec[field]):
            rep.hard("SCHEMA", file, f"`{field}` has the wrong type or shape")
    for key in rec:
        if key not in spec and key not in optional and key not in COMPUTED_KEYS:
            rep.soft(file, f"unknown key `{key}`")


def _liststr(x, cap=LIST_CAP):
    return isinstance(x, list) and len(x) <= cap and all(_isstr(i) for i in x)


def _hexnull(x):
    return x is None or (_isstr(x) and bool(HEX64.match(x)))


def _vocab(words):
    return lambda x: _isstr(x) and x in words


def _hex(x):
    return _isstr(x) and bool(HEX64.match(x))


def _rows(x):
    return (isinstance(x, list) and len(x) <= LIST_CAP
            and all(isinstance(r, dict) and set(r) == {"library", "change"} and _isstr(r["library"])
                    and _isstr(r["change"]) for r in x))


def _lesson_hash_fields(rec):
    return {k: rec[k] for k in LESSON_FIELDS if k in rec}


def _check_lessons(fold, rep):
    seen_hash = {}
    for lid in fold.ids("lesson"):
        file, rec = fold.recs["lesson"][lid]
        _generic(rep, file, rec)
        spec = {"schema": _isstr, "id": _isstr, "source_id": _isstr, "author": _isstr, "library": _isstr,
                "kind": _isstr, "phase": _isstr, "subject": _isstr, "plan_sha256": _hexnull, "steps": _liststr,
                "ledger": lambda x: isinstance(x, list) and len(x) <= LIST_CAP and all(_isint(i) and i >= 1 for i in x),
                "evidence": _liststr, "lessons": _isstr, "lacked": lambda x: x is None or _isstr(x),
                "severity": _vocab(SEVERITIES), "priority": _vocab(PRIORITIES),
                "defaults": lambda x: _liststr(x, 10 ** 6), "content_hash": _hex,
                "gap_notes": lambda x: _liststr(x, GAP_CAP), "intake_date": _date, "source_proposals": _rows}
        _shape(rep, file, rec, spec)
        for field in ("steps", "ledger", "evidence", "source_proposals", "gap_notes"):
            if isinstance(rec.get(field), list) and len(rec[field]) > (GAP_CAP if field == "gap_notes" else LIST_CAP):
                rep.hard("L17" if field == "gap_notes" else "L18", file, f"`{field}` holds more entries than its cap")
        if all(k in rec for k in LESSON_FIELDS):
            try:
                if sha(_lesson_hash_fields(rec)) != rec.get("content_hash"):
                    rep.hard("L05", file, "content_hash does not recompute from the stored source fields")
            except (ValueError, TypeError):
                pass
        h = rec.get("content_hash")
        if _isstr(h):
            if h in seen_hash:
                rep.hard("L06", file, f"duplicate: content hash matches {seen_hash[h]}")
            else:
                seen_hash[h] = lid
        _lesson_gaps(rep, file, rec)


def _lesson_gaps(rep, file, rec):
    notes = rec.get("gap_notes") if _liststr(rec.get("gap_notes"), 10 ** 6) else []
    full = len(notes) >= GAP_CAP
    allowed = set(GAP.values())
    for f in GAP_FIELD_NAMES:
        for p in GAP_FIELD_PATTERNS:
            allowed.add(p.format(f=f))
    for n in notes:
        if n not in allowed:
            rep.soft(file, "a gap note whose wording the design does not give", "L32")
    named = set(notes)

    def expect(cond, text):
        if cond and text not in named and not full:
            rep.soft(file, f"expected the gap note: {text}", "L32")
        if not cond and text in named:
            rep.soft(file, f"gap note says something the record does not show: {text}", "L32")

    if all(f in rec for f in ("plan_sha256", "steps", "ledger", "evidence", "source_proposals", "kind", "library")):
        expect(rec["plan_sha256"] is None, GAP["no_plan"])
        expect(all(isinstance(rec[f], list) and not rec[f] for f in ("steps", "ledger", "evidence")), GAP["no_cites"])
        expect(isinstance(rec["source_proposals"], list) and not rec["source_proposals"], GAP["no_proposal"])
        expect(_isstr(rec["kind"]) and tok(rec["kind"]) not in KNOWN_KINDS, GAP["kind"])
        expect(_isstr(rec["library"]) and tok(rec["library"]) not in LIBRARIES, GAP["library"])
    if _isstr(rec.get("phase")) and tok(rec["phase"]) not in KNOWN_PHASES:
        rep.soft(file, "phase is not a known phase: it is read as other", "L32")
    for f in REQUIRED_TEXTS:
        v = rec.get(f)
        if _isstr(v) and not v.strip():
            if not any(n.endswith(": " + f) or (": " + f + " ") in n for n in notes):
                rep.soft(file, f"required text `{f}` is empty and no gap note names it", "L32")
    defaults = rec.get("defaults") if _liststr(rec.get("defaults"), 10 ** 6) else []
    seen = set()
    for row in defaults:
        m = re.match(r"(severity|priority): (\S+) \(default\)\Z", row)
        if m:
            if m.group(1) in seen:
                rep.soft(file, f"two default rows for {m.group(1)}", "L32")
            seen.add(m.group(1))
            if rec.get(m.group(1)) != m.group(2):
                rep.hard("L32", file, f"default row `{row}` is not the stored {m.group(1)}")
        elif row == "phase: other (default)":
            if rec.get("phase") not in ("other", None) and _isstr(rec.get("phase")):
                rep.soft(file, "default row says phase other but the stored phase is another", "L32")
        elif row == "library: unknown-library (default)":
            if _isstr(rec.get("library")) and tok(rec["library"]) in LIBRARIES:
                rep.soft(file, "default row says unknown-library but the library is a known token", "L32")
        else:
            rep.hard("L32", file, "a defaults row in a wording the design does not give")
    if _isstr(rec.get("library")) and tok(rec["library"]) not in LIBRARIES and rec["library"].strip():
        if "library: unknown-library (default)" not in defaults:
            rep.soft(file, "unknown library without its defaults row", "L32")


def _check_analyses(fold, rep):
    for aid in fold.ids("analysis"):
        file, rec = fold.recs["analysis"][aid]
        _generic(rep, file, rec)
        _shape(rep, file, rec, {"schema": _isstr, "id": _isstr, "group_by": _vocab(GROUP_BY),
                                "clusters": lambda x: isinstance(x, list), "generated": _date,
                                "suggested": lambda x: isinstance(x, bool)})
        if rec.get("suggested") is True:
            rep.soft(file, "suggested is true: stages A and B never store a model's grouping", "L14")
        clusters = rec.get("clusters")
        if not isinstance(clusters, list):
            continue
        if not clusters:
            rep.soft(file, "an analysis with no cluster")
        group = rec.get("group_by")
        seen_lessons = {}
        seen_keys = {}
        order = []
        for n, c in enumerate(clusters, 1):
            where = f"{file} cluster {n}"
            if not isinstance(c, dict):
                rep.hard("SCHEMA", where, "a cluster is not an object")
                continue
            _shape(rep, where, c, {"cluster_id": lambda x: _isstr(x) and bool(x), "key": lambda x: x is not None,
                                   "lesson_ids": _liststr, "count": _isint, "root_cause_text": _isstr})
            cid = c.get("cluster_id")
            if _isstr(cid) and cid != f"{aid}-{n:02d}":
                rep.soft(where, f"cluster_id is not {aid}-{n:02d}")
            ids = c.get("lesson_ids") if _liststr(c.get("lesson_ids")) else []
            if _isint(c.get("count")) and c["count"] != len(ids):
                rep.hard("L33", where, "count is not the number of lesson ids")
            if not ids:
                rep.soft(where, "a cluster with no lesson")
            if ids != sorted(ids, key=lambda i: (_number(i), i)):
                rep.hard("L33", where, "lesson ids are not in numerical order (design 3.4)")
            key = _cluster_key(group, c.get("key"))
            if key is None:
                rep.soft(where, "the key has a shape the design does not give for this grouping")
            else:
                order.append(key)
                if canonical(key) in seen_keys:
                    rep.hard("L33", where, "two clusters hold one key (design 3.5)")
                seen_keys[canonical(key)] = n
            for lid in ids:
                if lid in seen_lessons:
                    rep.hard("L33", where, f"{lid} is in two clusters of one analysis")
                seen_lessons[lid] = n
                lesson = fold.get("lesson", lid)
                if lesson is None:
                    rep.hard("L33", where, f"{lid} is not a stored lesson")
                elif key is not None and _lesson_key(group, lesson) != key:
                    rep.hard("L33", where, f"{lid} does not have the key of its cluster")
            if group == "root-cause" and isinstance(c.get("key"), dict) and _isstr(c.get("root_cause_text")):
                if c["root_cause_text"] != c["key"].get("kind"):
                    rep.soft(where, "root_cause_text is not the kind of the key")
        if len(order) == len(clusters) and order != sorted(order):
            rep.hard("L33", file, "clusters are not ordered by key (design 3.4)")


def _cluster_key(group, key):
    if group == "root-cause":
        if isinstance(key, dict) and set(key) == {"kind", "library", "subject"} and all(_isstr(v) for v in key.values()):
            return [key["kind"], key["library"], key["subject"]]
        return None
    return tok(key) if _isstr(key) else None


def _lesson_key(group, lesson):
    lib = tok(lesson.get("library")) if _isstr(lesson.get("library")) else None
    lib = lib if lib in LIBRARIES else "unknown-library"
    if group == "library":
        return lib
    if group == "phase":
        ph = tok(lesson.get("phase")) if _isstr(lesson.get("phase")) else None
        return ph if ph in KNOWN_PHASES else "other"
    kind = tok(lesson.get("kind")) if _isstr(lesson.get("kind")) else None
    kind = kind if kind in KNOWN_KINDS else "other"
    subject = lesson.get("subject")
    return [kind, lib, tok(subject) if _isstr(subject) else ""]


def _snapshots(catalogues, rep):
    out = {}
    for n, c in enumerate(catalogues, 1):
        label = f"catalogue {n}"
        doc = c
        if not isinstance(c, dict):
            try:
                with open(c, "rb") as fh:
                    raw = fh.read(FILE_BYTES + 1)
                if len(raw) > FILE_BYTES:
                    raise ValueError
                doc = json.loads(raw.decode("utf-8"), object_pairs_hook=_pairs, parse_float=_no_float,
                                 parse_constant=_no_constant)
            except (OSError, ValueError, TypeError, RecursionError):
                rep.soft(label, "a snapshot that is not readable: counted as not supplied")
                continue
        if (not isinstance(doc, dict) or doc.get("schema") != "library-catalogue/1" or not _isstr(doc.get("library"))
                or not TOKEN.match(doc["library"]) or not isinstance(doc.get("items"), list)):
            rep.soft(label, "a snapshot that is not a library-catalogue/1 document: counted as not supplied")
            continue
        items = {}
        for it in doc["items"][:SNAPSHOT_ITEMS_CAP]:
            if isinstance(it, dict) and _isstr(it.get("id")):
                items[it["id"]] = it.get("sha256")
        if len(doc["items"]) > SNAPSHOT_ITEMS_CAP:
            rep.soft(label, "a snapshot longer than 20,000 items was cut")
        out.setdefault(doc["library"], {"version": doc.get("version"), "content_sha256": doc.get("content_sha256"),
                                        "items": items})
    return out


def _check_proposals(fold, rep, snaps):
    live_keys = {}
    replaced = _replaced(fold)
    for pid in fold.ids("proposal"):
        file, rec = fold.recs["proposal"][pid]
        _generic(rep, file, rec)
        verification_ok = lambda x: x is None or (isinstance(x, dict) and set(x) == {"observable", "expected"}
                                                   and _isstr(x["observable"]) and _isstr(x["expected"]))
        _shape(rep, file, rec, {
            "schema": _isstr, "id": _isstr, "library": _isstr, "change": _isstr, "affected_id": _isstr,
            "lesson_ids": _liststr, "verification": verification_ok, "severity": _vocab(SEVERITIES),
            "priority": _vocab(PRIORITIES), "target_hash": _hexnull, "created": _date,
            "replaces": lambda x: x is None or _isstr(x), "affected_checked": lambda x: isinstance(x, bool),
            "catalogue": lambda x: x is None or (isinstance(x, dict) and set(x) == {"library", "version", "content_sha256"}
                                                 and _isstr(x["library"]) and _isstr(x["version"]) and _hex(x["content_sha256"])),
            "item_sha256": _hexnull}, optional=("defaults", "gap_notes"))
        lesson_ids = rec.get("lesson_ids") if _liststr(rec.get("lesson_ids")) else []
        if not lesson_ids:
            rep.soft(file, "a proposal that lists no lesson")
        if len(set(lesson_ids)) != len(lesson_ids):
            rep.soft(file, "a lesson listed twice")
        lessons = []
        for lid in lesson_ids:
            lesson = fold.get("lesson", lid)
            if lesson is None:
                rep.hard("L33", file, f"{lid} is not a stored lesson")
            else:
                lessons.append((lid, lesson))
        lib = rec.get("library")
        every_row = []
        for lid, lesson in lessons:
            rows = lesson.get("source_proposals") if _rows(lesson.get("source_proposals")) else []
            every_row += [r["change"] for r in rows if tok(r["library"]) == tok(lib)]
        for lid, lesson in lessons:
            rows = lesson.get("source_proposals") if _rows(lesson.get("source_proposals")) else []
            mine = [r for r in rows if tok(r["library"]) == tok(lib)]
            if not mine:
                rep.hard("L43", file, f"{lid} has no proposal row for library {lib}")
            elif _isstr(rec.get("change")) and rec["change"] not in [r["change"] for r in mine] \
                    and not _is_union(rec["change"], every_row):
                rep.soft(file, f"change is not the text of a row of {lid} (design 4.2)")
        if _isstr(lib) and tok(lib) not in LIBRARIES:
            defaults = rec.get("defaults") if _liststr(rec.get("defaults"), 10 ** 6) else []
            if "library: unknown-library (default)" not in defaults:
                rep.soft(file, "unknown library without its defaults row", "L32")
        _proposal_item(fold, rep, file, rec, lessons, snaps)
        target = rec.get("replaces")
        if _isstr(target):
            if target == pid:
                rep.hard("L37", file, "replaces itself")
            elif target not in fold.recs["proposal"]:
                rep.hard("L37", file, f"replaces {target}, which is not a stored proposal")
        if pid not in replaced and _isstr(lib) and _isstr(rec.get("affected_id")):
            live_keys.setdefault((tok(lib), rec["affected_id"]), []).append(pid)
    for key, ids in live_keys.items():
        if len(ids) > 1:
            rep.hard("L43", "proposals", f"{', '.join(ids)} are live and share one key (library, affected_id)")
    for pid in fold.ids("proposal"):   # a cycle of replaces
        seen, cur = set(), pid
        while True:
            nxt = fold.get("proposal", cur).get("replaces") if fold.get("proposal", cur) else None
            if not _isstr(nxt) or nxt not in fold.recs["proposal"] or nxt == cur:
                break
            if nxt in seen or nxt == pid:
                rep.hard("L37", fold.recs["proposal"][pid][0], "replaces makes a cycle")
                break
            seen.add(nxt)
            cur = nxt


def _is_union(change, rows):
    """Design 4.2: a proposal that several lessons drove has the changes of their rows, each distinct one once, joined by `; `
    and cut at the cap. True when `change` can be made so of `rows` (in any order)."""
    rows = [r for r in dict.fromkeys(rows) if r]

    def can(rest, used):
        if rest == "":
            return True
        for i, r in enumerate(rows):
            if i in used:
                continue
            if rest == r or (len(change) >= TEXT_CAP and r.startswith(rest)):
                return True
            if rest.startswith(r + "; ") and can(rest[len(r) + 2:], used | {i}):
                return True
        return False

    return bool(rows) and can(change, frozenset())


def _proposal_item(fold, rep, file, rec, lessons, snaps):
    checked, cat, item_sha = rec.get("affected_checked"), rec.get("catalogue"), rec.get("item_sha256")
    aid, lib = rec.get("affected_id"), rec.get("library")
    if checked is True:
        if not isinstance(cat, dict) or item_sha is None:
            rep.hard("L41", file, "checked, but no catalogue object or no item_sha256")
        if rec.get("target_hash") != item_sha:
            rep.hard("L41", file, "target_hash is not the item_sha256 of a checked proposal (design 4.6)")
        if isinstance(cat, dict) and not (_isstr(cat.get("library")) and _isstr(lib) and tok(cat["library"]) == tok(lib)):
            rep.hard("L41", file, "the catalogue is not the target library's")
        if _isstr(aid) and aid != ITEM_PIECES.sub("", aid):
            rep.soft(file, "a checked affected_id that holds a character an item ID is not found by", "L41")
        for lid, lesson in lessons:
            rows = lesson.get("source_proposals") if _rows(lesson.get("source_proposals")) else []
            texts = [lesson.get("subject")] + [r["change"] for r in rows if tok(r["library"]) == tok(lib)]
            if not any(_isstr(t) and aid in item_pieces(t) for t in texts):
                rep.soft(file, f"the item {aid} is named by neither the subject nor a change of {lid}: a person's --item?", "L41")
        snap = snaps.get(lib) if _isstr(lib) else None
        if snap and isinstance(cat, dict):
            same = cat.get("content_sha256") == snap["content_sha256"]
            if aid not in snap["items"]:
                if same:
                    rep.hard("L41", file, f"affected_id is not an item of the snapshot it names")
                else:
                    rep.soft(file, f"stale: the item is no longer in the {lib} catalogue", "L44")
            elif snap["items"][aid] != item_sha:
                if same:
                    rep.hard("L41", file, "item_sha256 is not the item's sha256 in the snapshot it names")
                else:
                    rep.soft(file, "stale: the target content has changed since this proposal was written", "L44")
            elif not same or cat.get("version") != snap["version"]:
                rep.soft(file, "the snapshot supplied is another one than the proposal was written against", "L44")
    elif checked is False:
        if item_sha is not None or rec.get("target_hash") is not None:
            rep.hard("L41", file, "unchecked, but item_sha256 or target_hash is not null (design 4.6)")
        explains = any(isinstance(rec.get(k), list) and rec[k] for k in ("defaults", "gap_notes"))
        if cat is not None and not explains:
            rep.hard("L42", file, "unchecked, with a catalogue object and no row that says why")
        for lid, lesson in lessons:
            subject = lesson.get("subject")
            named = (_isstr(aid) and bool(re.fullmatch(r"[A-Za-z0-9._:@-]{1,100}", aid)) and
                     any(isinstance(r, str) and r.startswith("affected item: not checked (no catalogue for")
                         for r in (rec.get("defaults") if isinstance(rec.get("defaults"), list) else [])))
            expected = tok(subject) if _isstr(subject) else None
            if expected == "":
                expected = lid.lower()      # a lesson with no subject is its own key, so such lessons never merge
            if expected is not None and _isstr(aid) and expected != aid and not named:
                rep.hard("L43", file, f"unchecked affected_id is not the folded subject of {lid}: the key differs")
        for k, pattern in (("defaults", r"(affected item: not checked \(no catalogue for [a-z0-9]+\)"
                                        r"|library: unknown-library \(default\))\Z"),
                           ("gap_notes", r"names (no item|\d+ items) of the [a-z0-9]+ catalogue(: a person must choose)?\Z")):
            for row in rec.get(k) if _liststr(rec.get(k), 10 ** 6) else []:
                if not re.match(pattern, row):
                    rep.hard("L32", file, f"a {k} row in a wording the design does not give")


def _check_decisions(fold, rep):
    replaced = _replaced(fold)
    for did in fold.ids("decision"):
        file, rec = fold.recs["decision"][did]
        _generic(rep, file, rec)
        _shape(rep, file, rec, {"schema": _isstr, "id": _isstr, "proposal": _isstr, "proposal_sha256": _hex,
                                "decision": _vocab(DECISION_WORDS), "by": lambda x: _isstr(x) and bool(x.strip()),
                                "date": _date, "reason": lambda x: x is None or _isstr(x),
                                "verification_seen": lambda x: isinstance(x, bool)})
        pid = rec.get("proposal")
        prop = fold.get("proposal", pid) if _isstr(pid) else None
        if prop is None:
            rep.hard("L34", file, f"names {pid if _isstr(pid) else 'no proposal'}, which is not a stored proposal")
        else:
            if rec.get("proposal_sha256") not in _proposal_hashes(prop):
                rep.soft(file, STALE_DECISION_NOTE, "L09")
            if rec.get("decision") == "accept" and prop.get("verification") is None:
                rep.hard("L11", file, "accepts a proposal whose verification is null")
        if rec.get("decision") == "reject" and not (_isstr(rec.get("reason")) and rec["reason"].strip()):
            rep.hard("L12", file, "a rejection without a reason")
        if rec.get("decision") == "accept":
            if rec.get("reason") is not None:
                rep.hard("L12", file, "an acceptance holds a reason (null for accept)")
            if rec.get("verification_seen") is False:
                rep.soft(file, "accepted without the verification seen", "L11")
        _ = replaced


def check_folder(path, catalogues=(), extra=None):
    """Check a data folder: returns (problems, notes), each a sorted list of one-line texts. `catalogues` are
    library-catalogue/1 files (or parsed documents); with them a checked proposal is compared with its item. A folder
    that cannot be read raises FolderUnreadable. `extra` maps "folder/NAME.json" to the text of a record not yet
    written: the folder is then checked as it would be with those records in it."""
    rep = _Report()
    fold = _Folder(path, rep, extra)
    snaps = _snapshots(list(catalogues), rep)
    _check_lessons(fold, rep)
    _check_analyses(fold, rep)
    _check_proposals(fold, rep, snaps)
    _check_decisions(fold, rep)
    return sorted(rep.problems), sorted(rep.notes)


# ---- the checks over an answer --------------------------------------------------------------------------------------

_CLOCK = re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}|\b\d{1,2}:\d{2}:\d{2}\b")
_ERROR_CODES = ("unknown-id", "unknown-section", "unknown-platform", "bad-input", "unknown-argument", "rejected",
                "incomplete", "not-built", "too-large", "rate-limited", "internal")


def _strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _strings(v)


def _dicts(value):
    if isinstance(value, dict):
        yield value
        for v in value.values():
            yield from _dicts(v)
    elif isinstance(value, list):
        for v in value:
            yield from _dicts(v)


def check_answer(document, folder, catalogues=()):
    """Problems in one `library-answer/1` document (a parsed object or its JSON text) against the folder it was made from.
    A folder that cannot be read raises FolderUnreadable."""
    problems = []
    if isinstance(document, (str, bytes)):
        try:
            document = json.loads(document, object_pairs_hook=_pairs, parse_constant=_no_constant)
        except (ValueError, RecursionError) as e:
            return [f"L28 the answer is not JSON: {fold_line(str(e))[:80]}"]
    if not isinstance(document, dict):
        return ["L28 the answer is not an object"]
    add = problems.append
    for key, ok in (("schema", lambda x: x == "library-answer/1"), ("library", lambda x: _isstr(x) and bool(x)),
                    ("version", lambda x: _isstr(x) and bool(x)), ("command", lambda x: _isstr(x) and bool(x)),
                    ("ok", lambda x: isinstance(x, bool)), ("private", lambda x: isinstance(x, bool)),
                    ("notes", lambda x: isinstance(x, list) and all(_isstr(i) for i in x)),
                    ("cut", lambda x: isinstance(x, bool))):
        if key not in document:
            add(f"L28 the envelope lacks `{key}`")
        elif not ok(document[key]):
            add(f"L28 `{key}` has the wrong type or value")
    notes = document.get("notes") if isinstance(document.get("notes"), list) else []
    notes = [n for n in notes if _isstr(n)]
    data = document.get("data")
    if document.get("ok") is True:
        if not isinstance(data, dict):
            add("L28 an answer with ok true has no `data` object")
        if "error" in document:
            add("L28 an answer with ok true holds an `error`")
    elif document.get("ok") is False:
        err = document.get("error")
        if not isinstance(err, dict) or not _isstr(err.get("code")) or not _isstr(err.get("message")):
            add("L29 an answer with ok false has no `error` with a code and a message")
        elif err["code"] not in _ERROR_CODES:
            add(f"L29 the error code `{fold_line(err['code'])[:30]}` is not one of the contract's")
        if "data" in document:
            add("L28 an answer with ok false holds `data`")
    # L30, L38: a cut is counted
    more = data.get("more") if isinstance(data, dict) else None
    if document.get("cut") is True and document.get("ok") is True and not (_isint(more) and more >= 1):
        add("L30 cut is true but data.more does not count what was left out")
    if document.get("cut") is False and _isint(more) and more > 0:
        add("L38 data.more counts left-out entries but cut is false")
    if document.get("cut") is False and any(n.lower().startswith("cut:") for n in notes):
        add("L38 a note says something was cut but cut is false")
    fold = _Folder(folder)
    states = _states(fold)
    standings = derive_standings(folder)
    texts = list(_strings(document))
    stated = False
    # L10 is about a decision shown: the words an error lists (the states a `--state` may name) show none
    shown_texts = list(_strings(data)) if document.get("ok") is True else []
    for d in _dicts(document):
        did = d.get("id")
        for key in ("state", "status"):
            val = d.get(key)
            if not _isstr(val):
                continue
            if val in ("accepted", "rejected"):
                add(f"L10 the reserved word `{val}` is shown as a state (only the -stated words are built)")
            if _isstr(did) and did in states and (val in LESSON_STATES or val in PROPOSAL_STATES):
                if val != states[did]:
                    add(f"L08 {did} is shown as {val}, derived {states[did]}")
            elif _isstr(did) and did in standings and key == "state" and val != standings[did]:
                add(f"L08 {did} is shown as {val}, derived {standings[did]}")
        for key in ("trust_status", "trust"):
            tv = d.get(key)
            word = tv.get("status") if isinstance(tv, dict) else tv
            if _isstr(word) and word in ("reviewed", "tested"):
                add(f"L13 trust is shown as {word}, which no data file can make")
            elif _isstr(word) and key == "trust_status" and word not in TRUST_WORDS:
                add("L13 a trust word that is not one of skeleton, drafted, reviewed, tested")
        if isinstance(d.get("decision"), str) and "proposal_sha256" in d and _isstr(d.get("proposal")):
            prop = fold.get("proposal", d["proposal"])
            if prop is not None and d.get("proposal_sha256") not in _proposal_hashes(prop):
                if not any("stale" in n.lower() for n in notes):
                    add("L09 a decision that does not match its proposal is shown without a stale note")
            else:
                stated = True
        if d.get("affected_checked") is True and not list(catalogues):
            if d.get("stale") is False or not any("not known" in n.lower() for n in notes):
                add("L44 a checked proposal is shown without saying its staleness is not known")
    if any(re.search(r"(accepted|rejected)-stated", t) for t in shown_texts if t not in notes):
        stated = True
    if stated and not any("stated" in n for n in notes):
        add('L10 a stated decision is shown without the word "stated" in the notes')
    names = set()
    try:
        names = {x for x in (getpass.getuser(), socket.gethostname()) if len(x) >= 4}
    except (OSError, KeyError, ImportError):
        pass
    # L36 is about the machine: the data folder and where it is, the working folder, the home and temporary folders. A text a
    # record holds (an author's word "/etc/hosts") is data that the danger screen reads, not a path the library leaked.
    where = [os.path.abspath(folder), str(folder), os.path.dirname(os.path.abspath(folder)), os.getcwd(),
             os.path.expanduser("~"), tempfile.gettempdir()]
    for t in texts:
        if _hidden(t.replace("\n", " ").replace("\t", " ")):
            add("L35 a text holds a control or format character")
        if "Traceback (most recent call last)" in t:
            add("L20 a traceback is in the answer")
        if any(len(w) > 1 and w in t for w in where):
            add("L36 a text names a path")
        if _CLOCK.search(t):
            add("L36 a text names a clock time")
        for n in names:
            if re.search(rf"(?<![\w-]){re.escape(n)}(?![\w-])", t, re.I):
                add("L36 a text names the user or the host")
        for m in re.finditer(r"\[withheld: ([^\]]*)\]", t):
            if m.group(1) not in DANGER_CLASSES:
                add("L19 a withheld placeholder names no class of the design")
    if any("[withheld:" in t for t in texts if t not in notes) and not any("withheld" in n for n in notes):
        add("L19 text was withheld but the notes do not say which field")
    return sorted(set(problems))


# ---- the command line -----------------------------------------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(prog="python3 -m learnlib.lint", add_help=True,
                                     description="Check a LEARN data folder against the design's invariants.")
    parser.add_argument("--data", required=True, metavar="DIR")
    parser.add_argument("--catalogue", action="append", default=[], metavar="FILE")
    parser.add_argument("--json", action="store_true")
    try:
        args = parser.parse_args(argv)
    except SystemExit as e:
        return 0 if e.code in (0, None) else 2
    try:
        problems, notes = check_folder(args.data, args.catalogue)
    except FolderUnreadable as e:
        out = {"ok": False, "error": "the data folder cannot be read: " + str(e), "problems": [], "notes": []}
        print(json.dumps(out, sort_keys=True) if args.json else "cannot read the data folder: " + str(e))
        return 2
    if args.json:
        print(json.dumps({"ok": not problems, "problems": problems, "notes": notes}, sort_keys=True, indent=1))
    else:
        for line in problems:
            print("problem: " + line)
        for line in notes:
            print("note: " + line)
        print(f"{len(problems)} problems, {len(notes)} notes")
    return 1 if problems else (3 if notes else 0)


if __name__ == "__main__":
    sys.exit(main())
