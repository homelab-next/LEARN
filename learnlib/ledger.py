"""A filled `eval-ledger/1` (EVAL's scored ledger) read as HOSTILE input, for `learn phase`.

The shape it is held to (it is written by EVAL, which is built apart from this library, so this is the shape LEARN was told):
the top keys `schema`, `guide` (the data hash of the guide it was scored against), `by`, `made_at`, and a list of `[[row]]`
tables. A row has `row` (its own ID), `library`, `item`, `item_sha256`, `score`, `reason`, `evidence`, and optionally
`unplanned`, `replaces` and, for an objective, `read`. The score words:

    an item       done, done-differently, partly, not-done, not-applicable, unknown
    a measure     met, not-met, no-value, no-target
    an objective  met, partly-met, not-met, unknown   (it carries `read`)

Nothing here scores anything: the words are the scorer's and are carried as they were written. A row that cannot be read is
left out and counted, never a refusal and never a traceback. A row that no other row replaces is a row; a row that another
names in `replaces` is set aside.
"""

import re

from .spine import phasedoc
from .spine.text import HEX, is_time, one_line

SCHEMA = "eval-ledger/1"
ITEM_SCORES = ("done", "done-differently", "partly", "not-done", "not-applicable", "unknown")
MEASURE_SCORES = ("met", "not-met", "no-value", "no-target")
OBJECTIVE_SCORES = ("met", "partly-met", "not-met", "unknown")
# a score that needs no look: the work is done, the target met, or nothing applies
SETTLED = ("done", "met", "not-applicable", "no-target")
ROWS_CAP = 5000
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:@-]{0,99}")
WORDS = re.compile(r"[a-z]+(?:-[a-z]+)*")
# a run of seven or more hex digits that holds a digit, or any run of 32: what a checker takes for a hash or the prefix of one
HEXLIKE = re.compile(r"(?<![0-9A-Fa-f])(?=[0-9a-fA-F]*[0-9])[0-9a-fA-F]{7,}(?![0-9A-Fa-f])|[0-9a-fA-F]{32,}")


def carriable(*parts):
    """Whether IDs can be written into an item's detail: plain tokens, and none of the outcome words (a detail holds none)."""
    return all(isinstance(p, str) and TOKEN.fullmatch(p) and not (set(WORDS.findall(p.lower())) & set(phasedoc.OUTCOME_WORDS))
               and not HEXLIKE.search(p) and not (phasedoc._CLOCK.search(p) or phasedoc._COMPACT.search(p) or phasedoc._PATH.search(p))
               for p in parts)


class Row:
    def __init__(self, row, library, item, item_sha256, score, kind, reason, unplanned, replaces):
        self.row, self.library, self.item, self.item_sha256 = row, library, item, item_sha256
        self.score, self.kind, self.reason, self.unplanned, self.replaces = score, kind, reason, unplanned, replaces

    @property
    def settled(self):
        return self.score in SETTLED


class Ledger:
    def __init__(self, made_at, by, guide, rows, bad):
        self.made_at, self.by, self.guide, self.rows, self.bad = made_at, by, guide, rows, bad


def _text(value):
    return one_line(value)[0] if isinstance(value, str) else ""


def _row(raw):
    """(Row, None) or (None, why)."""
    if not isinstance(raw, dict):
        return None, "a row that is not a table"
    ident = raw.get("row")
    if not carriable(ident):
        return None, "a row with no plain ID LEARN can carry (no outcome word in it)"
    score = raw.get("score")
    if not isinstance(score, str):
        return None, f"{ident}: no score"
    if raw.get("read") not in (None, ""):
        kind, words = "objective", OBJECTIVE_SCORES
    elif score in MEASURE_SCORES:
        kind, words = "measure", MEASURE_SCORES
    else:
        kind, words = "item", ITEM_SCORES
    if score not in words:
        return None, f"{ident}: the score is not one the ledger has"
    item = raw.get("item")
    if not carriable(item):
        return None, f"{ident}: no plain item ID LEARN can carry"
    sha = raw.get("item_sha256")
    replaces = raw.get("replaces")
    return Row(ident, _text(raw.get("library")), item, sha if isinstance(sha, str) and HEX.fullmatch(sha) else None, score, kind,
               _text(raw.get("reason")), raw.get("unplanned") is True,
               replaces if isinstance(replaces, str) and TOKEN.fullmatch(replaces) else None), None


def read(value):
    """(Ledger, None), or (None, why) for a record that cannot be held as a ledger at all."""
    if not isinstance(value, dict) or value.get("schema") != SCHEMA:
        return None, "not a ledger"
    rows = value.get("row")
    if not isinstance(rows, list):
        return None, "a ledger with no list of rows"
    made_at = value.get("made_at")
    if made_at is not None and not is_time(made_at):
        return None, "a ledger whose made_at is not a UTC time"
    guide = value.get("guide")
    guide = guide if isinstance(guide, str) and HEX.fullmatch(guide) else None
    kept, bad, seen = [], [], set()
    for raw in rows[:ROWS_CAP]:
        row, why = _row(raw)
        if row is None:
            bad.append(why)
        elif row.row in seen:
            bad.append(f"{row.row}: the ID is used twice, the later row is left out")
        else:
            seen.add(row.row)
            kept.append(row)
    if len(rows) > ROWS_CAP:
        bad.append(f"cut: {len(rows) - ROWS_CAP} rows after the first {ROWS_CAP} were not read")
    replaced = {r.replaces for r in kept if r.replaces}
    return Ledger(made_at, _text(value.get("by")), guide, [r for r in kept if r.row not in replaced], bad), None
