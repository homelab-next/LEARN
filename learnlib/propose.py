"""Proposals (design 4): the changes a lesson names, as `learn-proposal/1` records, each checked against a catalogue snapshot
where that can be shown (design 4.6).

One proposal for each key (library, affected item). A lesson's `source_proposals` rows are read one by one: the item is found by
the rule of 4.6 (an exact ID of the snapshot in the lesson's subject, else in the row's change) or named by `--item`; where no
item can be shown the key is the folded subject and the proposal says so in a gap note or a default row. A new lesson whose key
matches a live (not superseded) stored proposal does not change it: records are written once. It writes a NEW proposal that
names the old one in `replaces` and lists the union of the lessons; a checked and an unchecked proposal never merge. Without
`--data` nothing is written and the IDs shown are those it would take.
"""

import difflib
import re

from . import answer as view, contract, snapshot, text, write
from .canon import dumps
from .model import (DEFAULT_ROWS, KINDS, LIBRARIES, LIST_CAP, NOTE_CAP, PRIORITIES, ROWS_CAP, SEVERITIES, TEXT_CAP)

PIECES = re.compile(r"[^A-Za-z0-9._:@-]+")
ITEM = re.compile(r"[A-Za-z0-9._:@-]{1,100}")
PROPOSAL_ID = text.record_id("PRP")
GAP_NONE = "names no item of the {L} catalogue"
GAP_MANY = "names {N} items of the {L} catalogue: a person must choose"
NO_CATALOGUE = "affected item: not checked (no catalogue for {L})"
WRITTEN_ONCE = ("records are written once and never edited: {old} is kept as it is, and {new} replaces it and lists the "
                "union of the lessons")


class Refuse(Exception):
    def __init__(self, code, message, nearest=(), problems=()):
        super().__init__(message)
        self.code, self.nearest, self.problems = code, list(nearest), list(problems)


def pieces(value):
    """The pieces of a text that can be item IDs (design 4.6): split at every character outside the ID characters, a trailing
    `.` stripped (one)."""
    found = []
    for piece in PIECES.split(value):
        if piece.endswith("."):
            piece = piece[:-1]
        if piece:
            found.append(piece)
    return found


def matches(known, value):
    """The distinct IDs of a snapshot that a text names, exactly (same case), in the order they first appear."""
    return list(dict.fromkeys(p for p in pieces(value) if p in known))


def _subject(fields):
    """The key of an item no catalogue shows: the folded lower-case subject (as the analysis folds it)."""
    return text.one_line(fields["subject"])[0].casefold()[:TEXT_CAP]


def find(fields, row, snap, named):
    """(affected_id, checked, the item's sha256 or None, the gap note or None, the default row or None) of one row of a lesson."""
    library = text.one_line(row["library"], 100)[0]
    token = text.safe_id(text.fold(library))
    subject = _subject(fields) or fields["id"].casefold()
    if snap is None:
        return (named if named is not None else subject), False, None, None, NO_CATALOGUE.format(L=token)
    if named is not None:
        return named, True, snap.ids[named], None, None
    in_subject = matches(snap.ids, text.one_line(fields["subject"])[0])
    used = in_subject or matches(snap.ids, text.one_line(row["change"])[0])
    if len(used) == 1:
        return used[0], True, snap.ids[used[0]], None, None
    if not used:
        return subject, False, None, GAP_NONE.format(L=token), None
    return subject, False, None, GAP_MANY.format(N=len(used), L=token), None


def _lesson_nearest(library, given):
    ids = [r.id for r in library.store.ordered("lesson")]
    match = re.fullmatch(r"[A-Za-z]{3}-([0-9]+)", given)
    if match and ids:
        n = int(match.group(1))
        return [r.id for r in sorted(library.store.ordered("lesson"), key=lambda r: (abs(r.number - n), r.number))[:3]]
    return difflib.get_close_matches(given, ids, n=3, cutoff=0.5)


def _worse(options, one, other):
    return one if options.index(one) >= options.index(other) else other


def _key(fields):
    return (text.fold(fields["library"]), fields["affected_id"], fields["affected_checked"])


