"""`learn phase`: the phase-document contract (family contract part 17) applied to LEARN.

LEARN is handed documents and hands back ONE Markdown document for a person or an agent to act on. It says WHERE TO LOOK to find
out why something was not done as planned, and it PROPOSES changes addressed to the module each concerns. It never says why:
what is said about the work is the scorer's or the person's words, carried as they were written (`carried: true`), and the rest
of the text is fixed wording and IDs. It never applies a proposal: every proposal is a `proposed` row and an item in state
`proposed` for the receiving module, until a person decides.

The items:

    lead       one for each library item (or objective) that was not scored done or met, grouping every ledger row and every issue
               about it; addressed to the library the ledger row names (never guessed). One lead joins the rows left unknown with
               nothing behind them. A lesson (`improvement/1`) is a lead of its own.
    look       one further place to look under a lead, which LEARN names itself: what the plan item rests on; the item a lesson
               concerns.
    proposal   a change to the receiving library's content or plan, only where an issue or a lesson supports it.
    word       the legend (`legend: true`): what a lead, a look and a proposal are.

WHAT WAS HANDED IN GOES BESIDE THE LEAD (revision 3, C1): the item as planned, the scorer's word and reason (a ledger row cited as
`<row>#<key>` where it has a key), each issue logged and the outcome's own account are the lead's `beside` rows, carried text, outside
its hash. So a lead is the same item, hash and all, from one cycle to the next while the same thing is open, whatever issue is logged
or outcome handed in. Every lead, look and proposal carries the item key `for` (revision 4, D7): the token of the module it is
addressed to, in the hash; a receiving module reads it, and `--for TOKEN` narrows by it. A lead carries forward the `concerns` of the
plan item it is about (and, as references, what that item sits `under`), each one token (D12), so the receiving module can match it.

AN OUTCOME (D5) never changes the item it names; it may cause a change to another. A lead whose item an outcome says was done, handed
in with no ledger that scores the item, shows the outcome beside it and gets a `proposed` row that suggests retiring it: the ledger
is the accountable record, so the lead is retired only by the next ledger (or a person's decision). A plan item listed under the
lane `Already done by record` needs no lead where a ledger row says otherwise: a gap says the two disagree.

THE INTENT GRADE keeps two questions apart. The score says whether the work was done; the intent grade (`intent`, `intent_why` of an item row of
the ledger) says whether it served what was wanted. A lead for an item shows both, each in its own `beside` row (`Scored`, `Intent grade`), as the scorer
wrote them. Four pairs get a lead of their own wording (`Held.combo`): done and did not meet the intent (look at whether the plan asked for the
right thing), done and met it in part (look at what was left out), not done or partly done and the intent met (look at whether the step is still
needed, with a proposal to look at retiring it), and `cannot tell` (one lead and one gap for all such items). Done and met gives no lead. A ledger
with no `intent` key is an older, valid ledger: one assumption, no gap. How many rows got each word is said in the headline. Nothing here says why.

REVISION 5, PATCH 2. The hash a ledger row carries is the scored item's own (E3): `item_sha256` is compared with the plan item's hash, `row_sha256`
with the guide's row, and an older ledger (the guide row's hash in `item_sha256`) is read as such, once, in an assumption. Only work gets a lead
(E2): a row whose item has `acts: false`, or that the documents handed in do not hold as work, is set aside and counted in one assumption, and the
joined lead names every remaining item by its ID. Gaps with the same wording about several items are one gap with `items` (E5). A proposal
carries `Change` and `About` as `shown` rows, for a receiving module to apply as data (E1); a person's decision about it is shown beside it
(`Decided`) and applied nowhere here: the module it is for applies it. docs/phase-document.md is the hand-off.

An item's `detail` holds `addressed_to:<token>` and its key (what makes two items the same across cycles). `detail` is data for
programs and is never printed. A look's or a proposal's `group` is its lead's ID, so a lead is printed with them directly under it; the
leads are grouped by the library they are addressed to.

What the contract made awkward for this module is written down in docs/notes.md ("Phase: points settled while building").
"""

import re

from . import __version__, ledger as ledgers, snapshot
from .intake import Reading
from .propose import find as find_item
from .spine import REGISTRY, inputs, phasedoc, records
from .spine.text import one_line

TOKEN = "learn"
LEAD, LOOK, PROPOSAL, WORD = "lead", "look", "proposal", "word"
PREFIX = {LEAD: "LED", LOOK: "LOK", PROPOSAL: "PRP"}
ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:@-]{0,99}")
WORDS = re.compile(r"[a-z]+(?:-[a-z]+)*")
HEXLIKE = re.compile(r"ln-[0-9a-f]{7,}")
PLAIN_CAP = 380
ASKS = {"proposal": "change", "lead": "attention", "look": "attention"}   # 5.2 H1: what an item for a module asks of it
DONE_LANE = "Already done by record"         # the lane the PLANS module lists a step under when a record says it was done (D6)
# what an issue of each kind supports LEARN proposing; the other kinds (wrong, other) support a lead and nothing more
PROPOSES = {
    "missing": "Add to the prerequisites of {item}: {what}",
    "unclear": "Reword {item}: {what}",
    "blocked": "Plan first, before {item}: {what}",
    "slow": "Look at the timing suggestion of {item}: {what}",
}
# the `Change` word of the proposal an issue of each kind supports (docs/phase-document.md); a lesson's change is `other`
CHANGES = {"missing": "add-prerequisite", "unclear": "reword", "blocked": "plan-first", "slow": "look-at-timing"}
LEGEND = (
    ("lead", "A lead says where to look to find out why something was not done or not met; what was handed in about it is written beside it."),
    ("look", "A look is one more place to look under a lead, which LEARN names itself: what the plan item rests on, the item a lesson concerns."),
    ("proposal", "A proposal is a change addressed to the module it concerns; it changes nothing until a person takes it in that module."),
    ("why", "Nothing here says why: the scorer's and the writers' words are carried as they were written."),
)
RANK = {"item": 0, "objective": 1, "measure": 2}
DONE_WORDS = ("done", "done-differently")          # the scores that say the work was done (E6)
WRONG_ASK, LEFT_OUT, NOT_NEEDED = "wrong-ask", "left-out", "not-needed"   # the pairs of score and intent grade that matter (Held.combo)
# the wording of a lead for each pair: where to look, never a cause
INTENT_LEAD = {
    WRONG_ASK: "{item} of {lib} was done, and it did not serve the intent: look at whether the plan asked for the right thing.",
    LEFT_OUT: "{item} of {lib} was done, and it served the intent only in part: look at what was left out.",
    NOT_NEEDED: "The intent of {item} of {lib} was met without this work as planned: look at whether the step is still needed.",
}
RETIRE = "Look at retiring {item}: its intent was met without it"
UNGRADED = "intent-ungraded"
# what became of what was recommended to a maker (revision 6, section 7). The two numbers are LEARN's stated defaults, not rules: a thing to look into.
ORIGIN_WORDS = (*records.ORIGINS, "not stated")
APPROVED, MODIFIED, REJECTED = "recommended-approved", "recommended-modified", "recommended-rejected"
LOOK_SHARE, LOOK_OVER = (7, 10), 5                    # a share of 0.7 or more over at least 5 decisions that something was recommended
ORIGIN_LOOK = "most of what was recommended to {maker} was approved as it stood: look at whether it is being examined."
ALSO = "Also about this item"                        # made afresh for each document, never carried (revision 6, patch 1, P3)
NO_WHY = "not done, and nothing was noted about why"
GUIDE = "eval"
NEEDS = "a filled eval-ledger/1 with its guide, the phase-issue/1 records logged, and the phase documents it concerns"


carriable = ledgers.carriable


def library_of(word):
    """The registry token a library word names (an alias or a differently cased token too), else None."""
    if not isinstance(word, str):
        return None
    found = REGISTRY.find(word) or REGISTRY.find(one_line(word)[0].casefold())
    return found["token"] if found else None


def clip(value, cap):
    """One line of at most `cap` characters, for the library's own sentences (a cut of a handed-in text is `Ctx.fit`'s)."""
    line = one_line(ledgers.HEXLIKE.sub("[hash]", value), 10 ** 6)[0]
    return line if len(line) <= cap else line[:cap - 3] + "..."


class Ctx:
    """What one run collects."""

    def __init__(self):
        self.unused, self.gaps, self.assumed, self.read, self.cuts = [], {}, {}, [], set()
        self.pooled = {}                  # E5: gaps that say the same thing about several items, until they are written
        self.aside = 0                    # E2: ledger rows set aside because their item is not work

    def skip(self, inp, why, fault):
        self.unused.append({"name": inp.name, "why": why, "fault": fault})

    def gap(self, ident, text, closes, whom):
        # section 2 prints a gap as its text, a sentence, and what closes it: together they are one line of at most 400
        self.gaps.setdefault(ident, {"id": ident, "text": clip(text, 250), "closes": clip(closes, 130), "for": whom})

    def pool(self, key, said, closes, whom, item, own_id, own_text, pooled_id):
        """A gap that says `said` about `item`. Several items with the same words are ONE gap that lists them (E5): `settle` writes it. One
        item alone is the gap it always was, `own_id` and `own_text`."""
        got = self.pooled.setdefault(key, {"said": said, "closes": closes, "for": whom, "id": pooled_id, "own": {}})
        got["own"].setdefault(item, (own_id, own_text))

    def settle(self):
        for got in sorted(self.pooled.values(), key=lambda g: g["id"]):
            if len(got["own"]) == 1:
                (own_id, own_text), = got["own"].values()
                self.gap(own_id, own_text, got["closes"], got["for"])
            else:
                self.gap(got["id"], got["said"], got["closes"], got["for"])
                self.gaps[got["id"]]["items"] = sorted(got["own"])
        self.pooled = {}

    def fit(self, value, name=None, cap=400):
        """One line of at most 400 characters, as it was written: a handed-in text is carried, and a carried row is not looked at
        for a hash, a word or a path (17.3). A text that is cut is said in `unused`."""
        line, cut = one_line(value, cap)
        if cut:
            line = line[:cap - 3] + "..."
            self.cuts.add(name or "a handed-in text")
        return line


