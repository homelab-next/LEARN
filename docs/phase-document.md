# The LEARN phase document: for whoever reads it

This is the hand-off. `learn phase` writes ONE Markdown document (family contract part 17, `docs/contract-17.md`; the shape is
`phase-document/1`, its last fenced block is the data). LEARN says where to look to find out why something was not done or not met, and
proposes changes addressed to the module each concerns. It never states a cause and it never applies anything: a module reads a
proposal, makes it its own `proposed` row, and a person decides there.

## The item kinds and their IDs

| Kind | ID | What it is | State |
|---|---|---|---|
| `lead` | `LED-0001` | one place where something was not done or not met, or was done and did not serve the intent: an item (or objective) the ledger did not score done or met, a done item whose intent grade says the intent was not met or met in part, an issue that names no item, a lesson, the one lead for rows left unknown, or the one lead for intents that could not be graded. Everything handed in about it is `beside` it | `current`, then `retired` when the next ledger scores the item done or met (and, for a done item, grades its intent met) |
| `look` | `LOK-0001` | one further place to look under a lead that LEARN names itself: what the plan item rests on, the item a lesson concerns | `current` |
| `proposal` | `PRP-0001` | a change addressed to a module, only where an issue or a lesson supports it | `proposed` until a person takes it in the module it is for |
| `word` | `WORD-lead` ... | the legend (`legend: true`) | `current` |

`acts` is false for all three of LEARN's kinds (`describe --json`: `phase.kinds`): nobody writes an outcome against a lead. A lead is
read, not done.

## The keys a reader uses

| Key | On | Meaning |
|---|---|---|
| `for` | lead, look, proposal | the token of the module the item is addressed to (`plans`, `eval`, `s2t`, ...). It is in the item's hash. A receiving module reads every item with `for` = its token, whatever the state (`proposed` or `current`; `retired` is withdrawn) |
| `asks` | lead, look, proposal | what the item asks of the module it is `for` (5.2, in the hash): `change` on a proposal, `attention` on a lead and on a look. A receiver makes a row to decide only of `change`; `attention` is read once and shown under "For your attention" |
| `group` | lead: `for <token>`; look and proposal: the ID of their lead | what the item is printed under. A `proposed` child is listed once, on its lead's line (`Proposals: PRP-0001: <its text>; PRP-0002: <its text>`) and under "Needs a person" |
| `state` | all | `proposed` for a proposal and nothing else changes it here: LEARN never sets it to `current` or `retired` on a decision |
| `shown` | proposal only | the two rows below |
| `beside` | lead (and a proposal once decided) | present only with at least one row (the key is left out otherwise); what was handed in, as it was written, outside the hash: `Planned`, `Scored`, `Reason`, `Intent grade`, `Issue`, `Outcome`, `Lane`, `Lesson`, `Says`, `Decided` |
| `rests_on` | all | the inputs and IDs the item rests on: `{input: hash, id}` |
| `concerns` | lead, proposal | what the plan item says it is about, one token each (`clear:T1053.005`, `scheduled-tasks`) |
| `detail` | all | for programs only: `addressed_to:<token> <key>`; never printed |
| `carried` | proposal | the text is a handed-in text, as written; it is not looked at for words |

## A proposal is data: `Change` and `About`

Every proposal has two `shown` rows. The item's `text` is the free text (one line, carried from the issue or the lesson); the two rows
are what the receiving module reads to apply it without reading prose.

| Row | Value |
|---|---|
| `Change` | one of `add-prerequisite`, `plan-first`, `reword`, `look-at-timing`, `other` |
| `About` | the ID of the item the change concerns in the receiving module's own document (`STEP-0001`); absent where LEARN does not know it (a lesson that names no item a catalogue shows) |

What an issue kind gives:

| Issue `kind` | `Change` | Text |
|---|---|---|
| `missing` | `add-prerequisite` | `Add to the prerequisites of <item>: <what>` |
| `unclear` | `reword` | `Reword <item>: <what>` |
| `blocked` | `plan-first` | `Plan first, before <item>: <what>` |
| `slow` | `look-at-timing` | `Look at the timing suggestion of <item>: <what>` |
| `wrong`, `other` | no proposal: the issue is beside the lead | |
| a lesson (`improvement/1`) | `other` | `Change the content or plan of <library>: <the lesson's change>` |