def run(library, root, lesson_id, item, snaps, observable, expected, replaces, date):
    """(the answer, the exit code). root is the data folder to write to, or None: then nothing is written."""
    try:
        return _run(library, root, lesson_id, item, snaps, observable, expected, replaces, date)
    except Refuse as refusal:
        document = contract.failure("propose", refusal.code, str(refusal), nearest=refusal.nearest,
                                    problems=refusal.problems, private=library.private)
        return document, contract.exit_of(document)


def _run(library, root, lesson_id, item, snaps, observable, expected, replaces, date):
    notes, shown, cut = [], view.Shown(), False
    if not text.is_date(date):
        raise Refuse("bad-input", "date must be a real calendar date written YYYY-MM-DD")
    if item is not None and not (isinstance(item, str) and ITEM.fullmatch(item)):
        raise Refuse("bad-input", "--item must be an item ID: letters, digits and . _ : @ - only (at most 100)")
    if (observable is None) != (expected is None):
        raise Refuse("bad-input", "a verification needs both --verification-observable and --verification-expected")
    verification = None
    if observable is not None:
        verification = {}
        for key, value in (("observable", observable), ("expected", expected)):
            line, was_cut = text.one_line(value)
            if not line:
                raise Refuse("bad-input", f"--verification-{key} holds no text")
            verification[key] = line
            if was_cut:
                notes.append(f"cut: --verification-{key} is longer than {TEXT_CAP} characters")
                cut = True
    if replaces is not None and not (isinstance(replaces, str) and PROPOSAL_ID.fullmatch(replaces)):
        raise Refuse("bad-input", "--replaces must be a proposal ID such as PRP-0001")
    store = library.store
    if not isinstance(lesson_id, str) or not text.TOKEN.fullmatch(lesson_id) or store.get("lesson", lesson_id) is None:
        if isinstance(lesson_id, str) and lesson_id in store.duplicates["lesson"]:
            raise Refuse("rejected", f"{lesson_id} is in more than one file, so none is served until a person removes one")
        near = _lesson_nearest(library, lesson_id if isinstance(lesson_id, str) else "")
        shown = text.safe_id(lesson_id)
        raise Refuse("unknown-id", f"unknown lesson ID {shown}" + (f"; nearest valid {'ID' if len(near) == 1 else 'IDs'}: "
                                                                     f"{', '.join(near)}" if near else ""), near)
    if root is not None and store.duplicates["proposal"]:
        raise Refuse("rejected", "two files hold one proposal ID: nothing is stored until a person removes one of them")
    lesson = store.get("lesson", lesson_id)
    fields = dict(lesson.fields, id=lesson.id)
    derived = library.derived
    live = [p for p in store.ordered("proposal") if p.id not in derived.superseded]
    named = None
    if replaces is not None:
        named = store.get("proposal", replaces)
        if named is None:
            near = difflib.get_close_matches(replaces, [p.id for p in store.ordered("proposal")], n=3, cutoff=0.5)
            raise Refuse("unknown-id", f"unknown proposal ID {replaces}" + (f"; nearest valid IDs: {', '.join(near)}"
                                                                          if near else ""), near)
        if named.id in derived.superseded:
            raise Refuse("rejected", f"{replaces} is already replaced by {', '.join(derived.replaced_by[replaces])}: "
                         "name the one that is live")
    groups = {}
    rows = fields["source_proposals"]
    for row in rows:
        library_text = text.one_line(row["library"], 100)[0]
        snap = snaps.get(library_text)
        if item is not None and snap is not None and item not in snap.ids:
            near = difflib.get_close_matches(item, list(snap.ids), n=3, cutoff=0.5)
            raise Refuse("unknown-id", f"{text.safe_id(item)} is not an item of the {text.safe_id(text.fold(library_text))} "
                         f"catalogue" + (f"; nearest valid {'ID' if len(near) == 1 else 'IDs'}: {', '.join(near)}"
                                         if near else ""), near)
        affected, checked, sha, gap, default = find(fields, row, snap, item)
        key = (text.fold(library_text), affected, checked)
        group = groups.setdefault(key, {"library": library_text, "affected_id": affected, "checked": checked, "sha": sha,
                                         "snap": snap if checked else None, "changes": [], "gaps": [], "defaults": []})
        change = text.one_line(row["change"])[0]
        if change not in group["changes"]:
            group["changes"].append(change)
        for found, where in ((gap, "gaps"), (default, "defaults")):
            if found and found not in group[where]:
                group[where].append(found)
        if text.fold(library_text) not in LIBRARIES and DEFAULT_ROWS["library"] not in group["defaults"]:
            group["defaults"].append(DEFAULT_ROWS["library"])
    if named is not None and len(groups) != 1:
        raise Refuse("bad-input", "--replaces names one proposal, but this lesson makes "
                     f"{len(groups)} proposals: replace them one at a time")
    out, written, number = [], [], store.numbers["proposal"]
    planned = []
    for key, group in groups.items():
        olds = [p for p in live if _key(p.fields) == key]
        old = olds[-1] if olds else None
        if len(olds) > 1:
            notes.append(f"{len(olds)} live proposals share one key ({', '.join(p.id for p in olds)}): the newest, "
                         f"{old.id}, is the one replaced")
        clash = next((p for p in live if _key(p.fields)[:2] == key[:2] and p.fields["affected_checked"] != key[2]), None)
        if clash is not None:
            raise Refuse("rejected", f"{clash.id} is live for the same library and item text but "
                         f"{'checked' if clash.fields['affected_checked'] else 'not checked'}: a checked and an unchecked "
                         "proposal never merge and one key may not be live twice, so nothing is stored")
        if named is not None and old is not None and old.id != named.id:
            raise Refuse("rejected", f"{old.id} is already live for this key: replace that one, so that one key is not live twice")
        union = old is not None and (named is None or named.id == old.id)
        replaced = old if union else named
        changes = (([old.fields["change"]] if union else []) + group["changes"])
        changes = list(dict.fromkeys(text.one_line(c)[0] for c in changes))
        change, was_cut = text.one_line("; ".join(changes))
        if was_cut:
            cut = True
            notes.append("cut: change is longer than 1000 characters")
        ids = sorted({*(old.fields["lesson_ids"] if union else []), lesson.id},
                     key=lambda i: (int(i.rsplit("-", 1)[1]) if re.fullmatch(r"[A-Z]+-[0-9]+", i) else 0, i))
        severity, priority = fields["severity"], fields["priority"]
        if union:
            severity = _worse(SEVERITIES, severity, old.fields["severity"])
            priority = priority if PRIORITIES.index(priority) <= PRIORITIES.index(old.fields["priority"]) \
                else old.fields["priority"]
        kept = verification
        if kept is None and union and old.fields["verification"]:
            kept = old.fields["verification"]
            notes.append(f"verification: carried over from {old.id}")
        record = {"schema": KINDS["proposal"][1], "id": None, "library": group["library"], "change": change,
                  "affected_id": group["affected_id"], "lesson_ids": ids, "verification": kept, "severity": severity,
                  "priority": priority, "target_hash": group["sha"], "created": date,
                  "replaces": replaced.id if replaced else None, "affected_checked": group["checked"],
                  "catalogue": {"library": group["snap"].library, "version": group["snap"].version,
                                "content_sha256": group["snap"].content_sha256} if group["checked"] else None,
                  "item_sha256": group["sha"],
                  "gap_notes": list(dict.fromkeys(((old.fields["gap_notes"] if union else []) + group["gaps"]))),
                  "defaults": list(dict.fromkeys(((old.fields["defaults"] if union else []) + group["defaults"])))}
        entry = {"record": record, "old": old, "union": union, "gaps": record["gap_notes"], "defaults": record["defaults"]}
        same = old is not None and union and all(
            old.fields[k] == record[k] for k in ("library", "change", "affected_id", "lesson_ids", "verification",
                                                 "severity", "priority", "target_hash", "affected_checked", "catalogue",
                                                 "item_sha256", "gap_notes", "defaults"))
        if same:
            entry.update(result="unchanged", id=old.id)
        else:
            number += 1
            entry["id"] = record["id"] = f"PRP-{number:04d}"
            entry["result"] = "would-store" if root is None else "stored"
            if root is not None:
                planned.append(entry)
        out.append(entry)
    if planned:
        try:
            write.guard(root, [(KINDS["proposal"][0], f"{e['id']}.json", dumps(e["record"])) for e in planned])
        except write.Refused as refused:
            raise Refuse("rejected", "the checker refuses what would be stored, so nothing was stored",
                         problems=refused.problems[:20]) from None
        top, folder = number, None
        for entry in planned:
            record = entry["record"]
            while True:
                try:
                    if folder is None:
                        folder = write.folder(root, KINDS["proposal"][0])
                    write.once(folder, f"{record['id']}.json", dumps(record))
                    written.append(record["id"])
                    break
                except FileExistsError:
                    top += 1
                    entry["id"] = record["id"] = f"PRP-{top:04d}"
                except (OSError, write.FolderError):
                    raise Refuse("rejected", f"{record['id']} could not be written, so nothing more was stored; records "
                                 f"stored before it are kept: {', '.join(written) or 'none'}") from None
    return _answer(library, root, lesson, out, notes, shown, cut, snaps)


