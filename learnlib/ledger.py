"""A filled `eval-ledger/1` (EVAL's scored ledger) read as HOSTILE input, for `learn phase`.

The shape it is held to is what EVAL writes (`evallib ledger new`, and the examples EVAL ships). The top keys are `schema`,
`guide` (the data hash of the guide it was scored against), `by`, `made_at`, and a list of `[[row]]` tables. A row has `row`
(its own ID, the one a lead can rest on), `kind` (`row`, `measure-row`; an objective has none and holds `read`), `library`,
`item`, `item_sha256`, `score`, `reason`, `evidence`, and optionally `row_sha256`, `key`, `replaces` (the `key` of the row it replaces),
`unplanned` and, for an objective, `read`. The score words:

    an item       done, done-differently, partly, not-done, not-applicable, unknown
    a measure     met, not-met, no-value, no-target, unknown
    an objective  met, partly-met, not-met, unknown   (it holds `read`)

Since revision 5 (E3) `item_sha256` is the hash of the SCORED ITEM in its own document and `row_sha256` the hash of the guide's row; a ledger
made before holds the guide row's hash in `item_sha256` and has no `row_sha256` (`phase.Held.reading` tells the two apart).

An item row may also carry the INTENT GRADE: `intent` (`meets intent`, `partly meets intent`, `does not meet intent`, `cannot tell`) and `intent_why`.
It says whether the work served what was wanted; the score says whether it was done. The two are read apart and never against each other here
(`phase.Held.combo` is where a lead is worded for the pairs that matter). A ledger with no `intent` key on any item row is an older ledger, and
a valid one. A word that is none of the four is kept in `intent_odd` and the row is read with no grade. Neither key touches a hash or a score.

Nothing here scores anything: the words are the scorer's and are carried as they were written. A row that cannot be read (a
blank score is one: nothing was scored) is left out and counted, never a refusal and never a traceback. Objectives are
written under their own list, `[[objective]]`; since revision 3 (C2) the registry lists both `row` and `objective` as citable, so an
objective is read, grouped with its item and cited like any row. A row is cited as `<row>#<key>` where it has a `key`, else as `<row>`
(`Row.cite`). A correction is a new row that has the same `row`, a new unique `key` and `replaces`, the
`key` of the row it replaces (a row with no `key` is called by its `row`); the replaced row is set aside. A row marked `unplanned` that names no item is a record, not a lead: it is
counted and left out of the leads. A key LEARN does not know is kept in `unknown_keys` and said in a note.
"""

import re

from .spine import phasedoc
from .spine.text import HEX, is_time, one_line

SCHEMA = "eval-ledger/1"
ITEM_SCORES = ("done", "done-differently", "partly", "not-done", "not-applicable", "unknown")
MEASURE_SCORES = ("met", "not-met", "no-value", "no-target", "unknown")
# the intent grade of a piece of work (a row of kind `row`): a different question from the score
MEETS, PARTLY, NOT_MEET, CANNOT = "meets intent", "partly meets intent", "does not meet intent", "cannot tell"
INTENT_WORDS = (MEETS, PARTLY, NOT_MEET, CANNOT)
OBJECTIVE_SCORES = ("met", "partly-met", "not-met", "unknown")
# a score that needs no look: the work is done, the target met, or nothing applies
SETTLED = ("done", "met", "not-applicable", "no-target")
ROWS_CAP = 5000
TOP_KEYS = ("schema", "guide", "by", "made_at", "row", "objective")
ROW_KEYS = ("row", "kind", "key", "replaces", "unplanned", "library", "item", "item_sha256", "row_sha256", "score", "reason", "evidence", "read",
            "intent", "intent_why")
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:@-]{0,99}")
WORDS = re.compile(r"[a-z]+(?:-[a-z]+)*")
# a run of seven or more hex digits that holds a digit, or any run of 32: what a checker takes for a hash or the prefix of one
HEXLIKE = re.compile(r"(?<![0-9A-Fa-f])(?=[0-9a-fA-F]*[0-9])[0-9a-fA-F]{7,}(?![0-9A-Fa-f])|[0-9a-fA-F]{32,}")


def carriable(*parts):
    """Whether IDs can be written into an item as they are: plain tokens, with nothing in them a checker takes for a hash, a
    time or a path."""
    return all(isinstance(p, str) and TOKEN.fullmatch(p) and not HEXLIKE.search(p)
               and not (phasedoc._CLOCK.search(p) or phasedoc._COMPACT.search(p) or phasedoc._PATH.search(p)) for p in parts)