class Piece:
    """One item as it is wanted now: not yet numbered."""

    def __init__(self, kind, key, text, to, rests=(), carried=False, recommended=False, because=None, cause=None, shown=(),
                 beside=(), concerns=(), also=(), legend=False):
        self.kind, self.key, self.text, self.to = kind, key, text, to
        self.rests, self.carried, self.recommended, self.because, self.cause = list(rests), carried, recommended, because, cause
        self.shown = [{"label": label, "text": text} for label, text in shown if text]
        self.beside, self.concerns, self.also, self.legend = list(beside), sorted(set(concerns)), list(also), legend
        self.detail = None


class Lead:
    """What is wanted for one item: the lead, its steps and its proposals. `fam` is what makes the lead the same across cycles
    (the library and the item); `label` is how the item is named in the text of its steps."""

    def __init__(self, fam, to, text, base=(), label=None, ctx=None, shown=(), causes=(), beside=(), concerns=(), proposes=True):
        self.fam, self.to, self.text, self.base, self.ctx = fam, to, text, list(base), ctx
        self.shown, self.causes = shown, list(causes)          # what LEARN says of the lead; what it can cite, best first
        self.beside, self.concerns, self.proposes = [r for r in beside if r], list(concerns), proposes   # what was handed in about it; what it is about
        self.key = f"lead {fam}"
        self.label = label or fam.split(" ", 1)[1]
        self.pieces = []

    def step(self, sub, text, to=None, rests=(), src=None, **more):
        # the item's label goes before the text: the whole is one line of at most 400, so it is cut as a whole
        self.pieces.append(Piece(LOOK, f"look {self.fam} {sub}", self.ctx.fit(f"{self.label}, " + text, src), to or self.to, rests, **more))

    def propose(self, sub, text, to, rests, cause, change="other", about=None, carried=True):
        """A proposal for the module `to`. `change` and `about` are what the receiver needs to apply it as data (E1): the kind of change, and
        the ID of the item it concerns in the receiver's own document."""
        named = [f"{to}:{about}"] if about and one_concern(f"{to}:{about}") else []       # P2: the existing item it is about, as the receiver reads it
        if self.proposes:
            self.pieces.append(Piece(PROPOSAL, f"prop {self.fam} {sub}", text, to, rests, carried=carried, cause=cause, concerns=[*self.concerns, *named],
                                     shown=[("Change", change), ("About", about or "")]))


def stamp(made_at):
    """A time as it is part of a key: it sorts as the time does, and is no clock time to a checker."""
    return made_at.replace("-", "").replace(":", "").rstrip("Z")


def split_key(item):
    """(for, key) of an item of a LEARN document: the module it is addressed to, from its `for` (revision 4) or, in an earlier document's
    item, from its detail; and its key, from its detail."""
    detail = item.get("detail") or ""
    if not detail.startswith("addressed_to:"):
        return item.get("for"), (detail or None)            # the legend is addressed to nobody: its detail is its key
    to, _, key = detail.partition(" ")
    return item.get("for") or to[len("addressed_to:"):], (key or None)


def detail_of(to, key):
    return f"addressed_to:{to} {key}"


def family_of(key):
    """`plans PLN-0004` for every key of a lead and of its steps and proposals."""
    return " ".join(key.split(" ")[1:3])


def rests_rows(pairs):
    return [{"input": a, "id": b} for a, b in sorted(set(pairs), key=lambda p: (p[1], p[0]))]


# ---------------------------------------------------------------- reading what was handed in