def _answer(library, root, lesson, entries, notes, shown, cut, snaps):
    derived, rows, lines = library.derived, [], []
    for entry in entries:
        record, old = entry["record"], entry["old"]
        said = entry["id"]
        label = f"{said}"
        row = {"id": said, "result": entry["result"], "library": shown.line(record["library"], f"library of {label}", 100),
               "affected_id": shown.line(record["affected_id"], f"affected_id of {label}", TEXT_CAP),
               "affected_checked": record["affected_checked"], "replaces": record["replaces"],
               "lesson_ids": list(record["lesson_ids"]), "verification": record["verification"] is not None,
               "change": shown.line(record["change"], f"change of {label}"), "defaults": list(entry["defaults"]),
               "gaps": list(entry["gaps"]), "state": "proposed"}
        rows.append(row)
        lines.append(f"{said}  {entry['result']}  {row['library']}  {row['affected_id']}  "
                     f"{'checked' if row['affected_checked'] else 'not checked'}"
                     + (f"  replaces {row['replaces']}" if row["replaces"] else ""))
        for gap in entry["gaps"]:
            notes.append(f"{said}: gap: {gap}")
        for default in entry["defaults"]:
            notes.append(f"{said}: default: {default}")
        if entry["result"] == "unchanged":
            notes.append(f"unchanged: {said} already holds this lesson and these words, nothing new stored")
        if record["verification"] is None:
            notes.append(f"{said}: verification: none stated; accept refuses a proposal with no verification "
                         "(give --verification-observable and --verification-expected)")
        if record["replaces"]:
            notes.append(WRITTEN_ONCE.format(old=record["replaces"], new=said) if entry["union"] else
                         f"records are written once and never edited: {record['replaces']} is kept as it is, and {said} replaces it")
            if derived.decisions_of(record["replaces"]):
                notes.append(f"decisions on {record['replaces']} count for nothing once {said} replaces it")
        other = [p for p in derived.live_proposals(entry["record"]["lesson_ids"][-1]) if p != record["replaces"] and p != said]
        for p in other:
            notes.append(f"{entry['record']['lesson_ids'][-1]} is also listed by the live proposal {p} for another key: "
                         f"name it with --replaces {p} to replace it")
    if not entries:
        notes.append(f"{lesson.id} proposes no change of content: it is a lesson only, so no proposal was made")
    if root is None and entries:
        notes.append("nothing was stored: no --data folder was given; the IDs shown are those it would take")
    notes = snaps.notes + notes + shown.notes
    notes = list(dict.fromkeys(notes))
    if len(notes) > NOTE_CAP:
        notes = notes[:NOTE_CAP] + [f"and {len(notes) - NOTE_CAP} more notes"]
    data = {"written": root is not None, "lesson": lesson.id, "stored": len([r for r in rows if r["result"] == "stored"]),
            "total": len(rows), "proposals": rows[:ROWS_CAP], "more": 0}
    data["text"] = "\n".join(lines)
    cut = cut or snaps.cut
    document = contract.answer("propose", data, notes=notes + library.folder_notes(), cut=cut, private=library.private)
    return document, contract.exit_of(document, snaps.problem or library.incomplete() or cut)
