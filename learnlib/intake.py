"""Intake (design 2): `improvement/1` TOML files read as HOSTILE input and stored as `learn-lesson/1` records.

Nothing in a file is trusted. Each field is read by its own closed rule: a field of the wrong type, missing, odd or too long is
a gap note or a default (design 2.2), never a refusal and never a traceback. A file is left out only when it cannot be read as
an `improvement/1` record: it is not valid TOML, it is not a table, or it does not say `schema = "improvement/1"` (design 2.1);
and when it cannot be read at all: it is too large, is a link or not a regular file, or is not there. Each such file is named
with its reason. Duplicates are found by the hash of the content and not stored. IDs are the highest number plus one, in the
order of the sorted file names. A record is written once, whole, never over another (learnlib.write).

The library reads the files it is given and writes its own records under the data folder, and nothing else.
"""

import os
import stat
import tomllib

from . import contract, text, write
from .canon import dumps, sha256
from .model import (DEFAULT_ROWS, GAP, GAP_FIELD, GAP_NOTES_CAP, IMPROVEMENT_KEYS, IMPROVEMENT_SCHEMA, INTAKE_FILES_CAP,
                    FILE_BYTES, KINDS, KNOWN_KINDS, KNOWN_PHASES, LIBRARIES, LIST_CAP, NOTE_CAP, OTHER, PRIORITIES, ROWS_CAP,
                    SEVERITIES, TEXT_CAP, UNKNOWN_LIBRARY)
from .store import HEX

UNKNOWN_SHOWN = 5
SOURCE_FIELDS = ("source_id", "author", "library", "kind", "phase", "subject", "plan_sha256", "steps", "ledger",
                 "evidence", "lessons", "lacked", "source_proposals")


class Unreadable(Exception):
    """A file that is left out; the message is the reason that is said."""


