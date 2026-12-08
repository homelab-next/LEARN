# LEARN: decisions

Date: 2026-12-07. These override the outline where they differ. The design (docs/design.md) is built on them.

- Item key `LRN-NNNN` (sequential within a data folder); proposals `PRP-NNNN`; clusters `ANC-NNNN`.
- `improvement/1` (the record CLEAR writes and reads today, described in the shared contract) is taken AS IS on intake:
  LEARN never changes that format. LEARN's own analysis is stored separately in its own records.
- One proposal per affected library item (lessons are grouped under it), not one per lesson.
- Family gate words reused (`none`, `approve`, `two-person`); a person accepts or rejects a proposal; a model may only suggest, labelled.
- LEARN stores hashes and locators as evidence, never copies of ledger lines or case data.
- `severity` (low/medium/high) and `priority` (fix/mitigate/monitor); defaults `medium` and `fix`, stated as defaults when not given.
- A falsifiable verification per proposal (how a person would see the change worked): optional in stage A, required for acceptance in stage B.
- A scheduled review agent is stage C; stages A and B are person-driven.
- From the earlier material reuse the lesson fields by kind: symptom, contributing factors, root cause, corrective action, preventive control,
  verification, and its status idea; add what it lacked: evidence, next-step owner/due/priority, lessons from ANY phase.
- Package `attacklearn` is NOT required; use package `learnlib`, command `learn`, token `learn`. Python standard library only. Apache-2.0.
- The private overlay already exists as one private repository for the family; LEARN reads only its `learn/` subfolder (`--context DIR` or
  FAMILY_PRIVATE_DIR). Real lessons live in the owner's data folder (`--data DIR`), never in the public repository, which ships invented examples.

## Rulings made while reviewing the design draft

- A decision is its own record (`learn-decision/1`) bound to the proposal's hash; a proposal never holds a state or a decider.
- A typed name proves nothing: such a decision gives `accepted-stated` or `rejected-stated`. `accepted` and `rejected` wait for an
  authenticated record from the host, which these slices do not build.
- Nothing computed is stored: lifecycle state and trust status are derived on every read from the records present.
- Exit codes follow the shared contract: 0 done, 3 served but incomplete, 1 refused or a failed check, 2 input not known or unreadable.
- A lesson may name any library, kind or phase: an unknown one is kept with a stated default and never refused.
- `severity` and `priority` are given at intake or defaulted; they are not fields of `improvement/1`.
- IDs are the highest existing number plus one; no counter files; a gap is kept and never reused.
- The root-cause key is (`kind`, `library`, folded `subject`).
- Owner, 2026-12-07: a proposal's affected item is CHECKED against the target library's catalogue snapshot in the first build
  (design 4.6): one exact item ID named in the lesson makes it checked; none, several or no snapshot leaves it as a person's text,
  with the reason stated. A person may name the item with `--item`.
- Records are written once; a changed proposal is a new proposal that names the one it replaces.
- Build order in the family: LEARN, then ASQ, then GOALS, then LOADOUT.

## Rulings of the reconciliation (Stage B, tasks 13 and 14)

Made 2026-12-07 when the library, the independent checker, the example data and the design were set side by side. The design is
amended where these say so; docs/notes.md lists who was wrong in each (R1 to R21).

- `content_hash` is the SHA-256 of the canonical JSON of the thirteen source fields listed in design 2.3.
- A lesson that only superseded proposals list is `analysed` (an analysis lists it) or `open`.
- An item missing from the snapshot a proposal names is a problem (L41); from a later snapshot it is stale, a note.
- A proposal stores `gap_notes` and `defaults` (the rows of design 4.6); a proposal without them is read with empty lists. This
  replaces notes 45.
- A stored text holds no tab: tab and line break are white space folded to one space (L35 wins over 7.1).
- A cluster's `cluster_id` is `<analysis ID>-NN`; only the analysis has an `ANC` ID. The checker runs L01 to L44.
- `root_cause_text` is the kind of the key as grouped for root-cause and empty for the other groupings.
- The `change` of a proposal that unites lessons is their distinct changes joined by `; ` and cut at 1000.
- A person's `--item` without a snapshot is the key of the unchecked proposal; a lesson with no subject is keyed on its own
  lower-case ID.
- Library, kind, phase and subject are matched by the one-line reading with case folded.
- L36 is about the machine (its folders, host, user, clock), not about text a record holds. A record's text cannot imitate the
  placeholder `[withheld: ...]`: it is withheld as `obscured`.
- A cut that a note names makes the answer `cut: true` and is counted in `data.more`.
- Every write is checked by the independent checker before it is kept; it refuses what it would add a hard problem for.
- The overlay: `learn/catalogues/<token>.json` and `learn/deciders.toml` only; a listed decider is still `accepted-stated`; a file that
  cannot be read as a deciders list names no one; answers that read the overlay are private.


## Rulings made while building `phase` (2026-12-08)

- `learn phase` applies part 17 of the family contract (`docs/contract-17.md`, held here unchanged) to LEARN; `docs/phase-spec.md` is what it
  does. HUB's `phasedoc.py`, `records.py` and `inputs.py` (and the four small parts they stand on) are vendored unchanged into
  `learnlib/spine/`; a test holds them equal to HUB's.
- It never states a cause: what is said about the work is the scorer's or a person's words, carried as written; the rest is fixed
  wording and IDs. A proposal is always a `proposed` row for the receiving module, only where an issue or a lesson supports it, and
  never "retire" because something was not done.
- One lead for each item not scored done or met, addressed to the library of its ledger row (never guessed); the rows left unknown
  with nothing behind them are one lead. Docs/notes.md, "Phase: points settled while building", lists every other point.