class Row:
    def __init__(self, row, library, item, item_sha256, score, kind, reason, unplanned, replaces, key=None, citable=True, row_sha256=None,
                 intent=None, intent_why="", intent_keyed=False, intent_given=False):
        self.row, self.library, self.item, self.item_sha256 = row, library, item, item_sha256
        self.row_sha256 = row_sha256                # revision 5 (E3): the hash of the guide row it was scored on; an older ledger has none
        self.score, self.kind, self.reason, self.unplanned, self.replaces, self.key = score, kind, reason, unplanned, replaces, key
        self.intent, self.intent_why = intent, intent_why       # the grade as written (one of INTENT_WORDS) and its one line, else None and ""
        self.intent_given = intent_given                        # the key holds something
        self.intent_keyed = intent_keyed                        # the row has an `intent` key at all, whatever it holds
        self.listed = True
        self.citable = citable                      # revision 3 (C2): a row of either list can be cited

    @property
    def settled(self):
        return self.score in SETTLED

    @property
    def cite(self):
        """How a cause or a `rests_on` row cites it (17.4, C2): `<row>#<key>` where it has a `key`, else `<row>`."""
        return f"{self.row}#{self.key}" if self.key else self.row

    @property
    def called(self):
        """What another row's `replaces` calls this row: its `key`, else its `row`."""
        return self.key or self.row


class Ledger:
    def __init__(self, made_at, by, guide, rows, bad, unknown_keys=(), unplanned=0, replace_notes=()):
        self.made_at, self.by, self.guide, self.rows, self.bad = made_at, by, guide, rows, bad
        self.unplanned_ids = []                         # the row IDs of the unplanned rows that name no item
        self.replace_notes = list(replace_notes)        # a `replaces` that was not honoured: both rows are kept
        self.unknown_keys, self.unplanned = sorted(unknown_keys), unplanned

    def hold_to_guide(self, holds):
        """A row ID the guide holds is a row of the guide, never unplanned: such a row is left out and said (its item is unnamed), not counted
        as work no plan asked for. Returns the row IDs so treated."""
        wrong = [i for i in self.unplanned_ids if holds(i)]
        if wrong:
            self.unplanned_ids = [i for i in self.unplanned_ids if i not in wrong]
            self.unplanned -= len(wrong)
            self.bad += [f"{i}: marked unplanned, but the guide holds this row, so it is a row of the plan with no item named; left out" for i in wrong]
        return wrong

    @property
    def items(self):
        """The rows that are a piece of work (kind `row`): the only rows an intent grade belongs to."""
        return [r for r in self.rows if r.kind == "item"]

    @property
    def graded(self):
        """Whether any piece of work carries an `intent` key. A ledger where none does is an older ledger, and a valid one."""
        return any(r.intent_keyed for r in self.items)

    @property
    def intent_odd(self):
        """The IDs of the rows whose `intent` holds a word that is none of the four."""
        return sorted({r.row for r in self.items if r.intent_keyed and r.intent is None and r.intent_given})

    def counts(self):
        """{word: how many pieces of work were graded that word}, the four words always present; `none` is how many carry no grade."""
        found = {word: sum(1 for r in self.items if r.intent == word) for word in INTENT_WORDS}
        found["none"] = sum(1 for r in self.items if r.intent is None)
        return found


def _text(value):
    return one_line(value)[0] if isinstance(value, str) else ""


def _kind_of(raw, score):
    """(kind, the words of that kind): the row's own `kind` or its `read` says what it is; else the score word does."""
    if "read" in raw or raw.get("kind") == "objective":
        return "objective", OBJECTIVE_SCORES
    if raw.get("kind") == "measure-row" or (raw.get("kind") in (None, "") and score in MEASURE_SCORES and score != "unknown"):
        return "measure", MEASURE_SCORES
    return "item", ITEM_SCORES