class Held:
    """What the inputs hold that LEARN uses, sorted so that the order they were handed in changes nothing."""

    def __init__(self, loaded, ctx):
        self.loaded, self.ctx = loaded, ctx
        self.old_input, self.old = None, None
        self.ledger_input, self.ledger = None, None
        self.guide = None
        self.plans = {}                  # (library token, item id) -> (Input, item): the newest document that holds it
        self.dropped = {}                # (library token, item id) -> (Input, not_carried row): a superseding plan left it out (C8)
        self.clash = {}                  # (library token, item id) -> (plan Input, rows): a ledger row says not done, the plan lists it as done by record
        self.used = set()                # hashes of the outcomes a `beside` row names
        self.issues, self.outcomes, self.decisions, self.lessons, self.snaps = [], [], [], [], {}
        self._own()
        self._ledgers()
        self._documents()
        self._hold_ledger_to_guide()
        self._records()
        self._snapshots()

    def _own(self):
        docs = self.loaded.documents_of(TOKEN)
        if docs:
            self.old_input, self.old = docs[0]
        for inp, _ in docs[1:]:
            self.ctx.unused.append({"name": inp.name, "why": "an earlier document of this module", "fault": False, "role": "earlier"})

    def _ledgers(self):
        found = []
        for inp, value in self.loaded.records(ledgers.SCHEMA):
            got, why = ledgers.read(value)
            if got is None:
                self.ctx.skip(inp, "the ledger cannot be used: " + why, True)
            else:
                found.append((got.made_at or "", inp.sha256, inp, got))
        found.sort(key=lambda f: (f[0], f[1]), reverse=True)
        seen = set()
        for _, sha, inp, got in found[:1]:
            self.ledger_input, self.ledger = inp, got
        for _, sha, inp, got in found[1:]:
            if sha not in seen:
                self.ctx.skip(inp, "an older ledger: the newest one is used", False)
            seen.add(sha)
        if self.ledger and self.ledger.bad:
            fault = any(b.startswith("cut:") for b in self.ledger.bad)
            self.ctx.gap("GAP-ledger-rows", f"{noun(len(self.ledger.bad), 'row')} of {self.ledger_input.name} could not be read and {'was' if len(self.ledger.bad) == 1 else 'were'} left out: "
                         + "; ".join(self.ledger.bad[:3]), "correct those rows in the ledger", GUIDE)
            if fault:
                self.ctx.skip(self.ledger_input, "cut: only the first rows of the ledger were read", True)
        if self.ledger and self.ledger.replace_notes:
            n = self.ledger.replace_notes
            self.ctx.gap("GAP-ledger-replaces", f"{noun(len(n), 'correction')} in {self.ledger_input.name} {'was' if len(n) == 1 else 'were'} not honoured, and every row it names is kept: "
                         + "; ".join(n[:3]), "make each correction name a row of the same guide row, once", GUIDE)
        if self.ledger and self.ledger.intent_odd:
            self.ctx.gap("GAP-ledger-intent", f"{noun(len(self.ledger.intent_odd), 'row')} of {self.ledger_input.name} {'carries' if len(self.ledger.intent_odd) == 1 else 'carry'} an intent that is none of the four "
                         f"words, so {'it is' if len(self.ledger.intent_odd) == 1 else 'they are'} read with no intent grade.", "correct the intent of each row in the ledger", GUIDE)
            self.ctx.gaps["GAP-ledger-intent"]["items"] = self.ledger.intent_odd[:50]

    def _hold_ledger_to_guide(self):
        if self.ledger is None or self.guide is None:
            return
        wrong = self.ledger.hold_to_guide(self.guide_holds)
        if wrong:
            self.ctx.gap("GAP-ledger-unplanned", f"{noun(len(wrong), 'row')} of {self.ledger_input.name} {'is' if len(wrong) == 1 else 'are'} marked unplanned and yet {'is' if len(wrong) == 1 else 'are'} "
                         f"{'a row' if len(wrong) == 1 else 'rows'} of the guide, with no item named, so {'it is' if len(wrong) == 1 else 'they are'} left out: " + "; ".join(wrong[:3]), "name the item of each row, or take off `unplanned`", GUIDE)

    def _documents(self):
        every = [i for i in self.loaded._all() if i.kind == "document"]
        for inp in sorted(every, key=lambda i: (i.value.get("made_at") or "", i.sha256), reverse=True):
            lib = library_of(inp.value.get("library"))
            if lib in (None, TOKEN):
                continue
            if lib == GUIDE and self.ledger and inp.sha256 == self.ledger.guide:
                self.guide = inp
            if isinstance(inp.value.get("supersedes"), dict):
                for row in inp.value.get("not_carried", []):
                    if isinstance(row, dict) and isinstance(row.get("item"), str) and isinstance(row.get("why"), str):
                        key = (lib, row["item"])
                        if key not in self.plans:                      # a newer document of the library does carry it: not dropped
                            self.dropped.setdefault(key, (inp, row))
            for item in inp.value.get("items", []):
                if isinstance(item, dict) and isinstance(item.get("id"), str) and (lib, item["id"]) not in self.dropped:
                    self.plans.setdefault((lib, item["id"]), (inp, item))

    def guide_row_sha(self, ident):
        """The hash of the guide's row `ident` in the guide that was handed in, else None."""
        if self.guide is None:
            return None
        found = next((i for i in self.guide.value.get("items", []) if isinstance(i, dict) and i.get("id") == ident), None)
        return found.get("sha256") if found else None

    def reading(self, row):
        """How the hash a ledger row carries is read (E3): `same` as the plan item's own; `older`, the hash of the guide's row, which is
        what a ledger made before revision 5 holds there; `changed`, which is neither (the item reads differently now from the item that
        was scored); None where there is nothing to compare (no hash, or the plan item was not handed in)."""
        plan = self.plans.get((library_of(row.library), row.item)) if row.library else None
        if plan is None or not row.item_sha256:
            return None
        if plan[1].get("sha256") == row.item_sha256:
            return "same"
        if row.row_sha256 is None and row.item_sha256 == self.guide_row_sha(row.row):
            return "older"
        return "changed"

    @staticmethod
    def combo(rows):
        """The pair of the item's score and intent grade that gets a lead of its own wording, else None: WRONG_ASK (done, and the intent was
        not met), LEFT_OUT (done, and met in part), NOT_NEEDED (not done or partly done, and the intent was met). Both grades are read as the
        scorer wrote them; a row with no intent grade, or any other pair, is the older rule (None)."""
        work = next((r for r in rows if r.kind == "item"), None)
        if work is None or work.intent is None:
            return None
        if work.score in DONE_WORDS:
            return {ledgers.NOT_MEET: WRONG_ASK, ledgers.PARTLY: LEFT_OUT}.get(work.intent)
        return NOT_NEEDED if work.score in ("not-done", "partly") and work.intent == ledgers.MEETS else None

    def guide_changed(self, row):
        """Whether the guide row this row says it was scored on (`row_sha256`) reads differently in the guide handed in."""
        now = self.guide_row_sha(row.row)
        return bool(row.row_sha256 and now and row.row_sha256 != now)

    def acts(self, lib, item):
        """Whether an item is work an operator can do (E2): the registry says `acts: true` for its kind. The kind is the item's in the
        document of its library that was handed in; where none of that library's documents was handed in, the kind is what the shape of
        its ID says (a shape that fits no kind, or kinds that disagree, is taken as work: it is not guessed away)."""
        plan = self.plans.get((lib, item))
        if plan is not None:
            return REGISTRY.acts(lib, plan[1].get("kind")) is True
        if any(held_lib == lib for held_lib, _ in self.plans):
            return False                                            # its document was handed in and does not hold it as work
        module = REGISTRY.find(lib) or {}
        flags = {REGISTRY.acts(lib, kind) for kind, shape in (module.get("kinds") or {}).items() if re.fullmatch(shape, item)}
        return flags != {False}

    def guide_holds(self, ident):
        return self.guide is not None and any(isinstance(i, dict) and i.get("id") == ident for i in self.guide.value.get("items", []))

    def _records(self):
        seen = set()
        for inp, rec in self.loaded.records(records.ISSUE):
            if inp.sha256 in seen:
                continue
            seen.add(inp.sha256)
            found = records.problems(rec)
            if found:
                self.ctx.skip(inp, "the issue is not whole: " + found[0], True)
                continue
            lesson = inputs.lesson_id(inp.sha256)
            item = rec.get("item") if isinstance(rec.get("item"), dict) else None
            lib = library_of(item.get("library")) if item else None
            self.issues.append({"inp": inp, "rec": rec, "lesson": lesson, "lib": lib, "item": item.get("id") if item else None,
                                "phase": library_of(rec.get("phase"))})
        self.issues.sort(key=lambda i: (i["rec"]["made_at"], i["lesson"]))
        for inp, rec in self.loaded.records(records.OUTCOME):
            found = records.problems(rec)
            if found:
                self.ctx.skip(inp, "the outcome is not whole: " + found[0], True)
                continue
            self.outcomes.append({"inp": inp, "rec": rec, "lib": library_of(rec["item"]["library"]), "item": rec["item"]["id"]})
        self.outcomes.sort(key=lambda o: (o["rec"]["made_at"], o["inp"].sha256))
        held = {}
        for schema in (records.PROPOSAL, records.DECISION):
            for inp, rec in self.loaded.records(schema):
                if isinstance(rec.get("id"), str):
                    held.setdefault(rec["id"], set()).add(inp.sha256)
        twice = {i for i, shas in held.items() if len(shas) > 1}
        for inp, rec in self.loaded.records(records.PROPOSAL):
            found = records.problems(rec)
            if found:
                self.ctx.skip(inp, "the proposal is not whole: " + found[0], True)
            elif rec["id"] in twice:
                self.ctx.skip(inp, "its ID is also another record's: neither is used", False)
            elif library_of(rec["becomes"]["library"]) != TOKEN:
                self.ctx.skip(inp, "a proposal for another module", False)
            else:
                self.ctx.skip(inp, "LEARN makes its items from records, not from lines of text: nothing is taken from it", False)
        for inp, rec in self.loaded.records(records.DECISION):
            found = records.problems(rec)
            if found:
                self.ctx.skip(inp, "the decision is not whole: " + found[0], True)
            elif library_of(rec["about"]["library"]) != TOKEN:
                self.ctx.skip(inp, "a decision about another module", False)
            elif rec["id"] in twice:
                self.ctx.skip(inp, "its ID is also another record's: neither is used", False)
            else:
                self.decisions.append((inp, rec))
        self.decisions.sort(key=lambda p: (p[1]["made_at"], p[0].sha256))
        seen = set()
        for inp, rec in self.loaded.records(ledgers_improvement()):
            if inp.sha256 in seen:
                continue
            seen.add(inp.sha256)
            try:
                reading = Reading(rec)
            except Exception:
                self.ctx.skip(inp, "cannot be read as an improvement record", True)
                continue
            if not carriable(reading.source["source_id"]) or rec.get("id") != reading.source["source_id"]:
                self.ctx.skip(inp, "an improvement record with no ID LEARN can carry (a plain token with no outcome word)", True)
                continue
            self.lessons.append({"inp": inp, "rec": rec, "src": reading.source, "id": reading.source["source_id"]})
        ids = {}
        for lesson in sorted(self.lessons, key=lambda l: (l["id"], l["inp"].sha256)):
            ids.setdefault(lesson["id"], []).append(lesson)
        self.lessons = []
        for ident, many in sorted(ids.items()):
            if len(many) > 1:
                for lesson in many:
                    self.ctx.skip(lesson["inp"], "its ID is also another improvement record's: neither is used", False)
            else:
                self.lessons.append(many[0])

    def _snapshots(self):
        found = {}
        for inp in self.loaded._all():
            if inp.kind != "catalogue":
                continue
            if isinstance(inp.value, dict) and "content_sha256" not in inp.value and inp.value.get("schema") == snapshot.SCHEMA:
                # a catalogue that carries no hash of its content is a catalogue handed in, not a fault: no item is named from it (E8)
                self.ctx.skip(inp, "a catalogue snapshot with no content_sha256: it is not believed, so no item is named from it", False)
                continue
            try:
                one = snapshot.from_document(inp.value)
            except snapshot.Unreadable as bad:
                self.ctx.skip(inp, f"a catalogue snapshot that {bad}: it is not used", True)
                continue
            found.setdefault(one.library.casefold(), []).append((inp, one))
        for label, many in sorted(found.items()):
            if len({i.sha256 for i, _ in many}) > 1:
                for inp, _ in many:
                    self.ctx.skip(inp, f"two snapshots for {label} were given: none of them is used", False)
            else:
                self.snaps[label] = many[0][1]


def ledgers_improvement():
    from .model import IMPROVEMENT_SCHEMA
    return IMPROVEMENT_SCHEMA


# ---------------------------------------------------------------- the leads

def plan_text(held, lib, item):
    found = held.plans.get((lib, item))
    return found[1].get("text") if found else None


def make_leads(held, ctx):
    """{key: Lead}: every lead wanted now."""
    leads = {}
    ledger = held.ledger
    groups = {}                                       # (lib, item) -> {"rows": [], "issues": [], "outcomes": []}

    def group(lib, item):
        return groups.setdefault((lib, item), {"rows": [], "issues": [], "outcomes": []})

    nolib, unknown_lib = [], []
    behind = {(i["lib"], i["item"]) for i in held.issues if i["lib"]} | {(o["lib"], o["item"]) for o in held.outcomes if o["lib"]}
    for row in (ledger.rows if ledger else []):
        lib = library_of(row.library) if row.library else None
        if lib is None:
            (nolib if not row.library else unknown_lib).append(row.row)
        elif not carriable(lib, row.item):
            ctx.gap("GAP-ledger-rows", f"the item {row.item} of the ledger cannot be carried as an ID: it is left out",
                    "give the item a plain ID in the ledger", GUIDE)
        elif row.kind == "item" and (lib, row.item) not in behind and not held.acts(lib, row.item):
            ctx.aside += 0 if row.settled else 1             # E2: an item that is not work gets no lead (a measure row is read whatever its item is)
        else:
            group(lib, row.item)["rows"].append(row)
    if nolib:
        ctx.gap("GAP-rows-no-library", f"{noun(len(nolib), 'ledger row')} {'names' if len(nolib) == 1 else 'name'} no library, so no lead can be addressed: " + ", ".join(nolib[:5])
                + (" and more" if len(nolib) > 5 else ""), "state the library of each row in the ledger", GUIDE)
    if unknown_lib:
        ctx.gap("GAP-rows-unknown-library", f"{noun(len(unknown_lib), 'ledger row')} {'names' if len(unknown_lib) == 1 else 'name'} a library that is not a module of the registry: "
                + ", ".join(unknown_lib[:5]), "correct the library of each row in the ledger", GUIDE)
    noitem = {}
    for issue in held.issues:
        if issue["item"] is not None and issue["lib"] and carriable(issue["lib"], issue["item"]):
            group(issue["lib"], issue["item"])["issues"].append(issue)
        elif issue["phase"] and carriable(issue["phase"]):
            noitem.setdefault(issue["phase"], []).append(issue)
        else:
            ctx.skip(issue["inp"], "an issue LEARN cannot route: it names no item that can be carried and no module", False)
    for outcome in held.outcomes:
        if outcome["lib"] and carriable(outcome["lib"], outcome["item"]):
            group(outcome["lib"], outcome["item"])["outcomes"].append(outcome)
    unknown_rows = []
    for (lib, item), g in sorted(groups.items()):
        rows = sorted(g["rows"], key=lambda r: r.row)
        bad = [r for r in rows if not r.settled]
        combo = held.combo(rows)
        if rows and not bad and combo not in (WRONG_ASK, LEFT_OUT):
            continue                                                   # scored done or met and the intent not at fault: nothing to look into
        plan = held.plans.get((lib, item))
        if bad and not g["issues"] and plan is not None and plan[1].get("lane") == DONE_LANE:
            differ = [r for r in bad if r.score != "done-differently"]   # E6: done-differently counts as done, so the lane and the ledger agree
            if not differ:
                continue
            bad = differ
            held.clash[(lib, item)] = (plan[0], rows)                  # D6: the plan's own record lists it as done: no lead, and a gap
            ctx.gap(f"GAP-lane-{lib}-{item}", f"{item} of {lib}: the ledger scores it {bad[0].score}, and the plan lists it under "
                    f"{DONE_LANE}: the ledger and the plan's record disagree.", "score the item again against the record, or correct the plan",
                    "person")
            continue
        if not rows and not g["issues"]:
            continue                                                   # an outcome alone is EVAL's to score
        if rows and not g["issues"] and not g["outcomes"] and bad and all(r.score == "unknown" for r in bad):
            unknown_rows.append((lib, item, rows))
            continue
        leads[f"lead {lib} {item}"] = item_lead(held, ctx, lib, item, rows, g)
    if unknown_rows:
        leads["lead eval rows-left"] = unknown_lead(held, ctx, unknown_rows)
    ungraded = ungraded_lead(held, ctx, groups, leads, {(lib, item) for lib, item, _ in unknown_rows})
    if ungraded is not None:
        leads["lead eval " + UNGRADED] = ungraded
    for phase, many in sorted(noitem.items()):
        leads[f"lead {phase} no-item"] = no_item_lead(ctx, phase, many)
    for lesson in held.lessons:
        made = lesson_lead(held, ctx, lesson)
        if made is not None:
            leads[made.key] = made
    return leads


