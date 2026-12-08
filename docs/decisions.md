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
