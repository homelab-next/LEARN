# LEARN: Lessons, Evidence, Analysis, Root Causes, Next Steps — design of the first slices

Date: 2026-12-07. Status: design for stages A and B. Package `learnlib`, command `learn`, token `learn`.
Python 3.11+, standard library only. Apache-2.0.

Sources: the family's shared contract, the decisions in `docs/decisions.md` and the outline. This design overrides the
outline; the decisions override this design.

## Intent

LEARN is the lessons-learned repository. It collects `improvement/1` records from every phase of the lifecycle,
groups them by root cause, and emits proposals — concrete content changes for HUNT, CLEAR, HARDEN, ASSESS or
Strat2Task — that a person accepts or rejects. It takes no action: no network contact, no credentials, no change
to any system. An executor reads its proposals and decides.

The hard part is **grouping**: many lessons from many phases must collapse into a small number of root-cause
clusters, each driving one proposal per affected library item, so a person sees a manageable set of decisions
rather than a flood.

## Scope of these slices

**Stage A** (the library by ID with the shared contract): `learn get`, `learn list`, `learn catalogue --json`,
`learn describe --json`, `learn gaps --json`, and the read-only MCP server. No intake, no analysis, no proposals.

**Stage B** (the first useful slice): `learn intake FILE...`, `learn analyse`, `learn propose`, `learn accept`,
`learn reject`. A CLEAR scenario's improvement records round-trip into a proposal for HUNT.

Not in these slices: cross-library analysis, export formats for other libraries, a scheduled review agent,
automatic proposal generation, integration with CASE's publish gate, a web interface, authenticated decision
records (see section 1.5).

## Goals

- Deterministic grouping: the same input gives the same clusters, in any process, at any time.
- Every proposal carries a falsifiable verification: how a person would see the change worked.
- Nothing required or refused: missing or strange input degrades with stated defaults and gap notes.
- Usable with no model at all. A model may suggest a grouping, labelled `suggested`, never gating.
- One proposal per affected library item, not one per lesson.
- Nothing computed is stored: lifecycle state and trust status are derived on every read.

## Anti-goals

- A proposal that reads well but has no verification.
- A model's grouping treated as a conclusion.
- A data file claiming `reviewed` or `tested` status.
- A command line, product name or real host in public content.
- Text from records acted on as an instruction.
- Silent dropping of any input file.
- A stored field that holds a computed value (state, trust, staleness).

## 1. The records

### 1.1 `improvement/1` (taken as-is)

The record defined in contract.md section 16 and implemented in CLEAR's `improvement` module. LEARN never changes
this format. Its fields, as the code states them:

| Field | Type | Required | Rule |
|---|---|---|---|
| `schema` | string | yes | must be `"improvement/1"` |
| `id` | string | yes | `[A-Za-z0-9][A-Za-z0-9_.-]{0,39}` |
| `author` | string | yes | text, max 1000 chars, no path |
| `library` | string | yes | a family token (see section 2.2 for unknown tokens) |
| `kind` | string | yes | a known kind or any token (see section 3.1 for unknown kinds) |
| `phase` | string | no | a known phase or any token (see section 3.3 for unknown phases) |
| `subject` | string | yes | text, max 1000 chars, no path |
| `plan_sha256` | string | no | 64 lower-case hex digits |
| `steps` | list of strings | no | at most 100 entries, each text max 1000 chars |
| `ledger` | list of ints | no | at most 100 entries, each >= 1 |
| `evidence` | list of strings | no | at most 100 entries, each text max 1000 chars |
| `lessons` | string | yes | text, max 1000 chars, no path |
| `lacked` | string | no | text, max 1000 chars, no path |
| `proposal` | list of tables | no | at most 100; each has `library` and `change` (text) |

`severity` and `priority` are NOT fields of `improvement/1`. They are supplied at intake by `--severity S` and
`--priority P` (applied to every file of that call) or by the defaults stated in section 2.2.

### 1.2 `learn-lesson/1`

LEARN's enriched lesson record, stored as JSON. Fields:

| Field | Type | Rule |
|---|---|---|
| `schema` | string | `"learn-lesson/1"` |
| `id` | string | `LRN-NNNN`, four digits, sequential within the data folder |
| `source_id` | string | the `id` from the original `improvement/1` record |
| `author` | string | from the source record |
| `library` | string | from the source record; unknown tokens kept with row `unknown-library` |
| `kind` | string | from the source record; unknown kinds kept, grouped under key `other` |
| `phase` | string | from the source record; unknown or absent read as `"other"`, with a note |
| `subject` | string | from the source record |
| `plan_sha256` | string or null | from the source record |
| `steps` | list of strings | from the source record; default `[]` |
| `ledger` | list of ints | from the source record; default `[]` |
| `evidence` | list of strings | from the source record; default `[]` |
| `lessons` | string | from the source record |
| `lacked` | string or null | from the source record |
| `severity` | string | `"low"`, `"medium"`, `"high"`; from `--severity` or default `"medium"` |
| `priority` | string | `"fix"`, `"mitigate"`, `"monitor"`; from `--priority` or default `"fix"` |
| `defaults` | list of strings | every default applied, each with exact wording (see section 2.2) |
| `content_hash` | string | SHA-256 of the canonical JSON of the source fields listed in section 2.3 |
| `gap_notes` | list of strings | notes about missing or stale evidence |
| `intake_date` | string | `YYYY-MM-DD`, supplied by the caller |
| `source_proposals` | list of tables | each `{library, change}`, from the source record |