def noun(n, one, more=None):
    """`n` and its noun in agreement: `1 row`, `2 rows`."""
    return f"{n} {one if n == 1 else more or one + 's'}"


def cite(held, kind, inp, rec=None, row=None):
    """A cause that names a record handed in (17.5, A4): a ledger row by its citable ID (`<row>#<key>` where it has a key, C2), an
    issue or an outcome by its hash (and its own `id` where it has one, C3), a record such as a lesson by its hash and its own `id`."""
    cause = {"kind": kind, "input": inp.sha256, "name": inp.name}
    own = row if row is not None else (rec or {}).get("id")
    if isinstance(own, str) and own:
        cause["id"] = own
    return cause


def base_rests(held, lib, item, rows):
    """The (input hash, ID) rows a lead rests on: the plan's item where that document was handed in and the ledger's rows of the item
    (every row of the ledger is citable, C2). Not the issues: an issue is beside the lead, and a new issue must not move the lead."""
    out = []
    plan = held.plans.get((lib, item))
    if plan is not None:
        out.append((plan[0].sha256, item))
    if held.ledger_input is not None:
        out += [(held.ledger_input.sha256, row.cite) for row in rows if row.citable]
    return out


def causes_of(held, rows, issues, outcomes):
    """What a lead may cite as the cause of its being added or changed, best first: a ledger row, an issue, an outcome. The first is
    the `cause`, the others are `also` (C3)."""
    found = []
    worst = sorted((r for r in rows if r.citable), key=lambda r: (r.settled, RANK[r.kind], r.row))
    if worst and held.ledger_input is not None:
        found.append(cite(held, "ledger-row", held.ledger_input, row=worst[0].cite))
    found += [cite(held, "issue", i["inp"], i["rec"]) for i in issues[:1]]
    found += [cite(held, "outcome", o["inp"], o["rec"]) for o in outcomes[-1:]]
    return found


def side(label, text, inp, ident=None, name=None, ctx=None):
    """One `beside` row (C1): what an input says, as it was written, one line, with the hash of the input and its own ID."""
    text = ctx.fit(text, name or inp.name, 400) if ctx else text
    if not text.strip():
        return None                                         # a row with no text is not a row (17.3: a text is not empty)
    row = {"label": label, "text": text, "input": inp.sha256}
    if isinstance(ident, str) and ident:
        row["id"] = ident
    return row


SCORE_LABELS = ("Planned", "Scored", "Reason", "Intent grade", "Intent", ALSO)   # the labels of the beside rows a ledger gives and a plan item gives: made again from the ledger


def score_rows(held, ctx, rows):
    """The `Scored`, `Reason` and `Intent grade` rows of the ledger rows of an item, the item's row first, then the measures', then the objective's.
    The score and the intent grade are two rows: whether the work was done, and whether it served what was wanted."""
    out = []
    for row in sorted(rows, key=lambda r: (RANK[r.kind], r.row)):
        word = row.score if row.kind == "item" else f"{row.score} ({row.row})"
        out.append(side("Scored", word, held.ledger_input, row.cite, ctx=ctx))
        if row.reason:
            out.append(side("Reason", row.reason, held.ledger_input, row.cite, ctx=ctx))
        if row.intent:
            out.append(side("Intent grade", f"{row.intent}: {row.intent_why}" if row.intent_why else row.intent, held.ledger_input, row.cite, ctx=ctx))
    return [r for r in out if r]


def concerns_of(plan, lib):
    """What the plan item says it is about (revision 3: `concerns`, a list of references and words) and what it sits `under` (its
    parents in that document), the parents as `<token>:<id>` references the receiving module can match. Nothing is read from `detail`."""
    if plan is None:
        return []
    item = plan[1]
    found = [c for c in item.get("concerns", []) if isinstance(c, str)] if isinstance(item.get("concerns"), list) else []
    if isinstance(item.get("under"), list):
        found += [f"{lib}:{u}" for u in item["under"] if isinstance(u, str) and carriable(u)]
    return [c for c in found if one_concern(c)]


def one_concern(entry):
    """A `concerns` entry is one token (D12): a subject word of letters, digits and hyphens, or `<token>:<id>` split at the FIRST colon
    (the ID may hold colons). Anything else is left out: it would make the document fail its check."""
    return isinstance(entry, str) and phasedoc._token(entry) and bool(
        phasedoc.CONCERN_WORD.fullmatch(entry) or phasedoc.CONCERN_REF.fullmatch(entry))


def item_lead(held, ctx, lib, item, rows, g):
    base = base_rests(held, lib, item, rows)
    rows = sorted(rows, key=lambda r: (RANK[r.kind], r.row))
    worst = next((r for r in rows if not r.settled), None)
    plan = held.plans.get((lib, item))
    dropped = held.dropped.get((lib, item))
    side_rows = []
    if plan is not None:
        side_rows.append(side("Planned", plan[1].get("text", ""), plan[0], item, ctx=ctx))
    elif dropped is not None:
        side_rows.append(side("Planned", str(dropped[1].get("text", "")), dropped[0], ctx=ctx))
        why = dropped[1]["why"] + (f" ({dropped[1]['by']})" if isinstance(dropped[1].get("by"), str) else "")
        side_rows.append(side("Not carried", why, dropped[0], ctx=ctx))
    if held.ledger_input is not None:
        side_rows += score_rows(held, ctx, rows)
    for issue in g["issues"]:
        rec = issue["rec"]
        side_rows.append(side("Issue", f"{rec['kind']}, {rec['by']}, {rec['made_at'][:10]}: {rec['what']}", issue["inp"], rec.get("id"), ctx=ctx))
    if g["outcomes"]:
        out = g["outcomes"][-1]
        rec = out["rec"]
        held.used.add(out["inp"].sha256)
        side_rows.append(side("Outcome", f"{rec['result']}, {rec['by']}: " + (rec.get("what") or "no account was given"), out["inp"], rec.get("id"), ctx=ctx))
    combo = held.combo(rows)
    lead = Lead(f"{lib} {item}", lib, INTENT_LEAD[combo].format(item=item, lib=lib) if combo else f"Look into {item} of {lib}.", base, ctx=ctx,
                causes=causes_of(held, rows, g["issues"], g["outcomes"]), beside=side_rows,
                concerns=concerns_of(plan, lib) + ([f"{lib}:{item}"] if dropped is None and one_concern(f"{lib}:{item}") else []),
                proposes=dropped is None)
    if not base and g["issues"] and dropped is None:                # nothing but issues behind the lead: it rests on the issues
        lead.base = [(i["inp"].sha256, i["lesson"]) for i in g["issues"]]
    if plan is None and dropped is None and rows and not any(held_lib == lib for held_lib, _ in held.plans):    # the library's document was handed in and just does not hold this ID (a measure): not a missing plan
        ctx.gap(f"GAP-plan-{lib}", f"The plan of {lib} was not handed in, so its items are named as the ledger names them.",
                f"hand in the phase document of {lib} that was scored", lib)
    if any(held.reading(r) == "changed" for r in rows):
        ctx.pool("changed", "These items read differently now from the items that were scored.", "look at what changed in the plan since the ledger was made",
                 "person", item, f"GAP-changed-{item}", f"{item} of {lib} reads differently now from the item that was scored.", "GAP-changed")
    if any(held.guide_changed(r) for r in rows):
        ctx.pool("guide-changed", "The guide rows these items were scored on read differently now.", "score the item again against the guide handed in, "
                 "or hand in the guide that was used", GUIDE, item, f"GAP-guide-changed-{item}",
                 f"{item} of {lib}: the guide row it was scored on reads differently now.", "GAP-guide-changed")
    for issue in g["issues"]:
        rec = issue["rec"]
        template = PROPOSES.get(rec["kind"])
        if template:
            said = ctx.fit(template.format(item=item, lib=lib, what=rec["what"]), issue["inp"].name, 380)
            lead.propose(issue["lesson"], said, lib, base + [(issue["inp"].sha256, issue["lesson"])], cite(held, "issue", issue["inp"], rec),
                         change=CHANGES[rec["kind"]], about=item)
    if combo == NOT_NEEDED:
        lead.propose("intent", RETIRE.format(item=item), lib, base, causes_of(held, rows, [], [])[0], about=item, carried=False)
    if plan is not None:
        rests = [r.get("id") for r in plan[1].get("rests_on", []) if isinstance(r, dict) and isinstance(r.get("id"), str)]
        lines = [r for r in rests if r.startswith("ln-")]
        named = [r for r in rests if not r.startswith("ln-")]
        if rests:
            lead.step("e-rests", ctx.fit("the plan item rests on: " + ", ".join(named + ([f"{noun(len(lines), 'line')} of the owner's text"] if lines else [])),
                                         plan[0].name), rests=[(plan[0].sha256, item)], carried=True, recommended=True,
                      because="what the plan item itself rests on")
    if worst is not None and not g["issues"] and not any(r.reason for r in rows):
        measure = worst.kind == "measure"
        what = NO_WHY if worst.score in ("not-done", "not-met") and not measure else f"{worst.score}, and nothing was noted about why"
        close = "log an issue against the item, or give the scorer's reason"
        pooled_id = "GAP-why-" + re.sub(r"[^a-z0-9]+", "-", what.split(",")[0]).strip("-")
        if measure:                      # a measure is named by its ID and what it is called, and never pooled: the words alone do not say which one
            who = f"{worst.row} ({item})"
            ctx.pool(f"why {what} {worst.row}", f"{who}: {what}.", close, "person", item, f"GAP-why-{lib}-{item}", f"{who}: {what}.", pooled_id)
        else:
            ctx.pool(f"why {what}", f"{what}.", close, "person", item, f"GAP-why-{lib}-{item}", f"{item} of {lib}: {what}.", pooled_id)
    return lead


