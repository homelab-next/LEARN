# LEARN: build plan

Date: 2026-12-07. The design (`docs/design.md`) is authoritative and `docs/decisions.md` overrides it where they differ.
Every task is test first, one commit per coherent step, Python standard library only, and ends with the whole suite green.

## Rules for every task

- The library takes no action: it reads files, writes its own records under `--data DIR`, and prints.
- Nothing honest or merely odd is refused. Exit 0 done, 3 served but incomplete, 1 refused or a failed check, 2 input not
  known or unreadable. No traceback reaches a person.
- Text from any record, snapshot or overlay is hostile data: one printable line, limits, the danger screen (design 7).
- Nothing computed is stored. State, trust status and staleness are derived on every read (design 5, 4.6).
- Shipped data is invented. No real names, hosts, addresses or paths. Tests leave no temporary folder behind.
- The checker of task 12 is written from the design alone by an author who has not read the code it checks, and the
  authors of the other tasks do not read the checker.

## Stage A: the library by ID with the shared contract

**Done when:** `learn describe --json`, `catalogue --json`, `get`, `list` and `gaps` answer over a data folder of stored
records with honest computed states, the shared contract test passes, and the read-only MCP server serves the same.

| Task | What | Files | Proves |
|---|---|---|---|
| 1 | Scaffold: package `learnlib`, command `learn`, the constants of the design, the one-line reading of text (design 7.1, 7.2), the canonical JSON and hash | `learnlib/{__init__,__main__,cli,model,text,canon}.py`, `pyproject.toml`, `tests/test_text.py`, `tests/test_canon.py` | folding order, limits, hash of a known document |
| 2 | The store: read the four record kinds from `--data DIR`, refuse nothing readable, report duplicate IDs, unreadable files and unknown keys as counted notes; ID assignment as highest plus one | `learnlib/store.py`, `tests/test_store.py` | design 1.6 to 1.8; a damaged folder is served with notes and exit 3 |
| 3 | Computed state and trust: the table of design 5.1 with superseded proposals, stale decisions and the weakest-of rule | `learnlib/state.py`, `tests/test_state.py` | every row of the table; a hand-edited field changes nothing |
| 4 | The answers: the `library-answer/1` envelope, `get`, `list` with its filters, `gaps`, `catalogue --json`, `describe --json`, errors with nearest IDs | `learnlib/{answer,serve,catalogue,describe,contract}.py`, `tests/test_cli_read.py`, `tests/test_contract.py` (the family's contract test) | design 6; the contract test |
| 5 | The read-only MCP server: `learn_describe`, `learn_get`, `learn_list`, `learn_find`, `learn_gaps`; no tool records a decision or takes a person's name | `learnlib/mcp.py`, `tests/test_mcp.py` | design 9.2; L24 |
| 6 | Invented example data and the first documents: a data folder with lessons, an analysis, proposals and decisions in every state; README; a test that every README command runs | `learnlib/data/examples/`, `README.md`, `tests/test_docs.py`, `tests/test_tmp_hygiene.py` | the examples load clean; no temp folder is left |

## Stage B: the first useful slice

**Done when:** `improvement/1` files become lessons, lessons are grouped without a model, proposals name a checked item
where one can be shown, a person's stated decision is a record of its own, and an independent checker passes every
record the library writes.

| Task | What | Files | Proves |
|---|---|---|---|
| 7 | The danger screen: the classes of design 7.3 and 7.4, stated once; withheld text shown as `[withheld: <class>]` | `learnlib/danger.py`, `tests/test_danger.py` | each class; pinned vocabulary is never withheld |
| 8 | Intake: read `improvement/1` TOML as hostile input, the three unreadable cases, defaults and gap notes with exact wording, duplicates by content hash, caps with counted cuts, `--severity`, `--priority`, `--date` | `learnlib/intake.py`, `tests/test_intake.py`, `tests/test_intake_hostile.py` | design 2; odd types never crash; several files with some unreadable exit 3 |
| 9 | Analysis: the three groupings, ordering, the stored `learn-analysis/1` | `learnlib/analyse.py`, `tests/test_analyse.py` | design 3; the same lessons in any order give the same bytes |
| 10 | Catalogue snapshots and proposals: read a snapshot as hostile data, find the item (design 4.6), group under one proposal per key, `--item`, `replaces`, the verification | `learnlib/{snapshot,propose}.py`, `tests/test_snapshot.py`, `tests/test_propose.py` | every row of the 4.6 table; a checked and an unchecked proposal never merge |
| 11 | Decisions: `accept` and `reject` write `learn-decision/1` bound to the proposal's hash; the word "stated" in every output; no verification, no acceptance | `learnlib/decide.py`, `tests/test_decide.py` | design 1.5, 5; L09 to L12 |
| 12 | The independent checker: `learn check --data DIR` and `learn check FILE`, from the invariants of design 10 alone, imports of the standard library only | `learnlib/lint.py`, `tests/lintdata.py`, `tests/test_lint.py`, `tests/test_lint_independent.py`, `tests/test_lint_leaf_mutation.py` | each invariant fires on a hand-made wrong folder; every leaf of a record is covered or allow-listed |
| 13 | Every write is checked before it is kept: a record the checker refuses is not stored (exit 1, the reason shown); scenarios with deliberate breaks; an oracle and a fuzz that share no code with the library; bounds | `learnlib/scenarios.py`, `learnlib/data/scenarios/`, `tests/{oracle,randomimprovement}.py`, `tests/test_fuzz.py`, `tests/test_bounds.py` | no exit 1 for honest or odd input; no traceback; determinism; the caps hold |
| 14 | The private overlay (`learn/` under `--context DIR` or `FAMILY_PRIVATE_DIR`: catalogue snapshots, who may decide, added caution only), `describe` complete, the documents and the gate | `learnlib/context.py`, `docs/{context,testing,contract}.md`, `README.md`, `NOTICE` | an overlay never lowers a gate; the README says what is and is not built |

## Stage C: later

A scheduled review agent that drafts proposals, labelled until a person takes them. Decisions carried by an authenticated
record from the host. Cross-library analysis. Hand-off of accepted proposals to each library in the form it takes.

## Who builds what

Plumbing with a proven test (tasks 5 and the documents of 6 and 14) may be drafted by a local model and is read by a
reviewer before it is kept. Anything that reads hostile input or decides a state (tasks 2, 3, 7, 8, 10, 11, 12, 13) is
built by a reviewer-grade author. Task 12 has its own author.

## Phase (2026-12-08)

`learn phase` is built (docs/phase-spec.md; docs/notes.md "Phase: points settled while building"). Still to do on the family's side:
HUB's registry to list `eval-ledger/1`, `improvement/1` and the kinds `lead` and `look`; HUB's contract to give the rows of an
`eval-ledger/1` IDs a document can rest on; EVAL's own ledger code to be run against this reader.