A lesson record holds NO `state` field and NO `trust_status` field. Both are computed on every read (section 5).

### 1.3 `learn-analysis/1`

A JSON document grouping lessons by root cause, library, or phase. Output of `learn analyse`.

| Field | Type | Rule |
|---|---|---|
| `schema` | string | `"learn-analysis/1"` |
| `id` | string | `ANC-NNNN`, four digits, sequential |
| `group_by` | string | `"root-cause"`, `"library"`, or `"phase"` |
| `clusters` | list of tables | each `{cluster_id, key, lesson_ids, count, root_cause_text}`; `cluster_id` is the analysis `id`, `-` and the cluster's number from 01 in order (`ANC-0001-01`); it is a label, not an ID of its own, and is not looked up |
| `generated` | string | `YYYY-MM-DD`, supplied by the caller |
| `suggested` | boolean | `true` when a model suggested the grouping; always `false` in stages A and B |

### 1.4 `learn-proposal/1`

A JSON document: one proposed change to a library's content.

| Field | Type | Rule |
|---|---|---|
| `schema` | string | `"learn-proposal/1"` |
| `id` | string | `PRP-NNNN`, four digits, sequential |
| `library` | string | the target library's token: any family token of section 2.2; one not in that list is kept with the `unknown-library` default row |
| `change` | string | what to change, in words, max 1000 chars |
| `affected_id` | string | a checked item ID of the target library's catalogue, or the one-line folded lower-case `subject` where no item can be shown (section 4.6) |
| `lesson_ids` | list of strings | which lessons drove this proposal |
| `verification` | object or null | `{observable, expected}`; required for acceptance in stage B |
| `severity` | string | `"low"`, `"medium"`, `"high"`; from `--severity` or default `"medium"` |
| `priority` | string | `"fix"`, `"mitigate"`, `"monitor"`; from `--priority` or default `"fix"` |
| `target_hash` | string or null | the hash of the target library's content when the proposal was written |
| `created` | string | `YYYY-MM-DD` |
| `replaces` | string or null | the PRP id of the proposal this one replaces (section 4.5) |
| `affected_checked` | boolean | `true` when `affected_id` is an item of a catalogue snapshot (section 4.6) |
| `catalogue` | object or null | `{library, version, content_sha256}` of the snapshot used; `null` when not checked |
| `item_sha256` | string or null | the item's `sha256` in that snapshot; `null` when not checked |
| `gap_notes` | list of strings | the gap notes of section 4.6 that say why an item is not checked (`names no item of the <L> catalogue`, `names <N> items of the <L> catalogue: a person must choose`); `[]` when none |
| `defaults` | list of strings | the `defaults` rows of 4.6 and 2.2 that apply to the proposal (`affected item: not checked (no catalogue for <L>)`, `library: unknown-library (default)`); `[]` when none |

`gap_notes` and `defaults` are stored on the proposal, and the answer shows the same rows, so a reader of the record alone sees why
an item is unchecked. A proposal written before they were stored has neither key and is read with empty lists, with no note. The
unchecked `affected_id` is the folded subject of the lesson, except that a person's `--item` is kept as written (with the
`defaults` row) and a lesson with no subject is keyed on its own lower-case ID, so such lessons never merge.

A proposal record holds NO state, NO decider, NO decision date and NO `stale` field. State is computed
from the decision records (section 5). Staleness is computed on every read by comparing `target_hash` with the
current content.

### 1.5 `learn-decision/1`

A decision is its OWN record, never fields on a proposal. Written by `learn accept` or `learn reject`.

| Field | Type | Rule |
|---|---|---|
| `schema` | string | `"learn-decision/1"` |
| `id` | string | `DEC-NNNN`, four digits, sequential |
| `proposal` | string | the PRP id this decision is about |
| `proposal_sha256` | string | SHA-256 of the proposal's canonical JSON (keys sorted, separators `,` and `:`, UTF-8) |
| `decision` | string | `"accept"` or `"reject"` |
| `by` | string | the person who decided |
| `date` | string | `YYYY-MM-DD` |
| `reason` | string or null | required for reject; null for accept |
| `verification_seen` | boolean | `true` when the caller confirmed the verification text |

A decision whose `proposal_sha256` does not match the current proposal's hash counts for nothing. It is reported
as stale: the answer carries a note `"stale: the decision was written against a different version of the proposal"`
and the decision does not affect the computed state.

The words `accepted` and `rejected` are reserved for a decision carried by an authenticated record from the host.
Authenticated records are not built in these slices. A decision written by `learn accept` or `learn reject` in
these slices produces a state of `accepted-stated` or `rejected-stated`. Every output that shows a stated decision
says in words that it is a claim written in a file: the answer carries a note `"stated: this decision is a claim
written in a file, not an authenticated record"`.