def unknown_lead(held, ctx, unknown_rows):
    base = []
    for lib, item, rows in unknown_rows:
        base += base_rests(held, lib, item, rows)
    first = next((r for _, _, rows in unknown_rows for r in rows if r.citable), None)
    side_rows = []
    for lib, item, rows in unknown_rows:                    # each item by its ID: nothing is left out for length
        for row in rows:
            side_rows.append(side("Scored", f"unknown ({item} of {lib})", held.ledger_input, row.cite, ctx=ctx))
            if row.intent and row.intent != ledgers.CANNOT:     # `cannot tell` here is the same fact as the gap above: nothing was handed in
                side_rows.append(side("Intent grade", f"{row.intent} ({item} of {lib})" + (f": {row.intent_why}" if row.intent_why else ""),
                                      held.ledger_input, row.cite, ctx=ctx))
    n = len(unknown_rows)
    lead = Lead("eval rows-left", "eval", f"Rows left unknown: {n} {'item has' if n == 1 else 'items have'} no issue and no outcome behind "
                f"{'it' if n == 1 else 'them'}.", base, label="rows left unknown",
                ctx=ctx, causes=[cite(held, "ledger-row", held.ledger_input, row=first.cite)] if first else [],
                beside=side_rows)
    ctx.gap("GAP-rows-unknown", f"{noun(len(unknown_rows), 'ledger row')} {'is' if len(unknown_rows) == 1 else 'are'} left unknown with nothing behind them.", "write the outcome of each item, or log "
            "an issue against it", "person")
    ctx.gaps["GAP-rows-unknown"]["items"] = sorted({item for _, item, _ in unknown_rows})
    return lead


def ungraded_lead(held, ctx, groups, leads, joined):
    """The pieces of work whose intent could not be graded (`cannot tell`): ONE gap that lists them all, and ONE lead (for the module that
    reads the grade) that holds the scorer's reason of each beside it. An item that has a lead of its own (or sits in the joined lead for rows
    left unknown) shows its reason there, and is in the gap all the same."""
    found = {}
    for (lib, item), g in sorted(groups.items()):
        if (lib, item) in joined:
            continue                                                # left unknown with nothing behind it: GAP-rows-unknown names it, once
        row = next((r for r in sorted(g["rows"], key=lambda r: r.row) if r.kind == "item" and r.intent == ledgers.CANNOT), None)
        if row is not None:
            found[(lib, item)] = row
    if not found:
        return None
    ctx.gap("GAP-intent-cannot-tell", "The intent could not be graded for these.", "hand in the goal document the work was planned for, or the outcome of "
            "the work", "person")
    ctx.gaps["GAP-intent-cannot-tell"]["items"] = sorted({item for _, item in found})
    own = {(lib, item) for (lib, item) in found if f"lead {lib} {item}" in leads or (lib, item) in joined}
    rest = {key: row for key, row in found.items() if key not in own}
    if not rest:
        return None
    side_rows = [side("Intent grade", f"{row.intent} ({item} of {lib})" + (f": {row.intent_why}" if row.intent_why else ""), held.ledger_input, row.cite, ctx=ctx)
                 for (lib, item), row in sorted(rest.items(), key=lambda p: (p[0][1], p[0][0]))]
    base = []
    for (lib, item), row in sorted(rest.items()):
        base += base_rests(held, lib, item, [row])
    n = len(rest)
    first = min(rest.values(), key=lambda r: r.cite)
    return Lead("eval " + UNGRADED, "eval", f"The intent could not be graded for {n} {'item' if n == 1 else 'items'} with no lead of "
                f"{'its' if n == 1 else 'their'} own: look at what was handed in for {'it' if n == 1 else 'them'}.", base, label="intent not graded", ctx=ctx,
                causes=[cite(held, "ledger-row", held.ledger_input, row=first.cite)], beside=side_rows)


def no_item_lead(ctx, phase, issues):
    n = len(issues)
    side_rows = [side("Issue", f"{i['rec']['kind']}, {i['rec']['by']}, {i['rec']['made_at'][:10]}: {i['rec']['what']}", i["inp"], i["rec"].get("id"), ctx=ctx)
                 for i in issues]
    lead = Lead(f"{phase} no-item", phase, f"Look into issues for {phase} that name no item.", [], label=f"{phase} issue", ctx=ctx,
                causes=[cite(None, "issue", i["inp"], i["rec"]) for i in issues[:1]], beside=side_rows)
    ctx.gap(f"GAP-no-item-{phase}", f"{noun(n, 'issue')} for {phase} {'names' if n == 1 else 'name'} no library item, so the lead names none.", "name the item in each issue",
            "person")
    return lead


def lesson_lead(held, ctx, lesson):
    src, ident, inp = lesson["src"], lesson["id"], lesson["inp"]
    lib = library_of(src["library"])
    if lib is None or not carriable(lib):
        ctx.gap(f"GAP-lesson-{ident}", f"The lesson {ident} names no library of the registry, so no lead can be addressed.",
                "state the library in the improvement record", "person")
        return None
    rest = [(inp.sha256, ident)]
    named = None
    snap = held.snaps.get(lib)
    if snap is not None and src["source_proposals"]:
        found, checked, _, _, _ = find_item({"subject": src["subject"], "id": ident}, src["source_proposals"][0], snap, None)
        named = found if checked else None
    lead = Lead(f"{lib} lesson:{ident}", lib, f"Look into the lesson {ident} for {lib}.", rest, label=f"lesson {ident}", ctx=ctx,
                causes=[cite(held, "record", inp, lesson["rec"])],
                concerns=[f"{lib}:{named}"] if named and carriable(named) and one_concern(f"{lib}:{named}") else [],
                beside=[side("Lesson", f"by {src['author']} ({src['kind']}): {src['subject']}", inp, ident, ctx=ctx),
                        side("Says", src["lessons"], inp, ident, ctx=ctx)])
    if named:
        lead.step("a-item", f"the item it concerns is {named}, found in the {lib} catalogue.", rests=rest)
    else:
        ctx.gap(f"GAP-lesson-item-{ident}", f"The lesson {ident} names no library item that a catalogue shows.",
                f"hand in the {lib} catalogue snapshot, or name the item in the lesson", "person")
    for number, row in enumerate(src["source_proposals"], 1):
        target = library_of(row["library"])
        if target is None or not carriable(target):
            ctx.gap(f"GAP-lesson-{ident}-{number}", f"A change of the lesson {ident} names no library of the registry.",
                    "state the library of each change in the improvement record", "person")
            continue
        said = ctx.fit(f"Change the content or plan of {target}" + (f" ({named})" if named and target == lib else "") + ": " + row["change"],
                       inp.name, 380)
        lead.propose(str(number), said, target, rest, {"kind": "lesson", "input": inp.sha256, "id": ident, "name": inp.name},
                     about=named if named and target == lib and carriable(named) else None)
    return lead


# ---------------------------------------------------------------- the document

def numbers(items):
    top = {kind: 0 for kind in PREFIX}
    for item in items:
        kind = item.get("kind")
        if kind not in PREFIX:
            continue
        found = re.fullmatch(PREFIX[kind] + r"-([0-9]{4,})", item.get("id", ""))
        if found:
            top[kind] = max(top[kind], int(found.group(1)))
    return top


def set_beside(item, rows):
    """17.3: `beside` is present only with at least one row; with none the key is left out."""
    if rows:
        item["beside"] = rows
    else:
        item.pop("beside", None)


def make_item(ident, piece, group, state, rests):
    item = phasedoc.new_item(ident, piece.kind, piece.text, state=state, rests_on=rests_rows(rests), recommended=piece.recommended,
                             because=piece.because, detail=piece.detail or detail_of(piece.to, piece.key), group=group, carried=piece.carried,
                             shown=piece.shown, beside=piece.beside, concerns=piece.concerns, legend=piece.legend,
                             for_=piece.to if piece.kind in PREFIX else None,
                             asks=ASKS.get(piece.kind) if piece.kind in PREFIX else None)
    item["sha256"] = phasedoc.item_sha256(item)
    return item


