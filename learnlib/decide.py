"""Decisions (design 1.5, 5): `learn accept` and `learn reject` write a `learn-decision/1` bound to the proposal's hash.

A decision is its own record and a typed name proves nothing: what is written is a CLAIM in a file, so every output that shows it
says `accepted-stated` or `rejected-stated` and that it is not an authenticated record. A decision never edits the proposal. A
decision on a proposal that was changed afterwards is stale and counts for nothing (the hash no longer matches); deciding again
writes a new decision and the winner rule of design 5.1 (`state.derive`) picks the one that counts. `accept` refuses a proposal
with no verification, a superseded proposal, and a call without `--verification-seen`. Text (`--by`, `--reason`) is read as one
printable line and is screened when shown. Without `--data` nothing is written.
"""

import difflib

from . import answer as view, contract, text, write
from .canon import dumps
from .model import KINDS, NOTE_CAP, NOTES, TEXT_CAP

STATED = {"accept": "accepted-stated", "reject": "rejected-stated"}
SEEN = ("accept refuses unless --verification-seen says that the verification above was read: "
        "no verification is seen by default")


class Refuse(Exception):
    def __init__(self, code, message, problems=(), nearest=(), notes=()):
        super().__init__(message)
        self.code, self.problems, self.nearest, self.notes = code, list(problems), list(nearest), notes


def _line(value, option, required):
    """(the one-line reading, whether it hid something, whether it was cut)."""
    if not isinstance(value, str):
        raise Refuse("bad-input", f"{option} must be a text")
    line, cut = text.one_line(value)
    if required and not line:
        raise Refuse("bad-input", f"{option} holds no text")
    return line, text.hides(value), cut


def run(library, root, word, ident, by, date, reason, verification_seen, overlay=None):
    """(the answer, the exit code) of accept (word `accept`) or reject (word `reject`). root is the data folder to write to, or
    None: then nothing is written."""
    command = word
    try:
        return _run(library, root, word, ident, by, date, reason, verification_seen, overlay)
    except Refuse as refusal:
        document = contract.failure(command, refusal.code, str(refusal), problems=refusal.problems,
                                    nearest=refusal.nearest, notes=refusal.notes, private=library.private)
        return document, contract.exit_of(document)


