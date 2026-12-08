"""The store: the four kinds of record read from a data folder (design 1.6 to 1.8).

Nothing computed is stored and nothing in a file is trusted: a record is read field by field from a closed list, each field
with its type; a field that is missing or of the wrong type is read as its default and counted; a key that is not in the
list (a `state`, say) is reported and ignored. A file that cannot be read as a record of its kind, and every file of an ID
that two files hold, is left out and counted. A folder is read, never changed; no note holds a path, only a name inside the
data folder.
"""

import datetime
import json
import os
import re

from . import text
from .canon import sha256
from .model import (DECISION_WORDS, FILE_BYTES, FILES_CAP, GROUP_BY, KIND_ORDER, KINDS, PRIORITIES, SEVERITIES)

HEX = re.compile(r"[0-9a-f]{64}")
DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
UNKNOWN_SHOWN = 5

# kind -> [(field, how it is read, default)]; every field is held by a record LEARN wrote
SPECS = {
    "lesson": [
        ("source_id", "text", ""), ("author", "text", ""), ("library", "text", ""), ("kind", "text", ""),
        ("phase", "text", "other"), ("subject", "text", ""), ("plan_sha256", "hex?", None), ("steps", "list", []),
        ("ledger", "ints", []), ("evidence", "list", []), ("lessons", "text", ""), ("lacked", "text?", None),
        ("severity", ("word", SEVERITIES), "medium"), ("priority", ("word", PRIORITIES), "fix"),
        ("defaults", "list", []), ("content_hash", "text", ""), ("gap_notes", "list", []),
        ("intake_date", "date", ""), ("source_proposals", "changes", [])],
    "proposal": [
        ("library", "text", ""), ("change", "text", ""), ("affected_id", "text", ""), ("lesson_ids", "list", []),
        ("verification", "verification", None), ("severity", ("word", SEVERITIES), "medium"),
        ("priority", ("word", PRIORITIES), "fix"), ("target_hash", "hex?", None), ("created", "date", ""),
        ("replaces", "id?", None), ("affected_checked", "bool", False), ("catalogue", "catalogue", None),
        ("item_sha256", "hex?", None), ("gap_notes", "list", []), ("defaults", "list", [])],
    "analysis": [
        ("group_by", ("word", GROUP_BY), ""), ("clusters", "clusters", []), ("generated", "date", ""),
        ("suggested", "bool", False)],
    "decision": [
        ("proposal", "text", ""), ("proposal_sha256", "hex", ""), ("decision", ("word", DECISION_WORDS), ""),
        ("by", "text", ""), ("date", "date", ""), ("reason", "text?", None), ("verification_seen", "bool", False)],
}
RESERVED = ("schema", "id")
# fields a record may lack with no note: the rows of 4.6 on a proposal (a proposal written before they were stored)
OPTIONAL = (("proposal", "gap_notes"), ("proposal", "defaults"))
_PROPOSAL_ID = text.record_id("PRP")


class DataFolderError(Exception):
    """The data folder itself cannot be read."""


class _Bad(Exception):
    """A file that cannot be read as a record; the message is the reason that is said."""


def _no_constant(name):
    raise _Bad("not JSON")


def _pairs(pairs):
    found = dict(pairs)
    if len(found) != len(pairs):
        raise _Bad("a key appears twice")
    return found