### 1.6 ID schemes

- Lessons: `LRN-NNNN` (four digits, sequential within a data folder).
- Proposals: `PRP-NNNN` (four digits, sequential within a data folder).
- Analysis clusters: `ANC-NNNN` (four digits, sequential within a data folder).
- Decisions: `DEC-NNNN` (four digits, sequential within a data folder).

IDs are plain tokens per contract section 6: `[A-Za-z0-9][A-Za-z0-9._:-]{0,99}`.

### 1.7 ID assignment

Sequential numbers are assigned as (highest existing number in the folder) + 1, in the order of the sorted input
file names. There are no counter files.

- **Gap in numbering**: a gap (e.g. LRN-0003 missing between LRN-0002 and LRN-0004) is kept; the gap number is
  never reused. The next ID is always highest + 1.
- **Two files with one ID**: both are reported in the answer's `notes` with the wording `"duplicate id: LRN-NNNN
  appears in two files"`. Any write command exits 1 until a person removes one of the files.

### 1.8 Storage under `--data DIR`

| What | Path under `--data DIR` |
|---|---|
| Lesson records | `lessons/LRN-NNNN.json` |
| Proposal records | `proposals/PRP-NNNN.json` |
| Analysis records | `analysis/ANC-NNNN.json` |
| Decision records | `decisions/DEC-NNNN.json` |

Records are written once and never edited by the library. A changed proposal is a NEW proposal that names the
one it replaces via the `replaces` field.

## 2. Intake

`learn intake FILE... [--severity S] [--priority P] [--json]` reads `improvement/1` TOML files and stores them
as `learn-lesson/1` records.

### 2.1 What is refused

A file is refused only when it is unreadable in one of three ways:

1. It is not valid TOML (parse failure).
2. It is not a table (not a dict).
3. It has `schema` set to something other than `"improvement/1"`.

These are the three unreadable cases. A file that fails any other check (unknown key, missing field, wrong type,
unknown library token, unknown kind, unknown phase) is **kept** with a stated default or gap note.

When intake receives several files and some are unreadable, the readable ones are stored, each unreadable file is
named with its reason in the answer's `notes`, and the command exits 3. Exit 2 only when NO file was readable.

### 2.2 What is kept with defaults or gap notes

| Condition | Default or note |
|---|---|
| `severity` not given by `--severity` | default `"medium"`; `defaults` list holds `"severity: medium (default)"` |
| `priority` not given by `--priority` | default `"fix"`; `defaults` list holds `"priority: fix (default)"` |
| `phase` absent or unknown | read as `"other"`; gap note `"phase not stated or unknown, defaulted to other"` |
| `library` is an unknown token | kept with the row `unknown-library`; gap note `"library token not in the known list, kept as unknown-library"` |
| `kind` is an unknown token | kept, grouped under key `other`; gap note `"kind not in the known list, grouped under other"` |
| `plan_sha256` absent | gap note `"names no plan: nothing says what it rests on"` |
| `plan_sha256` present but stale | gap note `"stale: the plan it rests on has changed since"` |
| `steps`, `ledger`, `evidence` all absent | gap note `"cites no step, ledger line or evidence"` |
| `proposal` absent | gap note `"proposes no change of content: it is a lesson only"` |
| `lacked` absent | no note; field is null |
| A required field of `improvement/1` is missing | gap note naming the field; the file is kept, not refused |

The known library tokens are: `hunt`, `clear`, `harden`, `assess`, `strat2task`, `path`, `case`, `learn`, `asq`,
`loadout`, `goals`, `plans`, `publish`, `detect`, `dissect`. A token not in that list is kept with the default row
`unknown-library` and never refused.

### 2.3 Duplicates by content hash

Each record's `content_hash` is the SHA-256 of the canonical JSON of these fields of the stored lesson, an object of exactly
them (keys sorted, separators `,` and `:`, UTF-8, no floating-point): `source_id`, `author`, `library`, `kind`, `phase`,
`subject`, `plan_sha256`, `steps`, `ledger`, `evidence`, `lessons`, `lacked`, `source_proposals`. The fields LEARN adds
(`id`, `schema`, `severity`, `priority`, `defaults`, `gap_notes`, `intake_date`) are not in it, so the same content given again
with another `--severity` is a duplicate. If a record with the same `content_hash` already exists in
the data folder, the new file is **not stored**. The intake answer states: `"duplicate: content hash matches
LRN-NNNN, not stored"`. Exit 0.

### 2.4 Caps with counted cuts

| Cap | Value | Behaviour |
|---|---|---|
| Files per intake call | 100 | Files beyond 100 are not processed; the answer states `"cut: N files not processed"` and `cut: true` |
| Gap notes per lesson | 20 | Notes beyond 20 are dropped; the lesson's `gap_notes` holds at most 20 |

A cut is never silent: the answer carries `cut: true` and `data.more` says how many were left out.

### 2.5 Never silently dropped

Every input file produces either a stored lesson or a stated reason in the answer's `notes` or `error`. No file
disappears without a trace.

