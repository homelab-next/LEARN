"""Computed state and trust (design 5): derived on every read from the records present, never read from a file.

A hand-edited record cannot raise a state: only the stored records of the four kinds, and the hash of a proposal, decide it.
`derive` has no clock, no environment and writes nothing.
"""

from .model import DECISION_WORDS, STATES
from .text import record_id


class Derived:
    def __init__(self, store):
        self.store = store
        self.notes = []
        self.superseded = set()
        self.replaced_by = {}     # superseded proposal ID -> [the IDs that replace it]
        self.standing = {}        # decision ID -> its standing (model.STANDINGS)
        self.winner = {}          # proposal ID -> the decision that counts
        self.proposal_state = {}
        self.lesson_state = {}
        self._decisions = {}      # proposal ID -> [decision IDs that name it]
        self._live = {}           # lesson ID -> [live proposal IDs that list it]

    def stale_decisions(self, proposal_id):
        return [d for d in self._decisions.get(proposal_id, []) if self.standing[d] == "stale"]

    def decisions_of(self, proposal_id):
        return list(self._decisions.get(proposal_id, []))

    def live_proposals(self, lesson_id):
        return list(self._live.get(lesson_id, []))

    def trust(self, record):
        """The trust word of a record (design 5.2): only what the records say. Nothing is above `drafted` here: `reviewed`
        and `tested` wait for an authenticated record from the host, which a file cannot be."""
        if record.kind == "lesson":
            return "skeleton" if self.lesson_state[record.id] == "open" else "drafted"
        return "drafted"


def derive(store):
    d = Derived(store)
    proposals = store.records["proposal"]
    lessons = store.records["lesson"]
    for proposal in store.ordered("proposal"):
        for lesson_id in proposal.fields["lesson_ids"]:
            if lesson_id not in lessons:
                d.notes.append(f"{proposal.id} lists {lesson_id}, which is not stored")
        replaced = proposal.fields["replaces"]
        if replaced is None:
            continue
        if replaced == proposal.id:
            d.notes.append(f"{proposal.id} names itself in replaces")
        elif replaced not in proposals:
            d.notes.append(f"{proposal.id} replaces {replaced}, which is not stored")
        else:
            d.superseded.add(replaced)
            d.replaced_by.setdefault(replaced, []).append(proposal.id)
    valid = {}
    for decision in store.ordered("decision"):
        named = decision.fields["proposal"]
        proposal = proposals.get(named)
        if proposal is None:
            d.standing[decision.id] = "orphan"
            shown = named if record_id("PRP").fullmatch(named) else "a proposal"
            d.notes.append(f"{decision.id} names {shown}, which is not stored")
            continue
        d._decisions.setdefault(named, []).append(decision.id)
        if named in d.superseded:
            d.standing[decision.id] = "superseded"
        elif decision.fields["decision"] not in DECISION_WORDS:
            d.standing[decision.id] = "unrecognised"
        elif decision.fields["proposal_sha256"] != proposal.sha256:
            d.standing[decision.id] = "stale"
        else:
            d.standing[decision.id] = "outweighed"
            valid.setdefault(named, []).append(decision)
    for named, decisions in valid.items():
        # the later date wins; equal dates, the higher number (a date that is not one is the lowest of all)
        best = max(decisions, key=lambda x: (x.fields["date"], x.number))
        d.winner[named] = best
        d.standing[best.id] = "counts"
    for proposal in store.ordered("proposal"):
        if proposal.id in d.superseded:
            d.proposal_state[proposal.id] = "superseded"
            continue
        best = d.winner.get(proposal.id)
        d.proposal_state[proposal.id] = "proposed" if best is None else \
            ("accepted-stated" if best.fields["decision"] == "accept" else "rejected-stated")
        for lesson_id in proposal.fields["lesson_ids"]:
            if lesson_id in lessons:
                d._live.setdefault(lesson_id, []).append(proposal.id)
    clustered = {lesson_id for analysis in store.ordered("analysis") for row in analysis.fields["clusters"]
                 for lesson_id in row["lesson_ids"]}
    for lesson in store.ordered("lesson"):
        live = d._live.get(lesson.id)
        if live:
            # the weakest of the proposals' states: one undecided proposal keeps the lesson at `proposed`
            d.lesson_state[lesson.id] = min((d.proposal_state[p] for p in live), key=STATES.index)
        else:
            d.lesson_state[lesson.id] = "analysed" if lesson.id in clustered else "open"
    # keep the order of notes: by kind of record, then by number
    d.notes = sorted(d.notes, key=lambda note: (note[0] == "D", int(note.split()[0].rsplit("-", 1)[1])))
    return d