def _row(raw):
    """(Row, None) or (None, why)."""
    if not isinstance(raw, dict):
        return None, "a row that is not a table"
    ident = raw.get("row")
    if not carriable(ident):
        return None, "a row with no plain ID LEARN can carry"
    score = raw.get("score")
    if not isinstance(score, str) or not score:
        return None, f"{ident}: not scored"
    kind, words = _kind_of(raw, score)
    if score not in words:
        return None, f"{ident}: the score is not one the ledger has"
    item = raw.get("item")
    unplanned = raw.get("unplanned") is True
    if unplanned and item in (None, ""):
        item = ""
    elif not carriable(item):
        return None, f"{ident}: no plain item ID LEARN can carry"
    said = _text(raw.get("intent")) if kind == "item" else ""
    sha, guide_sha = raw.get("item_sha256"), raw.get("row_sha256")
    replaces, key = raw.get("replaces"), raw.get("key")
    return Row(ident, _text(raw.get("library")), item, sha if isinstance(sha, str) and HEX.fullmatch(sha) else None, score, kind,
               _text(raw.get("reason")), unplanned,
               replaces if isinstance(replaces, str) and TOKEN.fullmatch(replaces) else None,
               key if isinstance(key, str) and TOKEN.fullmatch(key) else None,
               row_sha256=guide_sha if isinstance(guide_sha, str) and HEX.fullmatch(guide_sha) else None,
               intent=said if said in INTENT_WORDS else None, intent_why=_text(raw.get("intent_why")) if said in INTENT_WORDS else "",
               intent_keyed=kind == "item" and "intent" in raw, intent_given=bool(said)), None


def read(value):
    """(Ledger, None), or (None, why) for a record that cannot be held as a ledger at all."""
    if not isinstance(value, dict) or value.get("schema") != SCHEMA:
        return None, "not a ledger"
    rows = value.get("row", [] if isinstance(value.get("objective"), list) else None)      # `row` and `objective` are each optional
    if not isinstance(rows, list):
        return None, "a ledger with no list of rows"
    objectives = value.get("objective") if isinstance(value.get("objective"), list) else []
    made_at = value.get("made_at")
    if made_at is not None and not is_time(made_at):
        return None, "a ledger whose made_at is not a UTC time"
    guide = value.get("guide")
    guide = guide if isinstance(guide, str) and HEX.fullmatch(guide) else None
    kept, bad, seen = [], [], set()
    unknown = {str(k) for k in value if k not in TOP_KEYS}
    every = [(raw, True) for raw in rows[:ROWS_CAP]] + [(raw, False) for raw in objectives[:ROWS_CAP]]
    for raw, citable in every:
        if isinstance(raw, dict):
            unknown |= {str(k) for k in raw if k not in ROW_KEYS}
        row, why = _row(raw if citable or not isinstance(raw, dict) else {**raw, "read": raw.get("read", [])})
        if row is None:
            bad.append(why)
            continue
        row.listed = citable                            # the list it came from: `row` or `objective`
        kept.append(row)
    if len(rows) > ROWS_CAP:
        bad.append(f"cut: {len(rows) - ROWS_CAP} rows after the first {ROWS_CAP} were not read")
    # `replaces` is honoured only for a row of the same `row` ID (the rule EVAL's check holds a ledger to): anything else is kept and noted
    bykey, unique, notes = {}, [], []
    for row in kept:
        if row.called in bykey:
            bad.append(f"{row.row}: the key {row.called} is used twice, the later row is left out")
            continue
        bykey[row.called] = row
        unique.append(row)
    edge = {}
    for row in unique:
        if not row.replaces:
            continue
        target = bykey.get(row.replaces)
        if target is None:
            notes.append(f"{row.row}: replaces {row.replaces}, which is no row's key in the ledger; nothing is set aside")
        elif target is row:
            notes.append(f"{row.row}: a row cannot replace itself; nothing is set aside")
        elif target.row != row.row:
            notes.append(f"{row.row}: replaces {row.replaces}, a row of {target.row}, another guide row; both rows are kept")
        else:
            edge[id(row)] = target
    cyclic = set()
    for row in unique:
        walk, here = [], row
        while id(here) in edge and id(here) not in cyclic and all(here is not w for w in walk):
            walk.append(here)
            here = edge[id(here)]
        if any(here is w for w in walk):
            cyclic |= {id(w) for w in walk[[i for i, w in enumerate(walk) if w is here][0]:]}
    for row in unique:
        if id(row) in cyclic:
            notes.append(f"{row.row}: its replacements form a cycle; nothing is set aside")
    replaced = {id(t) for k, t in edge.items() if k not in cyclic}
    live = []
    for row in unique:
        if id(row) in replaced:
            continue                                    # a correction names it: the earlier row is set aside
        if (row.row, row.listed) in seen:
            bad.append(f"{row.row}: the ID is used twice, the later row is left out")
            continue
        seen.add((row.row, row.listed))
        live.append(row)
    planned = [r for r in live if r.item]
    unplanned_ids = [r.row for r in live if not r.item]
    plain = {k for k in unknown if carriable(k)}
    got = Ledger(made_at, _text(value.get("by")), guide, planned, bad, plain | ({"(more keys that are not plain words)"} if plain != unknown else set()),
                  len(live) - len(planned), notes)
    got.unplanned_ids = unplanned_ids
    return got, None