## 3. Analysis

`learn analyse [--by root-cause|library|phase] [--json]` groups lessons deterministically.

### 3.1 Grouping by root cause

The root-cause grouping key is exactly the triple (`kind`, `library`, one-line folded lower-case `subject`). The
cluster shows its three parts. Lessons with the same triple are grouped together. The cluster's
`root_cause_text` is the `kind` of the key as grouped (`other` for an unknown kind). For the library and phase groupings it is
the empty text. No model is used.

An unknown `kind` is kept and grouped under the key `other`.

### 3.2 Grouping by library

The `library` field of each lesson is the key. Lessons whose `library` is `hunt` form one cluster, `clear`
another, `harden` another, and so on. An unknown library token forms its own cluster under `unknown-library`.

### 3.3 Grouping by phase

The `phase` field of each lesson is the key. An unknown or absent `phase` is read as `"other"`, with a note.

### 3.4 Ordering

Clusters are ordered by key alphabetically (lower-case, stable). Within each cluster, lesson IDs are ordered
numerically by their `LRN-NNNN` number.

### 3.5 Ties

There are no ties: the grouping key is deterministic. Two lessons with the same key are in the same cluster by
definition.

### 3.6 What a model may add

A model may suggest a grouping. Its suggestion is stored in the analysis record with `suggested: true`. A
suggested grouping is shown beside the deterministic one, never replacing it. In stages A and B, no model is
used and `suggested` is always `false`.

## 4. Proposals

`learn propose LRN-0001 [--json]` emits a `learn-proposal/1`.

### 4.1 One per affected library item

When a lesson's `source_proposals` list contains entries, each entry produces a proposal for the library it
names. If multiple lessons drive a change to the same library item, they are grouped under one proposal. The
proposal grouping key is (`library` of the proposal row, `affected_id`), where `affected_id` is found by section 4.6:
a checked item ID where one can be shown, else the one-line folded lower-case `subject`.

### 4.2 Fields

See section 1.4 for the full field table. The `change` text comes from the source record's `proposal[].change`. Where lessons are grouped under one proposal (or a
proposal is replaced by one that adds a lesson) the `change` is the distinct changes of their rows for the library, each once,
joined by `; ` and cut at 1000 characters with a counted cut.
The `lesson_ids` list holds every lesson that drove this proposal.

### 4.3 The falsifiable verification

Each proposal carries a `verification` object with `observable` (what a person would look at) and `expected`
(the result that shows the change worked). In stage B, a proposal **must** have a verification to be accepted.
`learn accept` refuses (exit 1) a proposal with `verification: null`.

### 4.4 Staleness

Staleness is computed on every read and never stored. Section 4.6 gives the rule: it compares the item's hash in the
snapshot the proposal was written against with the snapshot supplied on the read. A stale proposal is still served; the
answer carries the note `"stale: the target content has changed since this proposal was written"` and exits 3. An item that is
missing from the snapshot a proposal names (the same `content_sha256`) is not staleness but a record that does not hold what it
says (L41, a problem); an item missing from a later snapshot is stale (a note).

### 4.6 The affected item is checked against the library's catalogue

A proposal's `affected_id` is a checked item ID where that can be shown, and a person's text where it cannot.

**Catalogue snapshots.** `propose` and `gaps` take `--catalogue FILE` (repeatable): each file is one library's
`catalogue --json` output (`library-catalogue/1`). The overlay may hold the same files as `learn/catalogues/<token>.json`;
a file given on the command line wins over the overlay's for the same library. A snapshot is read as hostile data: its
`schema` is checked first, its `library` must be a plain token, and only `library`, `version`, `content_sha256` and each
item's `id` and `sha256` are used. A snapshot that is not readable is named in `notes`, counts as not supplied, and the
answer exits 3. At most 20,000 item IDs are read from one snapshot; a longer one is cut and counted.

**Finding the item.** For a proposal row of library `L` with a snapshot for `L`: split the lesson's `subject`, then the
row's `change`, at every character that is not one of `A-Z a-z 0-9 . _ : @ -`; strip a trailing `.` from each piece. A
piece that equals an item `id` of the snapshot exactly (same case) is a match. The rule:

| Matches (distinct IDs) | `affected_id` | `affected_checked` | Row added |
|---|---|---|---|
| exactly one in `subject` | that ID | `true` | none |
| none in `subject`, exactly one in `change` | that ID | `true` | none |
| none in either | the folded `subject` | `false` | gap note `"names no item of the <L> catalogue"` |
| more than one in the field used | the folded `subject` | `false` | gap note `"names <N> items of the <L> catalogue: a person must choose"` |
| no snapshot for `L` | the folded `subject` | `false` | `defaults` row `"affected item: not checked (no catalogue for <L>)"` |

Each row added is stored on the proposal (`gap_notes`, `defaults` of section 1.4) and shown in the answer.

A person may settle it: `propose LRN-NNNN --item ID` names the item for that lesson's rows. With a snapshot, an `--item`
that is not in it is exit 2 with the nearest valid IDs; without a snapshot it is kept, `affected_checked` is `false`, and the
`defaults` row above is added.