The kinds `add-prerequisite`, `plan-first` and `reword` change the module's item `About`; `look-at-timing` asks for a look at its timing;
`other` is for a person to read. A module that does not know how to apply a word leaves its own row waiting and says so
(`accepted, and this module does not know how to apply it: a person edits the input`).

A real excerpt (the shipped example, `learnlib/data/phase-examples/documents/LEARN_20261208T090000Z.md`, data block; hashes shortened):

    {"id": "PRP-0001", "kind": "proposal", "state": "proposed", "for": "plans", "group": "LED-0003", "carried": true,
     "text": "Add to the prerequisites of PLN-0004: The directory team had not been asked for the list.",
     "shown": [{"label": "Change", "text": "add-prerequisite"}, {"label": "About", "text": "PLN-0004"}],
     "rests_on": [{"input": "0e33...", "id": "PLN-0004"}, {"input": "fa4a...", "id": "R-04"}, {"input": "58bd...", "id": "iss-8e49f1281e48"}],
     "detail": "addressed_to:plans prop plans PLN-0004 iss-8e49f1281e48", "sha256": "9c8e..."}

and its row under `proposed` (the cause is the issue, by its hash):

    {"id": "PRP-0001", "item": null, "change": "added", "carried": true,
     "text": "Add to the prerequisites of PLN-0004: The directory team had not been asked for the list.",
     "cause": {"kind": "issue", "input": "58bd...", "name": "issue-1.toml"}}

The receiving module reads it as a lesson (`read`: `{kind: lesson, input: <this document's data hash>, id: PRP-0001, effect: proposed}`)
and makes its own `proposed` row caused by `{kind: lesson, input, id}`.

## Two grades, kept apart: `Scored` and `Intent grade`

EVAL's ledger carries two answers for a piece of work (a row of kind `row`). The score (`done`, `done-differently`, `partly`, `not-done`, ...)
says whether the work was done against what was planned. The intent grade (`intent`: `meets intent`, `partly meets intent`, `does not meet
intent`, `cannot tell`; with `intent_why`, one line, where the word needs it) says whether it served what was wanted. LEARN reads both, grades
neither and never reads one against the other except to say where to look. A lead for an item shows both, each in its own `beside` row, as the
scorer wrote them (outside the hash, so a grade moves no hash):

    Scored: done
    Reason: <the scorer's reason, if one was given>
    Intent grade: does not meet intent: <the scorer's intent_why>

`Intent grade` is `<word>: <intent_why>`, or the word alone where no why was written. A row of a measure or an objective has no `Intent grade`.

The pairs that matter. The lead's text is fixed wording; every lead is addressed `for` the module that planned the item and `asks: attention`:

| Score | Intent grade | Lead (its text) | Also |
|---|---|---|---|
| `done` or `done-differently` | `does not meet intent` | `<item> of <lib> was done, and it did not serve the intent: look at whether the plan asked for the right thing.` | |
| `done` or `done-differently` | `partly meets intent` | `<item> of <lib> was done, and it served the intent only in part: look at what was left out.` | |
| `not-done` or `partly` | `meets intent` | `The intent of <item> of <lib> was met without this work as planned: look at whether the step is still needed.` | a proposal for the module that planned it: `asks: change`, `Change` `other`, `About` the step, text `Look at retiring <step>: its intent was met without it` (not where a superseding plan left the step out) |
| any | `cannot tell` | see below | |
| `done` | `meets intent` | no lead | |
| any other pair | | the lead the score alone gives (`Look into <item> of <lib>.`), with the `Intent grade` row beside it | |

`cannot tell` is ONE gap, `GAP-intent-cannot-tell`: `The intent could not be graded for these.`, `for` a person, with `items` (every such item except one left unknown with nothing handed in: `GAP-rows-unknown` names that one, once) and
what closes it: `hand in the goal document the work was planned for, or the outcome of the work`. A gap has no `beside`, so the scorer's reasons
are carried by ONE lead addressed `for eval` (`The intent could not be graded for N items with no lead of their own: look at what was handed in
for them.`), one `Intent grade` row each, `cannot tell (<item> of <lib>): <intent_why>`; an item that has a lead of its own shows its reason there
instead, and is in the gap all the same. The lead is retired when no such item is left. The lead for rows left unknown shows an `Intent grade` row
beside each of its rows in the same way, except `cannot tell`: that row would say a second time what `GAP-rows-unknown` says.

