"""One record as it may be shown: every text from a record is read as one printable line, with limits, and then screened
(design 7.1, 7.2). The sections of an item, its title, its status line and its safe form are made here; nothing else reads a
record's text for showing.
"""

from . import text
from .model import KIND_ORDER, LIST_CAP, TEXT_CAP

TITLES = {"summary": "Summary", "lesson": "Lesson", "lacked": "What was lacking", "evidence": "Evidence",
          "gaps": "Gaps and defaults", "proposed": "Changes the source proposed", "change": "Change",
          "verification": "Verification", "lessons": "Lessons", "affected": "Affected item", "clusters": "Clusters",
          "reason": "Reason"}
SECTIONS = {
    "lesson": ("summary", "lesson", "lacked", "evidence", "gaps", "proposed"),
    "proposal": ("summary", "change", "verification", "lessons", "affected", "gaps"),
    "analysis": ("summary", "clusters"),
    "decision": ("summary", "reason"),
}
ACTION_EFFECT = "read-only"


class Shown:
    """Reads texts as lines and keeps the notes that say what was cut. A note is said once."""

    def __init__(self):
        self.notes = []

    def note(self, said):
        if said not in self.notes:
            self.notes.append(said)

    def line(self, value, label, cap=TEXT_CAP):
        line, cut, withheld = text.shown_class(value, cap)
        if cut:
            self.note(f"cut: {label} is longer than {cap} characters")
        if withheld:
            self.note(f"withheld: {label} ({withheld})")
        return line

    def lines(self, values, label, cap=TEXT_CAP):
        """The entries of a list, each one line; no more than LIST_CAP of them."""
        if len(values) > LIST_CAP:
            self.note(f"cut: {label} has {len(values)} entries; {LIST_CAP} are shown")
        return [self.line(value, label, cap) for value in values[:LIST_CAP]]

    def value(self, value, label):
        """A field's value in a form that holds only lines, whole numbers, booleans and nothing."""
        if isinstance(value, str):
            return self.line(value, label)
        if isinstance(value, list):
            if len(value) > LIST_CAP:
                self.note(f"cut: {label} has {len(value)} entries; {LIST_CAP} are shown")
            return [self.value(inner, label) for inner in value[:LIST_CAP]]
        if isinstance(value, dict):
            return {self.line(key, label, 100): self.value(inner, label) for key, inner in sorted(value.items())}
        return value


def key_line(shown, key, label):
    """A cluster's key as one line: a text, a list of texts, or the parts of a root-cause key."""
    if isinstance(key, dict):
        return "; ".join(f"{shown.line(k, label, 40)}={shown.line(v, label)}" for k, v in sorted(key.items()))
    if isinstance(key, list):
        return " / ".join(shown.lines(key, label))
    return shown.line(key, label)


def _yes(flag):
    return "yes" if flag else "no"


def title(record, shown):
    f = record.fields
    label = f"the title of {record.id}"
    if record.kind == "lesson":
        return shown.line(f["subject"], label) or "(no subject)"
    if record.kind == "proposal":
        return shown.line(f["change"], label) or "(no change)"
    if record.kind == "analysis":
        return f"grouped by {f['group_by'] or 'an unknown word'}: {len(f['clusters'])} clusters"
    return f"{f['decision'] or 'an unknown decision'} of {shown.line(f['proposal'], label, 100)}"