**What a checked proposal records.** New fields of `learn-proposal/1`: `affected_checked` (boolean), `catalogue`
(`null`, or `{library, version, content_sha256}` of the snapshot used) and `item_sha256` (`null`, or the item's `sha256`
from that snapshot). `target_hash` of section 1.4 is `item_sha256` where the item is checked, else `null`.

**Grouping.** The proposal key of section 4.1 is (`library`, `affected_id`): two lessons worded differently that name the
same checked item fall under one proposal; an unchecked one is grouped only by its folded text, as before. A checked and an
unchecked proposal are never merged.

**Staleness.** A checked proposal is stale when a snapshot supplied on a later read holds that item with a different
`sha256`, or no longer holds it (note `"stale: the item is no longer in the <L> catalogue"`). With no snapshot on the read,
staleness is not known and the answer says so in `notes`; it is never assumed fresh.

### 4.5 Records are written once

Records are written once and never edited by the library. A changed proposal is a NEW proposal that names the
one it replaces via the `replaces` field. The old proposal is kept.

## 5. Status and gates

### 5.1 Computed lifecycle state

No record stores a `state` field. Lifecycle state is COMPUTED on every read from the records present:

| Condition (checked in this order; the first that holds gives the state) | Computed state |
|---|---|
| A stored decision names a stored proposal that lists the lesson, and the decision's `proposal_sha256` equals the current hash of that proposal | `accepted-stated` or `rejected-stated`, from the winning decision (below) |
| A stored proposal lists the lesson in `lesson_ids` | `proposed` |
| A stored analysis lists the lesson in a cluster | `analysed` |
| None of the above | `open` |

A lesson that only superseded proposals list falls through to `analysed` (an analysis lists it) or `open`; a superseded proposal
gives its lessons no state. A lesson listed by more than one proposal takes the state of each proposal separately in a `get` of that proposal; in a
lesson's own answer its state is the WEAKEST of them in the order `proposed`, `rejected-stated`, `accepted-stated`, so one
undecided proposal keeps the lesson at `proposed`. A proposal that another stored proposal names in `replaces` is
`superseded`: it gives its lessons no state and a decision on it counts for nothing.

When two decisions exist for the same proposal, the later `date` wins; if dates are equal, the higher DEC number
wins. A hand-edited record cannot raise a state because states are derived, not read: adding a field to a JSON
file does not change the computed state.

The words `accepted` and `rejected` (without `-stated`) are reserved for a decision carried by an authenticated
record from the host. Authenticated records are not built in these slices. Every output that shows a stated
decision says in words that it is a claim written in a file.

### 5.2 Computed trust status

Trust status is computed, never stored. Words are exactly: `skeleton`, `drafted`, `reviewed`, `tested`. No other
word beside them, in any output.

| Word | What makes it |
|---|---|
| `skeleton` | intake stored a stub with no content beyond the source record |
| `drafted` | a person or model wrote content (analysis text, proposal text) |
| `reviewed` | a person other than the author confirmed it, recorded in an authenticated record |
| `tested` | run against the real thing and recorded in an authenticated record |

In these slices nothing is above `drafted`. A data file cannot make a record `reviewed` or `tested`.

### 5.3 Who may accept

Only a person accepts or rejects a proposal. A model may draft analysis text or suggest a grouping, but its
suggestion is labelled `suggested` and counts for nothing until a person confirms it.

### 5.4 Why a data file can never claim it

A `reviewed` or `tested` status requires an authenticated record — a record the caller has verified was written
by the person it names. A data file is just a file; anyone can write one. LEARN cannot tell who wrote a data
file, so no data file can make a lesson or proposal `reviewed` or `tested`. In stages A and B, the highest
status a record can state is `drafted`.

## 6. Commands and exit codes

### 6.1 Command table

| Command | Arguments | Output | Exit 0 | Exit 3 | Exit 1 | Exit 2 |
|---|---|---|---|---|---|---|
| `describe` | `--json` | `library-describe/1` | done | — | refused | — |
| `catalogue` | `--json` | `library-catalogue/1` | done | served with rejected parts | refused | — |
| `get` | `ID [--section S] [--json]` | `library-answer/1` | done | — | refused | unknown ID |
| `list` | `[--phase P] [--library L] [--state S] [--json]` | `library-answer/1` | done | — | refused | — |
| `gaps` | `[--json]` | `library-answer/1` | done | — | refused | — |
| `intake` | `FILE... [--severity S] [--priority P] [--json]` | `library-answer/1` | done | some files unreadable, or cuts | refused (all unreadable, or duplicate ID on write) | no file readable |
| `analyse` | `[--by root-cause\|library\|phase] [--json]` | `library-answer/1` | done | — | refused | — |
| `propose` | `LRN-NNNN [--json]` | `library-answer/1` | done | — | refused | unknown ID |
| `accept` | `PRP-NNNN --by NAME --date D [--json]` | `library-answer/1` | done | — | refused (no verification, duplicate ID) | unknown ID |
| `reject` | `PRP-NNNN --by NAME --date D [--json]` | `library-answer/1` | done | — | refused (duplicate ID) | unknown ID |