def _is_date(value):
    if not isinstance(value, str) or not DATE.fullmatch(value):
        return False
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _texts(value):
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _read(how, value):
    """(the value as read, whether it was a good one)."""
    if isinstance(how, tuple):
        return (value, True) if isinstance(value, str) and value in how[1] else (None, False)
    if how == "text":
        return (value, True) if isinstance(value, str) else (None, False)
    if how == "text?":
        return (value, True) if value is None or isinstance(value, str) else (None, False)
    if how == "hex":
        return (value, True) if isinstance(value, str) and HEX.fullmatch(value) else (None, False)
    if how == "hex?":
        return (value, True) if value is None or (isinstance(value, str) and HEX.fullmatch(value)) else (None, False)
    if how == "date":
        return (value, True) if _is_date(value) else (None, False)
    if how == "bool":
        return (value, True) if isinstance(value, bool) else (None, False)
    if how == "id?":
        return (value, True) if value is None or (isinstance(value, str) and _PROPOSAL_ID.fullmatch(value)) \
            else (None, False)
    if how == "list":
        return (list(value), True) if _texts(value) else (None, False)
    if how == "ints":
        ok = isinstance(value, list) and all(type(n) is int and n >= 1 for n in value)
        return (list(value), True) if ok else (None, False)
    if how == "changes":
        ok = isinstance(value, list) and all(isinstance(row, dict) and isinstance(row.get("library"), str)
                                             and isinstance(row.get("change"), str) for row in value)
        return ([{"library": row["library"], "change": row["change"]} for row in value], True) if ok else (None, False)
    if how == "verification":
        if value is None:
            return None, True
        ok = isinstance(value, dict) and isinstance(value.get("observable"), str) and isinstance(value.get("expected"), str)
        return ({"observable": value["observable"], "expected": value["expected"]}, True) if ok else (None, False)
    if how == "catalogue":
        if value is None:
            return None, True
        ok = (isinstance(value, dict) and isinstance(value.get("library"), str) and isinstance(value.get("version"), str)
              and isinstance(value.get("content_sha256"), str) and HEX.fullmatch(value["content_sha256"]))
        return ({"library": value["library"], "version": value["version"], "content_sha256": value["content_sha256"]},
                True) if ok else (None, False)
    if how == "clusters":
        rows = []
        if not isinstance(value, list):
            return None, False
        for row in value:
            if not isinstance(row, dict):
                return None, False
            key = row.get("key")
            if isinstance(key, dict):
                good = all(isinstance(k, str) and isinstance(v, str) for k, v in key.items())
            else:
                good = isinstance(key, str) or _texts(key)
            if not (good and _texts(row.get("lesson_ids")) and isinstance(row.get("cluster_id"), str)
                    and type(row.get("count")) is int and row["count"] >= 0 and isinstance(row.get("root_cause_text"), str)):
                return None, False
            rows.append({"cluster_id": row["cluster_id"], "key": key, "lesson_ids": list(row["lesson_ids"]),
                         "count": row["count"], "root_cause_text": row["root_cause_text"]})
        return rows, True
    raise ValueError(how)


class Record:
    """One stored record: the fields it is read as (never `state`, never anything unknown) and its hash."""

    def __init__(self, kind, id, fields, sha256, file):
        self.kind, self.id, self.fields, self.sha256, self.file = kind, id, fields, sha256, file

    @property
    def number(self):
        return int(self.id.rsplit("-", 1)[1])


class Store:
    def __init__(self):
        self.records = {kind: {} for kind in KIND_ORDER}
        self.notes = []
        # files left out: unreadable, or of an ID that two files hold, or cut
        self.left_out = 0
        self.duplicates = {kind: set() for kind in KIND_ORDER}
        self.numbers = {kind: 0 for kind in KIND_ORDER}

    def ordered(self, kind):
        return sorted(self.records[kind].values(), key=lambda record: record.number)

    def get(self, kind, id):
        return self.records[kind].get(id)

    def find(self, id):
        """The record whose ID this is, whatever its kind, or None."""
        for kind in KIND_ORDER:
            if id in self.records[kind]:
                return self.records[kind][id]
        return None

    def ids(self):
        return [record.id for kind in KIND_ORDER for record in self.ordered(kind)]

    def next_id(self, kind):
        """The highest number there is, in a record or in the name of a file left out, plus one (design 1.7): a gap is kept."""
        prefix = KINDS[kind][2]
        return f"{prefix}-{self.numbers[kind] + 1:04d}"

    def _left_out(self, name, why, count=1):
        self.notes.append(f"left out: {name}: {why}")
        self.left_out += count


def _name(name):
    return text.shown(name, 100)[0]


def _load(path):
    """The parsed document of a file, or _Bad."""
    try:
        if os.path.getsize(path) > FILE_BYTES:
            raise _Bad("too large")
        with open(path, "rb") as handle:
            raw = handle.read(FILE_BYTES + 1)
    except OSError:
        raise _Bad("not readable") from None
    if len(raw) > FILE_BYTES:
        raise _Bad("too large")
    try:
        said = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise _Bad("not UTF-8") from None
    try:
        document = json.loads(said, object_pairs_hook=_pairs, parse_constant=_no_constant)
    except _Bad:
        raise
    except (ValueError, RecursionError):
        raise _Bad("not JSON") from None
    if not isinstance(document, dict):
        raise _Bad("not an object")
    return document