def merged(new_rests, old_item, handed):
    """The rows an item rests on: those found now, and those of the earlier item whose input was not handed in again (the same
    row of the same item is allowed: not handed in is not taken back)."""
    rows = {(r["input"], r["id"]) for r in new_rests}
    have = {i for _, i in rows}
    for row in (old_item or {}).get("rests_on", []):
        if row["input"] not in handed and row["id"] not in have:
            rows.add((row["input"], row["id"]))
    return sorted(rows, key=lambda p: (p[1], p[0]))


def build(loaded, case, made_at):
    """The data of the document (not yet sealed by `phasedoc.prepare`)."""
    ctx = Ctx()
    held = Held(loaded, ctx)
    old = held.old
    old_items = {i["id"]: dict(i) for i in old["items"]} if old else {}
    handed = loaded.hashes()
    by_hash = {i.sha256: i for i in loaded._all() if i.sha256}
    doc_hashes = {h for h, i in by_hash.items() if i.kind == "document"}
    leads = make_leads(held, ctx)

    # an item the ledger now scores done or met in every row: its lead is over. The joined lead is over when no item is left.
    settled = set()
    if held.ledger:
        rows_of = {}
        for row in held.ledger.rows:
            lib = library_of(row.library) if row.library else None
            if lib:
                rows_of.setdefault((lib, row.item), []).append(row)
        settled = {f"lead {lib} {item}" for (lib, item), rows in rows_of.items() if all(r.settled for r in rows)}
        settled.add("lead eval rows-left")
        settled.add("lead eval " + UNGRADED)
    ledger_rows = {r.cite for r in held.ledger.rows if r.citable} if held.ledger else set()

    live = {}
    for item in old_items.values():
        to, key = split_key(item)
        if key and item["state"] != "retired":
            live[key] = item
    top = numbers(old_items.values())

    def new_id(kind):
        top[kind] += 1
        return f"{PREFIX[kind]}-{top[kind]:04d}"

    final = {i: dict(item) for i, item in old_items.items()}
    for item in final.values():
        set_beside(item, [r for r in item.get("beside") or [] if r["label"] != ALSO])
    changes, proposed = {}, {r["id"]: dict(r) for r in (old or {}).get("proposed", [])}
    first = old is None
    stuck = {}

    def cause_for(lead):
        """(the cause, the further causes) the lead cites for being added or changed: a ledger row, an issue, an outcome or a lesson
        record handed in (A4), the first as `cause` and the others as `also` (C3); else the item of a plan document it rests on. A cycle
        handed only a ledger and issues needs no plan document."""
        if lead.causes:
            return lead.causes[0], lead.causes[1:]
        for h, i in lead.base:
            if h in doc_hashes:
                return {"kind": "upstream-item", "input": h, "id": i, "name": by_hash[h].name}, []
        return None, []

    def change_row(ident, what, cause, also):
        row = {"item": ident, "change": what, "cause": cause}
        if also:
            row["also"] = list(also)
        return row

    def keep(was, item):
        """The earlier item as it is, with what is beside it now: `beside` is outside the hash and a change of it alone is no change."""
        out = {**was, "rests_on": item["rests_on"]}
        out.pop("beside", None)
        if item.get("beside"):
            out["beside"] = item["beside"]
        return out

    for key, lead in sorted(leads.items(), key=lambda p: (p[1].to, p[0])):
        pieces = [Piece(LEAD, lead.key, lead.text, lead.to, lead.base, shown=lead.shown, beside=lead.beside, concerns=lead.concerns)] \
            + sorted(lead.pieces, key=lambda p: (p.kind != LOOK, p.key))
        cause, also = cause_for(lead)
        lead_missing = False
        lead_id = None
        for piece in pieces:
            is_prop = piece.kind == PROPOSAL
            was = live.get(piece.key)
            # a lead is grouped by the library it is addressed to; its steps (and the proposals for the same library) are
            # grouped under it, so that the text prints them directly under the lead
            group = f"for {piece.to}" if piece.kind == LEAD or lead_id is None or piece.to != lead.to else lead_id
            state = "proposed" if is_prop else "current"
            if was is None:
                if lead_missing or (not first and not is_prop and cause is None):
                    stuck[lead.fam] = ("added", lead)
                    lead_missing = lead_missing or piece.kind == LEAD
                    continue
                ident = new_id(piece.kind)
                lead_id = ident if piece.kind == LEAD else lead_id
                final[ident] = make_item(ident, piece, group, state, piece.rests)
                if is_prop:
                    proposed[ident] = {"id": ident, "item": None, "change": "added", "text": piece.text, "cause": piece.cause, "carried": piece.carried}
                elif not first:
                    changes[ident] = change_row(ident, "added", cause, also)
                continue
            ident = was["id"]
            lead_id = ident if piece.kind == LEAD else lead_id
            item = make_item(ident, piece, group, was["state"], merged(rests_rows(piece.rests), was, handed))
            if item["sha256"] == was["sha256"]:
                final[ident] = keep(was, item)
            elif was["state"] == "proposed":
                final[ident] = item
                if proposed.get(ident, {}).get("item", 1) is None:
                    proposed[ident] = {**proposed[ident], "text": piece.text}
            elif cause is None:
                stuck[lead.fam] = ("changed", lead)
            else:
                final[ident] = item
                changes[ident] = change_row(ident, "changed", cause, also)
    # the legend: what a lead, a look and a proposal are. It is made when the document holds any of them, and it is the same item every
    # cycle. Added in a later cycle than the first, it cites what the first lead cites.
    if any(i["kind"] in PREFIX and i["state"] != "retired" for i in final.values()):
        first_lead = next(iter(leads.values()), None)
        cause, also = cause_for(first_lead) if first_lead is not None else (None, [])
        for word, text in LEGEND:
            key, ident = f"legend {word}", f"WORD-{word}"
            piece = Piece(WORD, key, text, None, legend=True)
            piece.detail = key
            item = make_item(ident, piece, None, "current", [])
            was = live.get(key)
            if was is not None and was["sha256"] == item["sha256"]:
                continue
            if not first and cause is None:
                continue                                    # a later cycle that has nothing to cite for it leaves it as it was
            final[ident] = item
            if not first:
                changes[ident] = change_row(ident, "added" if was is None else "changed", cause, also)
    for fam, (what, lead) in sorted(stuck.items()):
        ctx.gap(f"GAP-kept-{fam.replace(' ', '-')}"[:99], f"The lead for {lead.label} of {lead.to} could not be {what} here: nothing handed "
                "in holds a ledger row, an issue, an outcome or a record to cite for it.", f"hand in the ledger, the issue or the record it rests on",
                "hub")

    # a lead the plan now lists as done by record while a ledger row says otherwise stays as it was; both are written beside it
    for (lib, item), (plan_input, rows) in sorted(held.clash.items()):
        was = live.get(f"lead {lib} {item}")
        if was is None or was["kind"] != LEAD or was["state"] == "retired" or f"lead {lib} {item}" in leads:
            continue
        old_beside = was.get("beside", [])
        kept = [r for r in old_beside if r["label"] == "Planned"] + [side("Lane", DONE_LANE, plan_input, item, ctx=ctx)] \
            + score_rows(held, ctx, rows) + [r for r in old_beside if r["label"] not in (*SCORE_LABELS, "Lane")]
        set_beside(final[was["id"]], [r for r in kept if r])

    # D5: an outcome says the item of a lead is done, and no ledger scores the item: the outcome is written beside the lead and a
    # proposed row suggests retiring it. The ledger is the accountable record, so the lead is retired only by the next ledger that
    # scores the item, or by a person's decision.
    scored = {(library_of(r.library), r.item) for r in held.ledger.rows} if held.ledger else set()
    newest = {}
    for outcome in held.outcomes:
        newest[(outcome["lib"], outcome["item"])] = outcome
    for (lib, item), outcome in sorted(newest.items(), key=lambda p: (str(p[0][0]), p[0][1])):
        was = live.get(f"lead {lib} {item}")
        if was is None or was["kind"] != LEAD or was["state"] != "current" \
                or (lib, item) in scored or outcome["rec"]["result"] != "done":
            continue
        rec = outcome["rec"]
        held.used.add(outcome["inp"].sha256)
        row = side("Outcome", f"{rec['result']}, {rec['by']}: " + (rec.get("what") or "no account was given"), outcome["inp"], rec.get("id"), ctx=ctx)
        set_beside(final[was["id"]], [r for r in final[was["id"]].get("beside", []) if r["label"] != "Outcome"] + [row])
        rid = f"RET-{was['id']}"
        if rid not in proposed:
            proposed[rid] = {"id": rid, "item": was["id"], "change": "retired", "cause": cite(held, "outcome", outcome["inp"], rec),
                             "text": f"Retire {was['id']} ({item} of {lib}): an outcome handed in says its item was done; the next ledger that scores it decides."}

    # retired: a lead whose item is now scored done or met in every row, with the ledger row as the cause
    if held.ledger_input is not None:
        for key, was in sorted(live.items()):
            if was["kind"] != LEAD or key not in settled or key in leads:
                continue
            fam = family_of(key)
            for k, i in sorted(live.items(), key=lambda p: p[1]["id"]):
                if family_of(k) != fam:
                    continue
                cause = retire_cause(i, held, ledger_rows, fam)
                if cause is None:
                    ctx.gap(f"GAP-kept-{i['id']}", f"{i['id']} could not be retired: the ledger holds no row to cite for it.",
                            "hand in the ledger that scored the item, or have a person decide", "hub")
                    continue
                final[i["id"]] = {**i, "state": "retired"}
                if i["kind"] == LEAD:                      # what the ledger says of it now goes beside it, the plan's text as it was
                    now = [r for r in held.ledger.rows if f"{library_of(r.library)} {r.item}" == fam]
                    was_beside = i.get("beside", [])
                    kept = [r for r in was_beside if r["label"] == "Planned"] + score_rows(held, ctx, now) \
                        + [r for r in was_beside if r["label"] not in SCORE_LABELS]
                    set_beside(final[i["id"]], kept)
                changes[i["id"]] = {"item": i["id"], "change": "retired", "cause": cause}
                proposed.pop(i["id"], None)
    elif old is not None and any(i["state"] != "retired" for i in old_items.values()):
        ctx.gap("GAP-recheck", "No ledger was handed in again: the leads of the earlier document were kept as they were.",
                "hand in the newest ledger", GUIDE)

    # a decision counts when a person made it, or when its maker was allowed to by a list at the level in force: `records.counts` is asked for
    # every one and LEARN never decides that itself. One that counts under an entry is applied as a person's would be.
    reads = []
    for inp, rec in held.decisions:
        about = rec["about"]
        shown = final.get(about["item"])
        counted, why, entry = records.counts(rec, {"library": TOKEN, "kind": shown["kind"] if shown else None, "change": None}, loaded)
        mark = {"kind": "decision", "input": inp.sha256, "id": rec["id"]}
        read = {**mark, "under": {"entry": entry["id"], "level": rec["under"]["level"]}} if entry else mark
        cause = {**mark, "name": inp.name}
        also = [{"kind": "record", "input": rec["under"]["actions_sha256"], "id": entry["id"]}] if entry else []
        if not counted:
            ctx.skip(inp, "counts for nothing: " + why, False)
            reads.append({**mark, "effect": "counts-for-nothing"})
            continue
        now = final.get(about["item"])
        row = proposed.get(about.get("proposal")) if isinstance(about.get("proposal"), str) else None
        if row is not None and row["item"] is not None:              # a proposed change to an existing item: retiring a lead
            if now is None or row["item"] != about["item"] or about["item_sha256"] != now["sha256"]:
                reads.append({**read, "effect": "stale"})
                continue
            applied = rec["decision"] == "accept" and now["state"] != "retired"
            if applied:
                final[about["item"]] = {**now, "state": "retired"}
                changes[about["item"]] = change_row(about["item"], "retired", cause, also)
            proposed.pop(row["id"], None)
            reads.append({**read, "effect": "applied" if applied else "nothing-to-change"})
            continue
        if now is not None and now["kind"] == PROPOSAL and now["state"] == "proposed" and proposed.get(about["item"], {}).get("item", 1) is None:
            # E1 (c): a lesson is applied by the module it is for. LEARN shows the decision beside the proposal and changes nothing.
            if about["item_sha256"] != now["sha256"]:
                reads.append({**read, "effect": "stale"})
                continue
            said = side("Decided", f"{rec['decision']}, {rec['by']}, {rec['made_at'][:10]}", inp, rec["id"], ctx=ctx)
            final[about["item"]] = {**now, "beside": [*now.get("beside", []), said]}
            reads.append({**read, "effect": "nothing-to-change"})
            continue
        fits = now is not None and (about["item_sha256"] == now["sha256"] or proposed.get(about["item"], {}).get("item", 1) is None)
        if not fits or (now["state"] == "retired" and rec["decision"] == "accept"):
            reads.append({**read, "effect": "stale"})
            continue
        before = now["state"]
        if rec["decision"] == "accept" and before == "proposed":
            final[about["item"]] = {**now, "state": "current"}
        elif rec["decision"] == "reject" and before != "retired":
            final[about["item"]] = {**now, "state": "retired"}
        after = final[about["item"]]["state"]
        if after != before:
            proposed.pop(about["item"], None)
            changes[about["item"]] = change_row(about["item"], "added" if after == "current" else "retired", cause, also)
        reads.append({**read, "effect": "applied" if after != before else "nothing-to-change"})
    # revision 6, section 7: what became of what was recommended to each maker, and a look for the hub where most of it was approved as it stood
    origins = origin_counts(loaded)
    deciders = {}
    for inp, rec in loaded.records(records.DECISION):
        if not records.problems(rec):
            deciders.setdefault(rec["by"], []).append((rec["made_at"], inp, rec))
    for maker, found in sorted(origins.items()):
        key, was = f"look hub origin {maker_key(maker)}", None
        was = live.get(key)
        ours = sorted(deciders.get(maker, []), key=lambda d: (d[0], d[1].sha256))
        rests = [(i.sha256, r["id"]) for _, i, r in ours if r.get("origin") in (APPROVED, MODIFIED, REJECTED)]
        cause = cite(held, "record", ours[-1][1], ours[-1][2]) if ours else None
        if wants_look(found):
            piece = Piece(LOOK, key, ctx.fit(ORIGIN_LOOK.format(maker=maker), "a decision"), "hub", rests, carried=True, recommended=False)
            if was is None:
                if first or cause is not None:
                    ident = new_id(LOOK)
                    final[ident] = make_item(ident, piece, "for hub", "current", piece.rests)
                    if not first:
                        changes[ident] = change_row(ident, "added", cause, [])
                continue
            item = make_item(was["id"], piece, "for hub", was["state"], merged(rests_rows(piece.rests), was, handed))
            if item["sha256"] == was["sha256"]:
                final[was["id"]] = keep(was, item)
            else:
                final[was["id"]] = item
                changes[was["id"]] = change_row(was["id"], "changed", cause, [])
        elif was is not None and cause is not None and final[was["id"]]["state"] != "retired":
            final[was["id"]] = {**was, "state": "retired"}                      # the share is below the level now: the look is over
            changes[was["id"]] = change_row(was["id"], "retired", cause, [])
    same_item(final, changes, proposed, ctx)
    # a lesson and an issue are read; each only proposes
    reads += [{"kind": "lesson", "input": l["inp"].sha256, "id": l["id"], "effect": "nothing-to-change"} for l in held.lessons]
    reads += [{"kind": "lesson", "input": i["inp"].sha256, "id": i["lesson"], "effect": "nothing-to-change"} for i in held.issues]

    # the gaps that are about the inputs as a whole
    if not loaded.usable():
        ctx.gap("GAP-input", "Nothing usable was handed in.", "hand in " + NEEDS, "hub")
    elif held.ledger is None:
        ctx.gap("GAP-no-ledger", "No scored ledger was handed in: no item was scored, so leads come only from issues and lessons.",
                "hand in the ledger EVAL filled", GUIDE)
    elif held.ledger.guide and held.guide is None:
        ctx.gap("GAP-guide", "The ledger was scored against a guide that was not handed in, so its rows are not tied to the guide's.",
                "hand in the guide document the ledger names", GUIDE)
    if held.ledger and not held.ledger.rows:
        ctx.gap("GAP-ledger-empty", "The ledger holds no row.", "hand in a filled ledger", GUIDE)
    for out in held.outcomes:
        if out["inp"].sha256 not in held.used:
            ctx.skip(out["inp"], "an outcome goes to EVAL: it is shown beside a lead only where one is made for its item, and then only the newest"
                     , False)
    ctx.settle()
    for name in sorted(ctx.cuts):
        ctx.unused.append({"name": name, "why": "a text of it was cut at 400 characters", "fault": True})
    items = order(final)
    proposed = [r for r in proposed.values() if (r["id"] in final and final[r["id"]]["state"] == "proposed" and r["item"] is None)
                or (r["item"] is not None and r["item"] in final and final[r["item"]]["state"] != "retired")]
    data = {
        "library": TOKEN, "version": __version__, "case": case, "made_at": made_at, "built_from": loaded.built_from(),
        "revised_from": {"name": held.old_input.name, "sha256": old["sha256"]} if old else None,
        "items": items, "assumptions": assumptions(held, ctx) + origin_rows(origins, ctx), "gaps": sorted(ctx.gaps.values(), key=lambda g: g["id"]),
        "changes": [changes[i] for i in sorted(changes)], "proposed": sorted(proposed, key=lambda r: r["id"]), "asked": [],
        "answers": [], "read": sorted(reads, key=lambda r: (r["kind"], r["id"], r["input"])),
        "unused": sorted(({**r} for r in ctx.unused + loaded.unused()), key=lambda r: (r["name"], r["why"], r.get("role", ""))),
        "suggested_timing": [{"text": "Run this again when the next scored ledger is handed in.", "label": "suggestion"}],
    }
    data["headline"] = headline(items, data, intent_count(held))
    return data