def read_file(path, limit=FILE_BYTES):
    """The bytes of a file that is a regular file, not a link, not larger than `limit`; else Unreadable."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        raise Unreadable("is not there") from None
    except (OSError, ValueError):
        raise Unreadable("cannot be read") from None
    if stat.S_ISLNK(info.st_mode):
        raise Unreadable("is a symbolic link, which is not followed")
    if not stat.S_ISREG(info.st_mode):
        raise Unreadable("is not a regular file")
    if info.st_size > limit:
        raise Unreadable(f"is larger than {limit} bytes")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0)
    try:
        fd = os.open(path, flags)
    except OSError:
        raise Unreadable("cannot be read") from None
    try:
        # the file may have been swapped for another kind of thing since it was looked at
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise Unreadable("is not a regular file")
        with os.fdopen(fd, "rb", closefd=False) as handle:
            raw = handle.read(limit + 1)
    except OSError:
        raise Unreadable("cannot be read") from None
    finally:
        os.close(fd)
    if len(raw) > limit:
        raise Unreadable(f"is larger than {limit} bytes")
    return raw


def parse(raw):
    """The table of an improvement/1 file, or Unreadable (the three unreadable cases of design 2.1)."""
    try:
        document = tomllib.loads(raw.decode("utf-8-sig"))
    except (ValueError, RecursionError, OverflowError):
        raise Unreadable("is not valid TOML") from None
    if not isinstance(document, dict):
        raise Unreadable("is not a table")
    schema = document.get("schema")
    if not isinstance(schema, str) or schema != IMPROVEMENT_SCHEMA:
        raise Unreadable(f"does not say schema = \"{IMPROVEMENT_SCHEMA}\"")
    return document


def _plain_int(value):
    return type(value) is int and value >= 1


class Reading:
    """One improvement/1 table read field by field into the source fields of a lesson, with the gap notes and cuts."""

    def __init__(self, document):
        self.doc, self.gaps, self.cuts = document, [], []
        self.defaults = []
        s = {}
        s["source_id"] = self.text("id", True) or ""
        s["author"] = self.text("author", True) or ""
        s["library"] = self.text("library", True) or ""
        s["kind"] = self.text("kind", True) or ""
        phase = self.text("phase", False)
        s["phase"] = phase if phase and text.fold(phase) in KNOWN_PHASES else OTHER
        if not (phase and text.fold(phase) in KNOWN_PHASES):
            self.gaps.append(GAP["phase"])
            self.defaults.append(DEFAULT_ROWS["phase"])
        s["subject"] = self.text("subject", True) or ""
        s["plan_sha256"] = self.plan()
        s["steps"] = self.texts("steps")
        s["ledger"] = self.ints("ledger")
        s["evidence"] = self.texts("evidence")
        s["lessons"] = self.text("lessons", True) or ""
        s["lacked"] = self.text("lacked", False) or None
        s["source_proposals"] = self.proposals()
        self.unknown_keys()
        if s["library"] and text.fold(s["library"]) not in LIBRARIES:
            self.gaps.append(GAP["library"])
            self.defaults.append(DEFAULT_ROWS["library"])
        if s["kind"] and text.fold(s["kind"]) not in KNOWN_KINDS:
            self.gaps.append(GAP["kind"])
        if s["plan_sha256"] is None:
            self.gaps.append(GAP["no_plan"])
        if not (s["steps"] or s["ledger"] or s["evidence"]):
            self.gaps.append(GAP["no_cites"])
        if not s["source_proposals"]:
            self.gaps.append(GAP["no_proposal"])
        self.source = s
        self.content_hash = sha256(s)

    def text(self, field, required):
        """One line of a text field; None where it is absent, not a text, or empty after the reading."""
        if field not in self.doc:
            if required:
                self.gaps.append(GAP_FIELD["missing"].format(f=field))
            return None
        value = self.doc[field]
        if not isinstance(value, str):
            self.gaps.append(GAP_FIELD["not_text"].format(f=field))
            return None
        line, cut = text.one_line(value)
        if text.hides(value):
            self.gaps.append(GAP_FIELD["invisible"].format(f=field))
        if cut:
            self.gaps.append(GAP_FIELD["cut_text"].format(f=field))
            self.cuts.append(field)
        if not line and required:
            self.gaps.append(GAP_FIELD["missing"].format(f=field))
        return line or None

    def plan(self):
        if "plan_sha256" not in self.doc:
            return None
        value = self.doc["plan_sha256"]
        if isinstance(value, str) and HEX.fullmatch(value):
            return value
        self.gaps.append(GAP_FIELD["not_hash"].format(f="plan_sha256"))
        return None

    def _entries(self, field):
        """The members of a list field, or [] with a note where it is not a list."""
        if field not in self.doc:
            return []
        if not isinstance(self.doc[field], list):
            self.gaps.append(GAP_FIELD["not_list"].format(f=field))
            return []
        return self.doc[field]

    def _finish(self, field, kept, dropped, hid, cut):
        if dropped:
            self.gaps.append(f"{field}: {dropped} {'entry was' if dropped == 1 else 'entries were'} not usable and left out")
        if hid:
            self.gaps.append(GAP_FIELD["invisible"].format(f=field))
        if cut:
            self.gaps.append(f"cut: an entry of {field} is longer than {TEXT_CAP} characters")
            self.cuts.append(field)
        if len(kept) > LIST_CAP:
            self.gaps.append(f"cut: {field} has {len(kept)} entries; only {LIST_CAP} are kept")
            self.cuts.append(field)
            kept = kept[:LIST_CAP]
        return kept

    def texts(self, field):
        kept, dropped, hid, cut = [], 0, False, False
        for entry in self._entries(field):
            if not isinstance(entry, str):
                dropped += 1
                continue
            line, was_cut = text.one_line(entry)
            hid = hid or text.hides(entry)
            cut = cut or was_cut
            if line:
                kept.append(line)
            else:
                dropped += 1
        return self._finish(field, kept, dropped, hid, cut)

    def ints(self, field):
        entries = self._entries(field)
        kept = [entry for entry in entries if _plain_int(entry)]
        return self._finish(field, kept, len(entries) - len(kept), False, False)

    def proposals(self):
        kept, dropped, hid, cut, extra = [], 0, False, False, 0
        for row in self._entries("proposal"):
            if not isinstance(row, dict):
                dropped += 1
                continue
            made = {}
            for key in ("library", "change"):
                value = row.get(key)
                line, was_cut = text.one_line(value)
                hid = hid or text.hides(value)
                cut = cut or was_cut
                made[key] = line
            extra += len([key for key in row if key not in ("library", "change")])
            if made["library"] and made["change"]:
                kept.append(made)
            else:
                dropped += 1
        if extra:
            self.gaps.append(f"proposal: {extra} unknown {'key' if extra == 1 else 'keys'} ignored")
        return self._finish("proposal", kept, dropped, hid, cut)

    def unknown_keys(self):
        extra = sorted(key for key in self.doc if key not in IMPROVEMENT_KEYS)
        if extra:
            names = ", ".join(text.one_line(key, 40)[0] for key in extra[:UNKNOWN_SHOWN])
            if len(extra) > UNKNOWN_SHOWN:
                names += f" and {len(extra) - UNKNOWN_SHOWN} more"
            self.gaps.append(f"{len(extra)} unknown {'key' if len(extra) == 1 else 'keys'} ignored: {names}")

    def kept_gaps(self):
        """(the gap notes a lesson holds, how many were dropped by the cap)."""
        return self.gaps[:GAP_NOTES_CAP], max(0, len(self.gaps) - GAP_NOTES_CAP)


def lesson(reading, ident, severity, priority, date):
    """The learn-lesson/1 record: the source fields as read, the words given or defaulted, and what was noted."""
    gaps, _ = reading.kept_gaps()
    defaults = []
    if severity is None:
        defaults.append(DEFAULT_ROWS["severity"].format(w="medium"))
    if priority is None:
        defaults.append(DEFAULT_ROWS["priority"].format(w="fix"))
    defaults += reading.defaults
    record = {"schema": KINDS["lesson"][1], "id": ident, **reading.source}
    record.update({"severity": severity or "medium", "priority": priority or "fix", "defaults": defaults,
                   "content_hash": reading.content_hash, "gap_notes": gaps, "intake_date": date})
    return record


def _name(path):
    base = os.path.basename(os.fspath(path).rstrip("/")) or "?"
    return text.shown_class(base, 100)


def _more(notes):
    if len(notes) <= NOTE_CAP:
        return notes
    return notes[:NOTE_CAP] + [f"and {len(notes) - NOTE_CAP} more notes"]


def run(library, root, files, severity, priority, date):
    """(the answer, the exit code). root is the data folder to write to, or None: then nothing is written and the IDs are those
    it would take."""
    if severity is not None and severity not in SEVERITIES:
        return _refuse("bad-input", f"severity must be one of: {', '.join(SEVERITIES)}", library)
    if priority is not None and priority not in PRIORITIES:
        return _refuse("bad-input", f"priority must be one of: {', '.join(PRIORITIES)}", library)
    if not text.is_date(date):
        return _refuse("bad-input", "date must be a real calendar date written YYYY-MM-DD", library)
    store = library.store
    if root is not None and store.duplicates["lesson"]:
        return _refuse("rejected", "two files hold one lesson ID: nothing is stored until a person removes one of them",
                       library)
    ordered = sorted(files, key=lambda path: (_name_key(path), os.fspath(path)))
    left = max(0, len(ordered) - INTAKE_FILES_CAP)
    ordered = ordered[:INTAKE_FILES_CAP]
    seen = {}
    for record in store.ordered("lesson"):
        seen.setdefault(record.fields["content_hash"], record.id)
    number = store.numbers["lesson"]
    rows, notes, stored, cut_notes = [], [], [], False
    plan = []
    for position, path in enumerate(ordered, 1):
        name, _, withheld = _name(path)
        if withheld:
            notes.append(f"withheld: the name of file {position} ({withheld})")
        row = {"n": position, "file": name, "result": None, "id": None, "of": None, "reason": None, "gaps": 0}
        rows.append(row)
        try:
            reading = Reading(parse(read_file(path)))
        except Unreadable as bad:
            row.update(result="unreadable", reason=str(bad))
            notes.append(f"file {position} ({name}): {bad}")
            continue
        gaps, dropped = reading.kept_gaps()
        row["gaps"] = len(gaps)
        if reading.cuts or dropped:
            cut_notes = True
            what = sorted(set(reading.cuts))
            if dropped:
                what.append(f"{dropped} gap notes")
            notes.append(f"cut: file {position} ({name}): {', '.join(what)}")
        if reading.content_hash in seen:
            row.update(result="duplicate", of=seen[reading.content_hash])
            notes.append(f"file {position} ({name}): duplicate: content hash matches {seen[reading.content_hash]}, not stored")
            continue
        number += 1
        ident = f"LRN-{number:04d}"
        plan.append((row, lesson(reading, ident, severity, priority, date)))
        seen[reading.content_hash] = ident
        stored.append(ident)
        row.update(result="stored" if root is not None else "would-store", id=ident)
    if root is not None and plan:
        try:
            write.guard(root, [(KINDS["lesson"][0], f"{rec['id']}.json", dumps(rec)) for _, rec in plan])
        except write.Refused as refused:
            return _refuse("rejected", "the checker refuses what would be stored, so nothing was stored",
                           library, refused.problems)
        top, folder, kept = number, None, []
        for row, record in plan:
            while True:
                try:
                    if folder is None:
                        folder = write.folder(root, KINDS["lesson"][0])
                    write.once(folder, f"{record['id']}.json", dumps(record))
                    break
                except FileExistsError:
                    # the number was taken since the folder was read: the next one is highest plus one
                    top += 1
                    record["id"] = f"LRN-{top:04d}"
                    row["id"] = record["id"]
                    stored[len(kept)] = record["id"]
                except (OSError, write.FolderError):
                    return _refuse("rejected", f"{record['id']} could not be written, so nothing more was stored; records "
                                   f"stored before it are kept: {', '.join(kept) or 'none'}", library)
            kept.append(record["id"])
    readable = len([row for row in rows if row["result"] != "unreadable"])
    unreadable = len(rows) - readable
    if rows and not readable:
        problems = _more([f"file {row['n']} ({row['file']}): {row['reason']}" for row in rows])
        document = contract.failure("intake", "bad-input", "no file could be read as an improvement/1 record",
                                    problems=problems, private=library.private,
                                    notes=[n for n in notes if n.startswith("withheld:")])
        return document, contract.exit_of(document)
    if left:
        notes.append(f"cut: {left} files not processed")
    if root is None:
        notes.append("nothing was stored: no --data folder was given; the IDs shown are those it would take")
    if not rows:
        notes.append("no file was given: nothing stored")
    duplicates = len([row for row in rows if row["result"] == "duplicate"])
    data = {"written": root is not None, "stored": len(stored), "duplicates": duplicates, "unreadable": unreadable,
            "total": len(rows), "files": rows[:ROWS_CAP], "more": left}
    data["text"] = _text_form(data)
    cut = bool(left) or cut_notes
    document = contract.answer("intake", data, notes=_more(notes), cut=cut, private=library.private)
    return document, contract.exit_of(document, bool(unreadable) or cut)


def _name_key(path):
    return os.path.basename(os.fspath(path).rstrip("/"))


def _text_form(data):
    lines = [f"{row['n']}  {row['file']}  {row['result']}" + (f"  {row['id']}" if row["id"] else "")
             + (f"  of {row['of']}" if row["of"] else "") + (f"  {row['reason']}" if row["reason"] else "")
             for row in data["files"]]
    verb = "stored" if data["written"] else "would store"
    lines.append(f"{verb}: {data['stored']}; duplicates: {data['duplicates']}; unreadable: {data['unreadable']}")
    return "\n".join(lines)


def _refuse(code, message, library, problems=()):
    document = contract.failure("intake", code, message, problems=list(problems)[:20], private=library.private)
    return document, contract.exit_of(document)