def _run(library, root, word, ident, by, date, reason, verification_seen, overlay=None):
    if not text.is_date(date):
        raise Refuse("bad-input", "date must be a real calendar date written YYYY-MM-DD")
    by_line, by_hid, by_cut = _line(by, "--by", True)
    if overlay is not None and not overlay.may_decide(by_line, by_hid):
        # the private folder lists who may be named: a name not on it is refused. It only adds caution (L25).
        raise Refuse("rejected", "--by is not one of the people the private folder's deciders list names, so no decision is "
                     "written (it is a list of names, and each is still only a claim written in a file)")
    reason_line, reason_hid, reason_cut = (None, False, False)
    if word == "reject" or reason is not None:
        reason_line, reason_hid, reason_cut = _line(reason, "--reason", word == "reject")
    store, derived = library.store, library.derived
    proposal = store.get("proposal", ident) if isinstance(ident, str) else None
    if proposal is None:
        if isinstance(ident, str) and ident in store.duplicates["proposal"]:
            raise Refuse("rejected", f"{ident} is in more than one file, so no decision is written until a person removes one")
        near = difflib.get_close_matches(ident if isinstance(ident, str) else "", [p.id for p in store.ordered("proposal")],
                                         n=3, cutoff=0.5)
        raise Refuse("unknown-id", f"unknown proposal ID {text.safe_id(ident)}"
                     + (f"; nearest valid {'ID' if len(near) == 1 else 'IDs'}: {', '.join(near)}" if near else ""), nearest=near)
    if root is not None and store.duplicates["decision"]:
        raise Refuse("rejected", "two files hold one decision ID: nothing is stored until a person removes one of them")
    shown = view.Shown()
    superseded = proposal.id in derived.superseded
    notes = []
    if word == "accept":
        v = proposal.fields["verification"]
        if superseded:
            raise Refuse("rejected", f"{proposal.id} is replaced by {', '.join(derived.replaced_by[proposal.id])}: a decision "
                         "on it counts for nothing, so none is written; decide the one that replaces it")
        if v is None:
            raise Refuse("rejected", f"{proposal.id} has no verification: accept refuses a proposal that cannot be seen to have "
                         "worked (state one with propose --verification-observable and --verification-expected)")
        if not verification_seen:
            raise Refuse("rejected", f"{proposal.id}: {SEEN}", problems=[
                f"observable: {shown.line(v['observable'], 'the observable of ' + proposal.id)}",
                f"expected: {shown.line(v['expected'], 'the expected of ' + proposal.id)}"], notes=shown.notes)
    elif superseded:
        notes.append(f"{proposal.id} is replaced by {', '.join(derived.replaced_by[proposal.id])}: this decision counts for nothing")
    record = {"schema": KINDS["decision"][1], "id": None, "proposal": proposal.id, "proposal_sha256": proposal.sha256,
              "decision": word, "by": by_line, "date": date, "reason": reason_line if word == "reject" else None,
              "verification_seen": word == "accept"}
    number, written, folder = store.numbers["decision"], False, None
    while True:
        number += 1
        record["id"] = f"DEC-{number:04d}"
        if root is None:
            break
        try:
            if folder is None:
                write.guard(root, [(KINDS["decision"][0], f"{record['id']}.json", dumps(record))])
                folder = write.folder(root, KINDS["decision"][0])
            write.once(folder, f"{record['id']}.json", dumps(record))
            written = True
            break
        except FileExistsError:
            continue
        except write.Refused as refused:
            raise Refuse("rejected", "the checker refuses what would be stored, so nothing was stored",
                         problems=refused.problems[:20]) from None
        except (OSError, write.FolderError):
            raise Refuse("rejected", f"{record['id']} could not be written; nothing was stored") from None
    best = derived.winner.get(proposal.id)
    counts = not superseded and (best is None or (date, number) > (best.fields["date"], best.number))
    if superseded:
        state = "superseded"
    elif counts:
        state = STATED[word]
    else:
        state = derived.proposal_state[proposal.id]
    notes.insert(0, NOTES["stated"])
    if not superseded and best is not None:
        if counts:
            notes.append(f"{best.id} ({STATED[best.fields['decision']]}) was written before: this later decision counts instead, "
                         "by the later date (equal dates: the higher number)")
        else:
            notes.append(f"{best.id} ({STATED[best.fields['decision']]}) has a later date and still counts: this decision is "
                         "outweighed")
    if overlay is not None and overlay.deciders is not None:
        notes.append("--by is named in the private folder's deciders list; it is still a claim written in a file, not an "
                     "authenticated record")
    for label, hid in (("--by", by_hid), ("--reason", reason_hid)):
        if hid:
            notes.append(f"{label}: invisible or control characters were removed")
    cut = by_cut or reason_cut
    if by_cut:
        notes.append(f"cut: --by is longer than {TEXT_CAP} characters")
    if reason_cut:
        notes.append(f"cut: --reason is longer than {TEXT_CAP} characters")
    if root is None:
        notes.append("nothing was stored: no --data folder was given; the ID shown is the one it would take")
    data = {"written": written, "id": record["id"], "proposal": proposal.id, "proposal_sha256": proposal.sha256,
            "decision": word, "word": STATED[word], "counts": counts, "proposal_state": state,
            "by": shown.line(by, f"by of {record['id']}"), "date": date,
            "reason": None if reason_line is None else shown.line(reason, f"reason of {record['id']}"),
            "verification_seen": record["verification_seen"], "stated": True}
    verb = "written" if written else "would be written"
    data["text"] = (f"{record['id']} {verb}: {STATED[word]} for {proposal.id}: this decision is a claim written in a file, "
                    f"not an authenticated record\nproposal state: {state}")
    notes = list(dict.fromkeys(notes + shown.notes + library.folder_notes()))
    if len(notes) > NOTE_CAP:
        notes = notes[:NOTE_CAP] + [f"and {len(notes) - NOTE_CAP} more notes"]
    document = contract.answer(word, data, notes=notes, cut=cut, private=library.private)
    return document, contract.exit_of(document, library.incomplete() or cut)