def retire_cause(item, held, ledger_rows, fam):
    """The cause of retiring an item: a row of the ledger now handed in (17.5, A4): the item's own row where it has one, else a row
    the item rested on, else the first row of the ledger."""
    rows = [r.cite for r in held.ledger.rows if r.citable and f"{library_of(r.library)} {r.item}" == fam]
    rested = [r["id"] for r in item.get("rests_on", []) if r["id"] in ledger_rows]
    pick = next(iter(sorted(rows)), None) or next(iter(rested), None) or next(iter(sorted(ledger_rows)), None)
    if pick is None:
        return None
    return {"kind": "ledger-row", "input": held.ledger_input.sha256, "id": pick, "name": held.ledger_input.name}


def order(final):
    """The items in the order they are written: by the library each is addressed to, then by the number of the lead each concerns (a lead's
    ID read by its numeric part, new and carried alike), the lead, its steps, then its proposals."""
    kind = {LEAD: 0, LOOK: 1, PROPOSAL: 2}

    def number(ident):
        found = re.search(r"(\d+)\s*$", ident)
        return (0, int(found.group(1)), ident) if found else (1, 0, ident)

    lead_of_family = {}
    for item in final.values():
        to, key = split_key(item)
        if item["kind"] == LEAD and key:
            lead_of_family[(to or "", family_of(key))] = item["id"]

    def at(item):
        to, key = split_key(item)
        fam = family_of(key) if key else item["id"]
        return (to or "", number(lead_of_family.get((to or "", fam), item["id"])), fam, kind.get(item["kind"], 3), key or item["id"])

    return sorted(final.values(), key=at)