def sections(record, derived, shown):
    """{section name: the lines of it} for the sections the record has something under, in the order of SECTIONS."""
    f, ident = record.fields, record.id
    out = {}

    def say(name, key, value, cap=TEXT_CAP):
        out.setdefault(name, []).append(f"{key}: {shown.line(value, f'{key} of {ident}', cap)}")

    if record.kind == "lesson":
        for key in ("library", "kind", "phase", "subject", "author"):
            say("summary", key, f[key])
        for key in ("severity", "priority", "intake_date"):
            say("summary", key, f[key])
        say("summary", "state", derived.lesson_state[ident])
        if f["lessons"]:
            out["lesson"] = [shown.line(f["lessons"], f"lessons of {ident}")]
        if f["lacked"]:
            out["lacked"] = [shown.line(f["lacked"], f"lacked of {ident}")]
        if f["plan_sha256"]:
            say("evidence", "plan_sha256", f["plan_sha256"])
        for step in shown.lines(f["steps"], f"steps of {ident}"):
            out.setdefault("evidence", []).append(f"step: {step}")
        if f["ledger"]:
            out.setdefault("evidence", []).append("ledger: " + ", ".join(str(n) for n in f["ledger"][:LIST_CAP]))
        for item in shown.lines(f["evidence"], f"evidence of {ident}"):
            out.setdefault("evidence", []).append(f"evidence: {item}")
        for key, name in (("gap_notes", "gap"), ("defaults", "default")):
            for item in shown.lines(f[key], f"{key} of {ident}"):
                out.setdefault("gaps", []).append(f"{name}: {item}")
        for row in f["source_proposals"][:LIST_CAP]:
            out.setdefault("proposed", []).append(
                f"{shown.line(row['library'], f'proposed library of {ident}', 100)}: "
                f"{shown.line(row['change'], f'proposed change of {ident}')}")
    elif record.kind == "proposal":
        for key in ("library", "affected_id"):
            say("summary", key, f[key])
        say("summary", "affected_checked", _yes(f["affected_checked"]))
        for key in ("severity", "priority", "created"):
            say("summary", key, f[key])
        if f["replaces"]:
            say("summary", "replaces", f["replaces"])
        say("summary", "state", derived.proposal_state[ident])
        if f["change"]:
            out["change"] = [shown.line(f["change"], f"change of {ident}")]
        if f["verification"]:
            out["verification"] = [
                f"observable: {shown.line(f['verification']['observable'], f'observable of {ident}')}",
                f"expected: {shown.line(f['verification']['expected'], f'expected of {ident}')}"]
        for lesson_id in shown.lines(f["lesson_ids"], f"lesson_ids of {ident}", 100):
            out.setdefault("lessons", []).append(lesson_id)
        if f["affected_checked"]:
            c = f["catalogue"]
            out["affected"] = [f"catalogue: {shown.line(c['library'], f'catalogue of {ident}', 100)} "
                               f"{shown.line(c['version'], f'catalogue of {ident}', 100)}",
                               f"catalogue_sha256: {c['content_sha256']}", f"item_sha256: {f['item_sha256']}"]
        else:
            out["affected"] = ["not checked: the item is a person's text, not an item of a catalogue"]
        for key, name in (("gap_notes", "gap"), ("defaults", "default")):
            for item in shown.lines(f[key], f"{key} of {ident}"):
                out.setdefault("gaps", []).append(f"{name}: {item}")
    elif record.kind == "analysis":
        say("summary", "group_by", f["group_by"] or "an unknown word")
        say("summary", "generated", f["generated"])
        say("summary", "suggested", _yes(f["suggested"]))
        say("summary", "clusters", str(len(f["clusters"])))
        for row in f["clusters"][:LIST_CAP]:
            label = f"a cluster of {ident}"
            ids = ", ".join(shown.lines(row["lesson_ids"], label, 100))
            out.setdefault("clusters", []).append(
                f"{shown.line(row['cluster_id'], label, 100)} | {key_line(shown, row['key'], label)} | "
                f"{row['count']} lessons: {ids} | {shown.line(row['root_cause_text'], label)}")
        if len(f["clusters"]) > LIST_CAP:
            shown.note(f"cut: clusters of {ident} has {len(f['clusters'])} entries; {LIST_CAP} are shown")
    else:
        for key in ("proposal", "decision", "by", "date"):
            say("summary", key, f[key])
        say("summary", "verification_seen", _yes(f["verification_seen"]))
        say("summary", "standing", derived.standing[ident])
        if f["reason"]:
            out["reason"] = [shown.line(f["reason"], f"reason of {ident}")]
    return {name: out[name] for name in SECTIONS[record.kind] if name in out}


def safe_record(record, derived, shown):
    """The record as a form that holds only lines, numbers and booleans, with its computed words beside it."""
    fields = {key: shown.value(value, f"{key} of {record.id}") for key, value in sorted(record.fields.items())}
    fields["id"] = record.id
    return fields


def state_of(record, derived):
    if record.kind == "lesson":
        return derived.lesson_state[record.id]
    if record.kind == "proposal":
        return derived.proposal_state[record.id]
    return None


def status_line(record, derived):
    word = derived.trust(record)
    state = state_of(record, derived)
    if state is not None:
        return f"status: {word}; state: {state}"
    if record.kind == "decision":
        return f"status: {word}; standing: {derived.standing[record.id]}"
    return f"status: {word}"


def order(records):
    """Records of any kinds in the order lessons, proposals, analyses, decisions, each by number."""
    return sorted(records, key=lambda r: (KIND_ORDER.index(r.kind), r.number))