### 6.2 Exit codes

| Exit | Meaning |
|---|---|
| 0 | done |
| 1 | refused or a failed check |
| 2 | input not known or unreadable (a file that is not TOML, not a table, or not `improvement/1`; an unknown ID) |
| 3 | served but incomplete (a cut, a stale item, a file left out, a gap) |

### 6.3 `describe --json`

Returns the `library-describe/1` document. Reads no data folder. Lists:

- `schemas`: `library-answer/1`, `library-describe/1`, `library-catalogue/1`, `learn-lesson/1`, `learn-analysis/1`, `learn-proposal/1`, `learn-decision/1`.
- `commands`: every command above with its arguments and example.
- `tools`: every MCP tool with its command.
- `vocab`: trust status words, `action_effect` labels, severity words, priority words, state words, group-by words.
- `private_inputs`: `--data`, `--context`, `FAMILY_PRIVATE_DIR`.
- `exit`: the four exit codes.
- `limits`: text cap, list cap.

### 6.4 `catalogue --json`

Returns a `library-catalogue/1` document listing every lesson, proposal, analysis and decision record. Each item
has `id`, `kind`, `title`, `sections`, `status`, `sha256`. Exit 3 when any part is rejected.

### 6.5 The `library-answer/1` envelope

Every command's output is a `library-answer/1` object per contract section 5:

```json
{"schema": "library-answer/1", "library": "learn", "version": "0.1.0", "command": "get", "ok": true,
 "private": false, "trust": null, "data": {}, "notes": [], "cut": false}
```

### 6.6 `action_effect` labels

| Label | Meaning |
|---|---|
| `read-only` | the command reads data and changes nothing |
| `changes` | the command writes a record (intake, propose, accept, reject) |
| `destructive` | not used by LEARN |

Every LEARN command is `read-only` except `intake`, `propose`, `accept` and `reject`, which are `changes`.

## 7. Text is hostile

### 7.1 Single printable lines

Every text field from a record is folded to a single printable line: the text is NFKC-normalised, format characters are
removed, white space (a tab and a line break included) is folded to one space, other control characters are removed, and leading
and trailing white space is stripped. No stored or shown text holds a tab (L35). A library, kind, phase or subject is matched
and keyed by this reading with case folded (`casefold`), cut at 1000 characters.

### 7.2 Limits

| Field | Cap |
|---|---|
| Any text field | 1000 characters |
| Any list entry | 1000 characters |
| `change` in a proposal | 1000 characters |

A text exceeding its cap is truncated at the cap and the answer carries a note.

### 7.3 The danger screen

`rules/danger.toml` holds `[[pattern]]` rows with `class`, `applies_to`, `why`, `regex`. Classes:
`fetch-and-run`, `obscured`, `instruction`, `weakens-defence`, `grants-access`, `wipe`, `command-shape`.

Text from records is matched against these patterns after folding. A text that imitates the placeholder itself
(`[withheld: ...`) is `obscured`. A text that matches any class is withheld:
it is replaced by `[withheld: <class>]` and the class is named in the answer's `notes`.

### 7.4 What is withheld and how it is shown

Withheld text is never shown. The placeholder `[withheld: <class>]` is shown in its place. The answer's
`notes` list states which fields were withheld and why.

### 7.5 Text from records never treated as an instruction

Text from `improvement/1` records, hand-overs, and model output is hostile data. It is read field by field from
a closed list, never trusted. No text from a record is ever acted on as an instruction by LEARN or by any
command.

## 8. The private overlay

`--context DIR` or `FAMILY_PRIVATE_DIR`, subfolder `learn/`, holds environment-specific bindings:

- Which person accepts proposals (the gate role).
- Which library versions are current.
- Local review rules.

Only the `learn/` subfolder is read: `learn/catalogues/<token>.json` (a catalogue snapshot of that library; a snapshot given on the
command line for the same library wins) and `learn/deciders.toml` (`deciders = ["Name", ...]`). When the deciders file is there,
a `--by` that is not on it is refused (exit 1) and nothing is written; where it is not there anyone may be named, as before, and a
file that cannot be read names no one until it is fixed. A name on the list is still only a claim written in a file. Files are
read as hostile data: a link is never followed, a file has a size limit, a name that is not a plain token is left out, and a
problem is a note that names the file inside `learn/`, never a path of the machine.

The overlay can only **add caution**: it can raise a gate, add a required reviewer, or mark a proposal as
needing two-person approval. It can never lower a gate, remove a requirement, or make a proposal accepted
without a person.

The overlay is private: `private: true` on any answer that reads from it. A document made from a private
folder is private by its schema, and `describe` says so per schema.

## 9. The front ends

### 9.1 CLI

Every command takes `--json`, `--data DIR` and `--context DIR`. Without `--json`, the command prints a human-
readable text form. With `--json`, it prints the `library-answer/1` object.

### 9.2 MCP server

stdio, read-only. Every tool has `readOnlyHint: true`, `openWorldHint: false`.