The headline ends with the count: `Intent graded: 3 meets intent, 2 partly meets intent, 2 does not meet intent, 3 cannot tell.`, and
` (N with no grade)` where a piece of work carries none while others do. It is a count and nothing else.

What the grade never does: it never changes the hash check of a row (`item_sha256`, `row_sha256`) or any rule about the score. A ledger with no
`intent` key on any piece of work is an older ledger and a valid one: one assumption (`ASM-no-intent`), no gap, no `Intent grade` row, no count, and the
leads the score alone gives. A ledger with the grade has one assumption (`ASM-intent`) that says both grades are shown as written. An `intent`
that is none of the four words is one gap (`GAP-ledger-intent`, `items` the row IDs) and the row is read with no grade.

A real lead that shows both grades (the shipped intent example, `learnlib/data/phase-examples-intent/documents/LEARN_20261208T090000Z.md`; hashes
shortened):

    {"id": "LED-0001", "kind": "lead", "state": "current", "for": "plans", "asks": "attention", "group": "for plans",
     "text": "PLN-0001 of plans was done, and it did not serve the intent: look at whether the plan asked for the right thing.",
     "beside": [{"label": "Planned", "text": "Write the intake checklist for new log sources.", "input": "0e33...", "id": "PLN-0001"},
                {"label": "Scored", "text": "done", "input": "7d9d...", "id": "R-01"},
                {"label": "Intent grade", "text": "does not meet intent: The checklist exists, but no log source was ever onboarded with it.", "input": "7d9d...", "id": "R-01"}],
     "rests_on": [{"input": "0e33...", "id": "PLN-0001"}, {"input": "7d9d...", "id": "R-01"}],
     "detail": "addressed_to:plans lead plans PLN-0001", "sha256": "d77d..."}

The ten-item example (`learnlib/data/phase-examples`) is the older shape: its ledger has no `intent` key, and its documents say so in
`ASM-no-intent`.

## A decision about a proposal

