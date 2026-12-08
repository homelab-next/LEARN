"""Analysis (design 3): the stored lessons grouped by a deterministic key, written as one `learn-analysis/1` record.

No model is used and nothing is guessed: the key of a root-cause cluster is exactly (kind, library, folded subject), of a
library cluster the library, of a phase cluster the phase. An unknown kind or phase is `other`; an unknown library is
`unknown-library`. Clusters are in the order of their keys, the lesson IDs of a cluster in the order of their numbers, so the
same lessons give the same bytes whatever order they were stored or read in. A record is written once: the same lessons
already analysed by the same grouping store nothing new, and the answer says so.
"""

from . import answer as view, contract, text, write
from .canon import canonical, dumps
from .model import (FILE_BYTES, GROUP_BY, KINDS, KNOWN_KINDS, KNOWN_PHASES, LIBRARIES, NOTE_CAP, OTHER, ROWS_CAP,
                    TEXT_CAP, UNKNOWN_LIBRARY)


def _kind(fields):
    word = text.fold(fields["kind"])
    return word if word in KNOWN_KINDS else OTHER


def _library(fields):
    word = text.fold(fields["library"])
    return word if word in LIBRARIES else UNKNOWN_LIBRARY


def _phase(fields):
    word = text.fold(fields["phase"])
    return word if word in KNOWN_PHASES else OTHER


def _subject(fields):
    return text.one_line(fields["subject"])[0].casefold()[:TEXT_CAP]


def key_of(by, fields):
    """(the sort key, the key as stored, the root_cause_text) of a lesson under a grouping."""
    if by == "root-cause":
        kind, library, subject = _kind(fields), _library(fields), _subject(fields)
        return (kind, library, subject), {"kind": kind, "library": library, "subject": subject}, kind
    word = _library(fields) if by == "library" else _phase(fields)
    return (word,), word, ""


def clusters(by, lessons):
    """The clusters of a list of lesson records under a grouping, as a list of cluster tables (without their IDs)."""
    groups = {}
    for record in sorted(lessons, key=lambda r: r.number):
        sort, key, said = key_of(by, record.fields)
        group = groups.setdefault(sort, {"key": key, "lesson_ids": [], "root_cause_text": said})
        group["lesson_ids"].append(record.id)
    return [{"key": groups[sort]["key"], "lesson_ids": groups[sort]["lesson_ids"],
             "count": len(groups[sort]["lesson_ids"]), "root_cause_text": groups[sort]["root_cause_text"]}
            for sort in sorted(groups)]


def _shape(rows):
    """What makes two analyses the same: each cluster's key and lessons, in order."""
    return [canonical([row["key"], list(row["lesson_ids"])]) for row in rows]


def run(library, root, by, date):
    """(the answer, the exit code). root is the data folder to write to, or None: then nothing is written."""
    if by not in GROUP_BY:
        return _refuse("bad-input", f"--by must be one of: {', '.join(GROUP_BY)}", library)
    if not text.is_date(date):
        return _refuse("bad-input", "date must be a real calendar date written YYYY-MM-DD", library)
    store = library.store
    if root is not None and (store.duplicates["lesson"] or store.duplicates["analysis"]):
        return _refuse("rejected", "two files hold one ID: nothing is stored until a person removes one of them", library)
    lessons = store.ordered("lesson")
    found = clusters(by, lessons)
    notes = list(library.folder_notes())
    if by == "phase":
        odd = len([r for r in lessons if text.fold(r.fields["phase"]) not in KNOWN_PHASES])
        if odd:
            notes.append(f"{odd} {'lesson has' if odd == 1 else 'lessons have'} a phase not in the known list, read as other")
    same = next((r.id for r in store.ordered("analysis")
                 if r.fields["group_by"] == by and _shape(r.fields["clusters"]) == _shape(found)), None)
    ident, stored = None, False
    if not lessons:
        notes.append("no lesson is stored: there is nothing to analyse, and nothing was stored")
    elif same:
        ident = same
        notes.append(f"unchanged: the same lessons are already analysed by this grouping in {same}, nothing new stored")
    elif root is None:
        notes.append("nothing was stored: no --data folder was given")
    else:
        ident = store.next_id("analysis")
        refusal, ident = _store(library, root, ident, by, found, date)
        if refusal:
            return refusal
        stored = True
    rows, shown = [], view.Shown()
    for number, row in enumerate(found[:ROWS_CAP], 1):
        label = "a cluster"
        rows.append({"cluster_id": f"{ident}-{number:02d}" if ident else f"new-{number:02d}", "key": view.key_line(shown, row["key"], label),
                     "count": row["count"], "lesson_ids": row["lesson_ids"][:ROWS_CAP], "root_cause_text": row["root_cause_text"]})
    more = max(0, len(found) - ROWS_CAP)
    data = {"id": ident, "group_by": by, "stored": stored, "same_as": same, "lessons": len(lessons), "total": len(found),
            "clusters": rows, "more": more}
    data["text"] = "\n".join(f"{row['cluster_id']}  {row['count']}  {row['key']}" for row in rows)
    if more:
        notes.append(f"cut: {more} clusters are not shown")
    notes += shown.notes
    notes = notes[:NOTE_CAP] + ([f"and {len(notes) - NOTE_CAP} more notes"] if len(notes) > NOTE_CAP else [])
    document = contract.answer("analyse", data, notes=notes, cut=bool(more), private=library.private)
    return document, contract.exit_of(document, library.incomplete() or bool(more))


def _store(library, root, ident, by, found, date):
    """(None, the ID it was written under) when the record is written; else (the refusal, None)."""
    number = int(ident.rsplit("-", 1)[1])
    record = {"schema": KINDS["analysis"][1], "id": ident, "group_by": by, "generated": date, "suggested": False,
              "clusters": [{"cluster_id": f"{ident}-{n:02d}", **row} for n, row in enumerate(found, 1)]}
    body = dumps(record)
    if len(body.encode("utf-8")) > FILE_BYTES:
        return _refuse("rejected", "the analysis is too large to be stored as one record", library), None
    try:
        write.guard(root, [(KINDS["analysis"][0], f"{ident}.json", body)])
        folder = write.folder(root, KINDS["analysis"][0])
        while True:
            try:
                write.once(folder, f"{ident}.json", body)
                return None, ident
            except FileExistsError:
                # the number was taken since the folder was read: the next is highest plus one
                number += 1
                ident = f"ANC-{number:04d}"
                record["id"] = ident
                for n, row in enumerate(record["clusters"], 1):
                    row["cluster_id"] = f"{ident}-{n:02d}"
                body = dumps(record)
    except write.Refused as refused:
        return _refuse("rejected", "the checker refuses what would be stored, so nothing was stored", library,
                       refused.problems), None
    except (OSError, write.FolderError):
        return _refuse("rejected", f"{ident} could not be written; nothing was stored", library), None


def _refuse(code, message, library, problems=()):
    document = contract.failure("analyse", code, message, problems=list(problems)[:20], private=library.private)
    return document, contract.exit_of(document)