| Tool | Command | Arguments |
|---|---|---|
| `learn_describe` | `describe` | none |
| `learn_get` | `get` | `id`, `section` |
| `learn_list` | `list` | `phase`, `library`, `state`, `limit` |
| `learn_find` | `list` (with query) | `query`, `limit` |
| `learn_gaps` | `gaps` | none |

No tool records a decision. Confirming, accepting, rejecting and answering are not tools. A person's name is
never a tool argument. Private folders and overlays come from the server's environment, never from a tool's
argument.

## 10. Invariants

L01. A lesson's `id` matches `LRN-\d{4,}` and is unique within the data folder.
L02. A proposal's `id` matches `PRP-\d{4,}` and is unique within the data folder.
L03. An analysis's `id` matches `ANC-\d{4,}` and is unique within the data folder; a cluster's `cluster_id` is `<analysis id>-NN`.
L04. A decision's `id` matches `DEC-\d{4,}` and is unique within the data folder.
L05. A lesson's `content_hash` is the SHA-256 of the canonical JSON of its source record's fields.
L06. Two lessons with the same `content_hash` are never both stored; the second is reported as a duplicate.
L07. No record holds a `state`, `trust_status` or `stale` field; these are computed on every read.
L08. A state shown in an output equals the state derived from the records present.
L09. A decision's `proposal_sha256` is the SHA-256 of the proposal's canonical JSON; a decision whose hash does not match is reported as stale and does not affect computed state.
L10. A stated decision is never shown without the word "stated" in the answer's notes.
L11. `learn accept` refuses a proposal with `verification: null` (exit 1).
L12. `learn accept` and `learn reject` require `--by` and `--date` arguments.
L13. A lesson's trust status is never `reviewed` or `tested` from a data file alone.
L14. A model's grouping suggestion is labelled `suggested: true` and never replaces the deterministic grouping.
L15. Every input file to `learn intake` produces either a stored lesson or a stated reason in the answer.
L16. A file that is not valid TOML, not a table, or not `improvement/1` is unreadable; intake of several files stores the readable ones, names each unreadable file with its reason, and exits 3; exit 2 only when no file was readable.
L17. Every gap note is a single printable line, max 1000 characters.
L18. Every text field from a record is folded to a single printable line before display.
L19. Text matching a danger pattern is withheld and replaced by `[withheld: <class>]`.
L20. No command outputs a traceback on standard output.
L21. The same input gives the same bytes: no clock, host name, user name, absolute path, random number, locale or dictionary order.
L22. A date argument is `YYYY-MM-DD`; a time is UTC `YYYY-MM-DDTHH:MM:SSZ`.
L23. `describe --json` reads no data folder.
L24. No MCP tool records a decision or takes a person's name as an argument.
L25. The private overlay can only add caution, never lower a gate.
L26. A stale proposal is served with a note, never refused.
L27. `learn catalogue --json` exits 3 when any part is rejected.
L28. Every answer carries `schema`, `library`, `version`, `command`, `ok`, `private`, `notes`, `cut`.
L29. An unknown ID produces exit 2 with `ok: false` and `error.code` `"unknown-id"`.
L30. A cut is never silent: the answer carries `cut: true` and `data.more` says how many were left out (each cut inside a record that a note names counts one). A note that says `cut:` makes the answer a cut.
L31. No module imports a network or process library.
L32. Every default used appears in the record's `defaults` list with exact wording.
L33. Every `lesson_ids` entry in a proposal names a stored lesson.
L34. Every decision names a stored proposal.
L35. No text field holds a control or format character.
L36. Nothing in an output names a path of the machine (the data folder and where it is, the working, home and temporary folders), a host, a user or a clock time. A path a record's text holds is data: it is shown as the danger screen allows.
L37. Records are written once and never edited by the library; a changed proposal is a new proposal naming the one it replaces.
L38. Every cut is counted in the answer.
L39. IDs are unique within the data folder for each record type.
L40. Hashes recompute from the stored records.
L41. (A checked item missing from the snapshot the proposal names is a problem; from a later snapshot, stale.) A proposal with `affected_checked: true` holds a `catalogue` object and an `item_sha256`, and its `affected_id` is an item ID of that snapshot when the snapshot is supplied.
L42. A proposal with `affected_checked: false` holds `catalogue: null` or a gap note or `defaults` row that says why the item is not checked.
L43. No stored proposal lists lessons whose proposal keys (`library`, `affected_id`) differ, and no two stored proposals that are not superseded share one key.
L44. A read without a catalogue snapshot never shows a checked proposal as fresh: its staleness is stated as not known.

## 11. Testing

### 11.1 Independent checker

An independent checker is written by a different author than the builder. It reads the design and the invariants
(L01–L44) and checks that the implementation satisfies each one. The checker imports neither the package nor
the builder's test code.

### 11.2 Leaf-mutation

For every scenario, a mutation is a single change to the input (a dropped field, a wrong type, a hostile string,
an unknown word, a duplicate ID). Each mutation must produce a specific, expected outcome (refused, degraded
with a note, cut). The mutation names the invariant it tests.

### 11.3 Independent oracle and fuzz