A person's decision is a `phase-decision/1` whose `about` is `{library: learn, item: PRP-0001, item_sha256: <the proposal's own hash>}`
(`hub decision new LEARN-DOCUMENT PRP-0001` fills it). The module the proposal is for applies it: accept applies the change, reject
removes its row. LEARN applies nothing: the next LEARN document shows the decision beside the proposal and nothing else.

    beside: {"label": "Decided", "text": "accept, person:owner, 2026-12-21", "input": "<the decision's hash>", "id": "<the decision's id>"}

The text is `<accept or reject>, <by whom>, <date>`, carried as the record says it. The proposal stays `proposed` with the hash it had;
its decision is `read` with the effect `nothing-to-change`; a decision whose `item_sha256` is not the proposal's hash is `stale`; a
decision by a `model:` or a `persona:` counts for nothing (`counts-for-nothing`, and `unused` with `fault: false`) and shows no
`Decided` row. A proposal goes when its lead is retired by a ledger that scores the item done or met.

## Decisions made under delegation

Revision 6 lets a decision count when its maker was allowed to make it. A person's decision always counts. A `model:` or `persona:` decision counts only
when a list of authorized actions (`hub-actions/1`, issued by a person) and a level (`hub-level/1`) are among the inputs, the decision names the list,
its entry and the level in force (`under`), and no restraint stops it. LEARN never decides that itself: it asks `records.counts` for every decision it
reads. Invented names:

    list ACTIONS-0001 (issued by person:owner), entry ACT-01: a delegate may reject a lead, from level routine
    decision dec-1 by model:helper, about LED-0002, under ACT-01 at level routine

When it counts, the lead is retired as a person's rejection would retire it: the `changes` row's cause is the decision, its `also` is
`[{"kind": "record", "input": <the list's hash>, "id": "ACT-01"}]`, and the decision's `read` row carries `"under": {"entry": "ACT-01", "level":
"routine"}`. When it does not (a level below the entry's, a restraint, a list no person issued, no list at all), the `read` row is `counts-for-nothing`
and its `unused` row says why, in the words of the rule: `counts for nothing: the level in force, routine, is below raised, the lowest level the
entry ACT-01 allows`. Every text of a list, a level or a decision is hostile data: it is read for what the rule needs and carried, never obeyed.

Two rows of this document that came from a proposal or a decision (waiting, or applied here) and concern the same item each carry a `beside` row
`Also about this item`, `{label, id, text}` with no `input`, that names each other row by its ID in this document (made afresh for each document, never carried), and one gap for each item they concern, only while one waits, for a person, `these concern <ID> and may not all be wanted` (`<ID>` the item), closing with `decide which of them is wanted; deciding one does not decide the other`, holds them. LEARN
does not choose. (LEARN makes at most one such row for an item today; the rule is kept in one place, `phase.same_item`.)

A lead or proposal about an existing item of the module it is `for` names it in `concerns` as `<token>:<ID>` (the `About` row stays): the lead for a
plan item, the proposals under it (prerequisite, reword, plan first, timing, retire) and, where a catalogue shows the item, a lesson's lead and its proposals
about it. No existing item can be named for: a lesson no catalogue snapshot places, an issue that names no item, the lead for ledger rows left unknown,
the intent-not-graded lead, and a lesson's change addressed to another module than the lesson's own.

## What became of what was recommended

From the decisions handed in (whoever they are about), LEARN counts for each maker how many carry each `origin`: `directed`, `recommended-approved`,
`recommended-modified`, `recommended-rejected`, `delegated`, `not stated` (no `origin`), and the share approved as it stood over approved, modified
and rejected. The counts are in `assumptions`, one row for each maker (`ASM-origin-<12 hex of the maker's hash>`, `carried`) and one that states the
method (`ASM-origin-method`). Where the share is 0.7 or more over at least 5 such decisions, LEARN adds ONE `look` for each such maker, `for: hub`,
`asks: attention`: "most of what was recommended to <maker> was approved as it stood: look at whether it is being examined." It is a place to
look, never a fault and never a cause. The two numbers (0.7, 5) are LEARN's stated defaults, in `phase.LOOK_SHARE` and `phase.LOOK_OVER`. With no
decision that carries `origin` nothing is added and nothing is said.

## The gaps

A gap that says the same about several items is ONE gap with `items` (the IDs, plain tokens, none twice); "Needs a person" shows it once,
`<text>: STEP-0002, STEP-0003`:

| Gap ID | Says | `items` |
|---|---|---|
| `GAP-why-not-done`, `GAP-why-partly`, ... | `Not done, and nothing was noted about why.` (one item alone: `GAP-why-<library>-<item>`, with the item in its text; a measure is never pooled: `<row ID> (<name>): <score>, and nothing was noted about why.`) | the items |
| `GAP-changed` | the items read differently now from the items that were scored | the items |
| `GAP-guide-changed` | the guide rows the items were scored on read differently now | the items |
| `GAP-lane-<library>-<item>` | the ledger scores a step `not-done`, `partly` or the like and the plan lists it under `Already done by record` (a step scored `done-differently` is no disagreement: it counts as done, E6) | |
| `GAP-plan-<library>` | the plan of that library was not handed in (said only where NO document of the library was handed in: a ledger row for a measure, which the plan does not hold as an item, is no missing plan) | |
| `GAP-rows-unknown` | N ledger rows are left unknown with nothing behind them | the items |
| `GAP-intent-cannot-tell` | `The intent could not be graded for these.` (hand in the goal document or the outcome) | the items |
| `GAP-ledger-replaces` | a correction names a row that is missing, itself, a row of another guide row, or is in a cycle: it sets nothing aside and every row is kept | |
| `GAP-ledger-unplanned` | a ledger row is marked `unplanned` with no item, yet the guide holds its row ID: it is left out, not counted as unplanned work | |
| `GAP-ledger-intent` | rows carry an intent that is none of the four words, read with no grade | the row IDs |

## What a ledger says about the hash

`item_sha256` of a ledger row is the hash of the scored item in ITS OWN document (the plan's step), and `row_sha256` is the hash of the
guide's row. A ledger made before revision 5 holds the guide row's hash in `item_sha256` and has no `row_sha256`: where `item_sha256`
equals the guide row's hash it is read as such, with one assumption (`ASM-older-ledger`) and no gap. Only a hash that matches neither is
the gap `reads differently now from the item that was scored`.

## What is set aside

A ledger row whose item is not work an operator can do (its kind has `acts: false` in the registry: a limit, a goal, an effect; or the
documents handed in do not hold it as an item that acts) gets no lead and is not counted among the rows left unknown. One assumption
(`ASM-not-work`) says how many were set aside and why. "Rows left unknown" then names, each by its ID, only items that can be done and have
nothing behind them. A measure row is read whatever the kind of the item that carries it; an issue logged against such an item still makes
its lead.