def _record(store, kind, folder, name, document):
    """The record a document is, or _Bad."""
    _, schema, prefix = KINDS[kind]
    known = [field for field, _, _ in SPECS[kind]] + list(RESERVED)
    if document.get("schema") != schema:
        raise _Bad(f"its schema is not {schema}")
    ident = document.get("id")
    if not isinstance(ident, str) or not text.record_id(prefix).fullmatch(ident):
        raise _Bad(f"its id is not an {prefix} id")
    try:
        digest = sha256({key: document[key] for key in known if key in document})
    except (ValueError, RecursionError):
        raise _Bad("it cannot be hashed") from None
    return ident, digest


def _fields(store, kind, ident, document):
    fields = {}
    for field, how, default in SPECS[kind]:
        if field not in document:
            if (kind, field) in OPTIONAL:
                fields[field] = default
                continue
            store.notes.append(f"missing field: {field} of {ident}, read as its default")
            fields[field] = default
            continue
        value, good = _read(how, document[field])
        if good:
            fields[field] = value
        else:
            store.notes.append(f"bad value: {field} of {ident}, read as its default")
            fields[field] = default
    if kind == "proposal" and fields["affected_checked"] and (fields["catalogue"] is None or fields["item_sha256"] is None):
        # a claim of a check that holds nothing to show for it is not believed
        store.notes.append(f"bad value: affected_checked of {ident}, read as its default")
        fields["affected_checked"] = False
    extra = sorted(key for key in document if key not in [f for f, _, _ in SPECS[kind]] + list(RESERVED))
    if extra:
        names = ", ".join(_name(key)[:40] for key in extra[:UNKNOWN_SHOWN])
        if len(extra) > UNKNOWN_SHOWN:
            names += f" and {len(extra) - UNKNOWN_SHOWN} more"
        store.notes.append(f"{len(extra)} unknown {'key' if len(extra) == 1 else 'keys'} in {ident} ignored: {names}")
    return fields


def read(root):
    """The Store of a data folder. DataFolderError where the folder itself cannot be read."""
    if not os.path.isdir(root):
        raise DataFolderError("the data folder cannot be read")
    store = Store()
    for kind in KIND_ORDER:
        folder, _, prefix = KINDS[kind]
        path = os.path.join(root, folder)
        if not os.path.lexists(path):
            continue
        if not os.path.isdir(path) or os.path.islink(path):
            store._left_out(folder, "not a folder")
            continue
        try:
            entries = sorted(os.scandir(path), key=lambda entry: entry.name)
        except OSError:
            store._left_out(folder, "not readable")
            continue
        found = {}
        for number, entry in enumerate(entries):
            if number >= FILES_CAP:
                store.notes.append(f"cut: {len(entries) - FILES_CAP} files not read in {folder}")
                store.left_out += len(entries) - FILES_CAP
                break
            label = f"{folder}/{_name(entry.name)}"
            stem = re.fullmatch(prefix + r"-([0-9]+)(?:\..*)?", entry.name)
            if stem:
                store.numbers[kind] = max(store.numbers[kind], int(stem.group(1)))
            if not entry.is_file(follow_symlinks=False):
                store._left_out(label, "not a regular file")
                continue
            if not entry.name.endswith(".json"):
                store._left_out(label, "not a .json file")
                continue
            try:
                document = _load(entry.path)
                ident, digest = _record(store, kind, folder, entry.name, document)
            except _Bad as bad:
                store._left_out(label, str(bad))
                continue
            store.numbers[kind] = max(store.numbers[kind], int(ident.rsplit("-", 1)[1]))
            found.setdefault(ident, []).append((entry.name, document, digest))
        for ident in sorted(found, key=lambda i: (int(i.rsplit("-", 1)[1]), i)):
            files = found[ident]
            if len(files) > 1:
                count = "two" if len(files) == 2 else str(len(files))
                store.notes.append(f"duplicate id: {ident} appears in {count} files")
                store.left_out += len(files)
                store.duplicates[kind].add(ident)
                continue
            name, document, digest = files[0]
            if name != f"{ident}.json":
                store.notes.append(f"file name differs from its id: {ident} in {folder}/{_name(name)}")
            store.records[kind][ident] = Record(kind, ident, _fields(store, kind, ident, document), digest,
                                                f"{folder}/{name}")
    return store