`tests/oracle.py` is a third statement of the grouping and state properties, written by reachability over the
records alone, importing neither the package nor the checker. `tests/fuzz.py` generates input from a seed:
valid records, records with missing or wrong-type fields, hostile strings, unknown words, duplicate IDs. For
each: the reader never raises; the exit is 0, 1, 2 or 3; the oracle agrees. `LEARN_FUZZ=N` sets the count
(default 300).

### 11.4 Scenarios with deliberate breaks

`data/scenarios/<name>/` holds invented scenarios. Each has input files and an `expect.toml` stating what
should happen. Scenarios include: `clear-to-hunt` (a CLEAR improvement record round-trips into a proposal for
HUNT), `hostile-text` (planted instructions, command shapes, control characters), `empty-intake` (no files),
`duplicate-intake` (same content twice), `stale-proposal` (target hash changed), `missing-verification`
(accept refused), `over-cap` (more files than the cap), `stale-decision` (decision hash does not match),
`unknown-library` (token not in the known list), `duplicate-id` (two files with one ID).

### 11.5 Bounds

Text cap: 1000 characters. List cap: 100 entries. Files per intake: 100. Gap notes per lesson: 20. MCP text
cap: 60,000 characters. MCP message cap: 1,000,000 bytes. MCP rate: 600 calls per minute.

### 11.6 Temp-folder hygiene

Tests create temporary data folders, run commands, check results, and remove the folder. No test leaves files
behind. No test reads from or writes to the user's home folder.

## 12. Risks

- **Stale proposals.** A library's content changes after a proposal is written. LEARN marks the proposal
  against a target hash; if the hash is gone the proposal is stale, not silently applied.
- **Stale decisions.** A proposal is changed after a decision was written. The decision's `proposal_sha256`
  no longer matches; the decision counts for nothing and is reported as stale.
- **Proposal flood.** Many lessons produce many proposals for the same library. LEARN groups by affected ID
  so a person sees one proposal per item.
- **Root-cause drift.** Analysis is subjective. LEARN records who grouped and when; a different person may
  regroup, and both groupings are kept.
- **Missing evidence.** A lesson names a plan hash that no longer exists. LEARN notes the gap; the lesson is
  still valid but weaker.
- **Model-drafted analysis.** A model's grouping is a lead, not a conclusion. It is labelled and never gates.
- **Cross-phase confusion.** A lesson learned in ASSESS may concern HUNT's content. LEARN keeps `phase` and
  `library` separate; a reader sorts by either.

## 12a. Phase (the phase-document contract)

`learn phase` is the verb that makes LEARN a phase module of the family loop: it comes after EVAL. It reads a filled `eval-ledger/1`,
the issues, outcomes, plans and lessons handed in, and prints one `phase-document/1`. The code is `learnlib/phase.py` (the document),
`ledger.py` (the ledger read as hostile input), `phasecmd.py` (the arguments and exit codes) and the vendored spine
(`learnlib/spine/`). The design is in docs/phase-spec.md and docs/notes.md; the grouping rule of section 3 and the 4.6 rule of
section 4 are used as they are, and nothing in sections 1 to 11 changed.

## 13. Deferred (stage C and beyond)

- Cross-library analysis: lessons from multiple phases grouped by root cause across libraries.
- Export of proposals in a format Strat2Task or CASE can ingest.
- A lessons-learned agent loop that routinely scans open lessons and drafts proposals.
- Automatic proposal generation from ledger analysis.
- Integration with CASE's publish gate.
- A web interface.
- A scheduled review agent.
- Authenticated decision records (the host's work; until then, decisions are `stated`).
- Fetching a library's catalogue: these slices only read snapshot files a person or the host supplies.

## Questions for the owner

Each question states the default used unless told otherwise.

1. **Should `learn intake` accept a directory of TOML files as well as individual files?** Default: no, only
   individual files are accepted. A directory is an error (exit 2).
2. **Should the `affected_id` on a proposal default to the lesson's `subject` when no explicit target is given?**
   Default: yes, `affected_id` is the one-line folded lower-case `subject` of the source record.
3. **Should `learn analyse` store every analysis it generates, or only the latest?** Default: every analysis
   is stored, so a person can compare groupings over time.
4. **Should `learn gaps` list libraries with no lessons, or lessons with no proposals, or both?** Default:
   both. Libraries with no lessons are listed as gaps; lessons with no proposals are listed as gaps.
5. **Should the MCP server support a `learn_intake` tool?** Default: no. Intake is a CLI-only command because
   it writes records and a person should be at the keyboard.
6. **Should `learn accept` and `learn reject` be idempotent?** Default: yes. Accepting an already-accepted
   proposal exits 0 with a note; rejecting an already-rejected proposal exits 0 with a note.
7. **Should the `severity` and `priority` fields be settable after intake?** Default: no, they are set at
   intake from `--severity` and `--priority` or defaults. Changing them requires writing a new record, which is
   a person's action outside LEARN's commands.
8. **Should `learn propose` accept multiple lesson IDs at once?** Default: no, one lesson ID per call. A
   person may call it multiple times; the grouping by `{library, affected_id}` merges them.