def assumptions(held, ctx):
    rows = []
    if held.ledger:
        rows.append({"id": "ASM-scores", "text": "Every score and reason is shown as the scorer wrote it: LEARN does not re-score.",
                     "stands_for": "EVAL's reading"})
        rows.append({"id": "ASM-measures", "text": "A measure row concerns the item its row names.",
                     "stands_for": "which item a measure belongs to"})
        if held.ledger.unknown_keys:
            rows.append({"id": "ASM-ledger-keys", "text": "The ledger holds keys this module does not read (" + ", ".join(held.ledger.unknown_keys[:8])
                         + ("..." if len(held.ledger.unknown_keys) > 8 else "") + "): they are left as they are and not used.",
                         "stands_for": "what those keys mean"})
        if held.ledger.unplanned:
            n = held.ledger.unplanned
            rows.append({"id": "ASM-unplanned", "text": f"{n} {'row' if n == 1 else 'rows'} of the ledger {'is' if n == 1 else 'are'} marked unplanned "
                         f"and {'names' if n == 1 else 'name'} no item: counted, and no lead is made.", "stands_for": "whatever work no plan asked for"})
    if held.ledger and held.ledger.items:
        if held.ledger.graded:
            rows.append({"id": "ASM-intent", "text": "Each intent grade is shown as the scorer wrote it, apart from the score: LEARN grades neither.",
                         "stands_for": "the scorer's reading of what was wanted"})
        else:
            rows.append({"id": "ASM-no-intent", "text": "The ledger carries no intent grade (an older ledger, still valid): the scores are read alone.",
                         "stands_for": "whether the work served what was wanted"})
    older = sum(1 for r in (held.ledger.rows if held.ledger else []) if held.reading(r) == "older")
    if older:
        rows.append({"id": "ASM-older-ledger", "text": f"The ledger is of an older shape: in {older} {'row' if older == 1 else 'rows'} `item_sha256` holds the hash of "
                     "the guide's row, not of the plan item, so those rows are compared with the guide's row and no gap is made for them.",
                     "stands_for": "which hash an older ledger holds"})
    if ctx.aside:
        n = ctx.aside
        rows.append({"id": "ASM-not-work", "text": f"{n} ledger {'row' if n == 1 else 'rows'} not scored done or met {'was' if n == 1 else 'were'} set aside: "
                     "the item is not work an operator can do (a limit, a goal, an effect) or no handed-in document holds it as such, so no "
                     "lead is made for it and it is not counted among the rows left unknown.",
                     "stands_for": "which items are work an operator can do"})
    if held.issues:
        rows.append({"id": "ASM-issues", "text": "An issue that names an item is about that item, whatever its date.",
                     "stands_for": "which item each issue concerns"})
    return rows


def origin_counts(loaded):
    """{maker: {origin word: count}} over the decisions handed in that are whole (each distinct record once, whatever it is about), or {} where
    no decision carries an `origin` (nothing is then said). A maker's name is handed-in text and is only carried."""
    seen, found, stated = set(), {}, False
    for inp, rec in loaded.records(records.DECISION):
        if inp.sha256 in seen or records.problems(rec):
            continue
        seen.add(inp.sha256)
        word = rec["origin"] if "origin" in rec else "not stated"
        stated = stated or "origin" in rec
        found.setdefault(rec["by"], dict.fromkeys(ORIGIN_WORDS, 0))[word] += 1
    return found if stated else {}


def reviewed(counts):
    """(approved as it stood, all that were recommended) for one maker's counts."""
    total = counts[APPROVED] + counts[MODIFIED] + counts[REJECTED]
    return counts[APPROVED], total


def wants_look(counts):
    approved, total = reviewed(counts)
    return total >= LOOK_OVER and approved * LOOK_SHARE[1] >= LOOK_SHARE[0] * total


def maker_key(maker):
    return phasedoc.sha256(maker)[:12]


def origin_rows(counts, ctx):
    """The `assumptions` rows that show the counts, one for each maker, and the one that states the method: counts, never a verdict."""
    if not counts:
        return []
    rows = [{"id": "ASM-origin-method", "stands_for": "what became of what was recommended to a maker", "text":
             f"Decisions handed in are counted for each maker by origin; the share is approved as it stood over approved, modified and rejected. "
             f"Where it is {LOOK_SHARE[0] / LOOK_SHARE[1]} or more over at least {LOOK_OVER} such decisions a look is added for the hub: "
             "these two numbers are LEARN's defaults. It is a place to look, never a fault and never a cause."}]
    for maker, found in sorted(counts.items()):
        approved, total = reviewed(found)
        share = f"{approved / total:.2f} ({approved} of {total})" if total else "none recommended"
        said = ", ".join(f"{word} {found[word]}" for word in ORIGIN_WORDS)
        rows.append({"id": "ASM-origin-" + maker_key(maker), "stands_for": "what became of what was recommended to this maker", "carried": True,
                     "text": ctx.fit(f"{maker}: {said}; share approved as it stood {share}.", "a decision")})
    return rows


def same_item(final, changes, proposed, ctx):
    """Revision 6, section 5 (patch 1, P3, P4): two or more rows of this document that came from a proposal or a decision and concern the same
    item (waiting, or applied here) each carry a `beside` row `Also about this item`, `{label, id, text}` with no `input`, naming each other row by its
    ID in THIS document; ONE gap for a person for each item they concern, naming that item (Q2), while at least one of them waits. Made afresh for every document. Nothing here chooses between
    them. A waiting row concerns the item it changes, else itself; an applied row, the item it changed."""
    rows = {}
    for row in proposed.values():
        rows.setdefault(row["item"] or row["id"], {})[row["id"]] = (row["text"], True)
    for row in changes.values():
        if row["cause"].get("kind") in ("decision", "proposal"):
            rows.setdefault(row["item"], {})[row["item"]] = (final.get(row["item"], {}).get("text", ""), False)
    for concerned, held in sorted(rows.items()):
        if len(held) < 2 or concerned not in final:
            continue
        beside = {}
        for name in sorted(held):
            target = name if name in final else concerned
            for other, (said, _) in sorted(held.items()):
                if other != name and said.strip():
                    beside.setdefault(target, {})[other] = {"label": ALSO, "id": other, "text": ctx.fit(said, "a row")}
        for target, found in beside.items():
            set_beside(final[target], [r for r in final[target].get("beside", []) if r["label"] != ALSO] + [r for _, r in sorted(found.items())])
        if any(w for _, w in held.values()):                    # one gap for each item the rows concern, while at least one of them waits
            gap = "GAP-same-item-" + re.sub(r"[^A-Za-z0-9]+", "-", concerned).strip("-")
            ctx.gap(gap, f"these concern {concerned} and may not all be wanted", "decide which of them is wanted; deciding one does not decide the other", "person")
            ctx.gaps[gap]["items"] = sorted(held)


def intent_count(held):
    """The sentence that says how many pieces of work were graded each of the four words, or None where the ledger holds no intent grade (an
    older ledger) or no ledger was handed in. A count, nothing else: it is no verdict."""
    if not held.ledger or not held.ledger.graded:
        return None
    found = held.ledger.counts()
    said = ", ".join(f"{found[word]} {word}" for word in ledgers.INTENT_WORDS)
    return f"Intent graded: {said}" + (f" ({found['none']} with no grade)." if found["none"] else ".")


def headline(items, data, counted=None):
    leads = [i for i in items if i["kind"] == LEAD and i["state"] != "retired"]
    props = [i for i in items if i["kind"] == PROPOSAL and i["state"] == "proposed"]
    if not data["built_from"] and not data["unused"]:
        return "Nothing was handed in: it says what it needs."
    if not leads and not props:
        return "Nothing to look into: no item was left undone or unmet in what was handed in." + (f" {counted}" if counted else "")
    return (f"{len(leads)} {'lead says' if len(leads) == 1 else 'leads say'} where to look; {len(props)} "
            f"{'proposal waits' if len(props) == 1 else 'proposals wait'} for a person. Nothing here says why." + (f" {counted}" if counted else ""))


def narrow_to(data, token):
    """The same document narrowed to the leads, steps and proposals addressed to one module; the headline says how many others
    were left out. A view (17.3, A8) for the receiving module: it carries `view_of`, the data hash of the full document, and
    `view_for`; it is never written with --out and is not a case document."""
    keep = {i["id"] for i in data["items"] if split_key(i)[0] == token or i.get("legend")}
    left = [i for i in data["items"] if i["id"] not in keep and i["kind"] in (LEAD, PROPOSAL) and i["state"] != "retired"]
    out = {k: v for k, v in data.items() if k not in ("text_sha256", "sha256", "for_a_person")}
    out["view_of"], out["view_for"] = data["sha256"], token
    out["items"] = [i for i in data["items"] if i["id"] in keep]
    out["changes"] = [c for c in data["changes"] if c["item"] in keep]
    out["proposed"] = [p for p in data["proposed"] if p["id"] in keep]
    mine = len([i for i in out["items"] if i["kind"] in (LEAD, PROPOSAL) and i["state"] != "retired"])
    out["headline"] = (f"For {token}: {mine} {'lead or proposal' if mine == 1 else 'leads and proposals'} addressed to it; "
                       f"{len(left)} addressed to other modules {'was' if len(left) == 1 else 'were'} left out.")
    return out
