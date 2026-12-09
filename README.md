# LEARN

LEARN: Lessons, Evidence, Analysis, Root Causes, Next Steps.

**LEARN takes no action.** It keeps records and prints. A proposal changes nothing until a person applies it, in the other
library the proposal is about. `accepted-stated` is a claim written in a file by someone who typed a name: it is not an
authenticated decision and nothing is done because of it. **LEARN does not say why something failed: it says where to look.**
`learn phase` is its phase of the family loop: handed a scored ledger, the issues and the plans, it prints one document of leads
to look into and proposals for the module each concerns.

**Status: usable for exercises only. It has not been reviewed by a person.** Stage B of the plan (`docs/plan.md`) is built, and `learn phase` with it:
intake of `improvement/1` files, the grouping of lessons, proposals checked against catalogue snapshots, stated decisions, an
independent checker that every write passes, the invented scenarios and a fuzz, the private overlay and the read-only
MCP server. Not built (Stage C): authenticated decisions (the host's work, so `accepted` and `rejected` do not exist yet), the
scheduled review agent that drafts proposals, and the hand-off of an accepted proposal to each library in the form it takes.
Real lessons live in your own data folder, never in this repository, which ships invented examples.

LEARN is the lessons-learned library of the family. It keeps lessons (what went wrong or right, in any phase), groups
them by root cause and states proposals (a concrete change to another library's content) that a person accepts or rejects.
No network contact, no credentials, no change to any system. Python 3.11 or later, standard library only. Package
`learnlib`, command `learn`, token `learn`.

## Use

Every command takes `--json` (print the `library-answer/1` document), `--data DIR` (a data folder of stored records; without
it the invented examples shipped in `learnlib/data/examples` are read) and `--context DIR`.

```sh
learn describe --json
learn list
learn list --state proposed --library hunt --json
learn list --query isolation
learn get LRN-0004
learn get PRP-0001 --section affected --json
learn accept PRP-0001 --by "B. Reviewer" --date 2026-03-12 --verification-seen   # a dry run: nothing is written without --data
learn reject PRP-0001 --by "B. Reviewer" --date 2026-03-12 --reason "The wording is unclear." --json
learn get DEC-0002   # outweighed by the later decision DEC-0001, still served
learn gaps
learn catalogue --json
learn get LRN-9999   # exit 2: an unknown ID, with the nearest valid IDs
learn intake learnlib/data/improvements/example-1.toml --date 2026-01-02   # a dry run: nothing is written without --data
learn analyse --date 2026-01-02
learn analyse --by library --date 2026-01-02 --json
learn propose LRN-0001 --date 2026-01-02   # a dry run: the item is not checked, no catalogue for hunt
learn propose LRN-0001 --catalogue learnlib/data/catalogues/hunt-example.json --date 2026-01-02 --json
learn list --state proposed --catalogue learnlib/data/catalogues/hunt-example.json   # exit 3: an item changed since
learn check
learn check --catalogue learnlib/data/catalogues/hunt-example.json --json   # exit 3: only notes, a stale proposal
learn scenarios
```

Exit codes: 0 done; 3 served but incomplete (a damaged or odd data folder, a stale decision); 1 refused or a failed check;
2 input not known or unreadable (an unknown ID, a data folder that cannot be read, a command line that cannot be read).
A traceback never reaches standard output.

## Phase: where to look

`learn phase [INPUT...] [--case ID] [--made-at TIME] [--out DIR] [--context DIR] [--catalogue FILE]... [--json] [--for TOKEN]`
is the phase of the family's loop that comes after EVAL (family contract part 17, revision 5 patch 2, `docs/contract-17.md`; `describe --json` says `part17_revision: 5` and `part17_patch: 2`; what it does here is
`docs/phase-spec.md`, and `docs/phase-document.md` is the hand-off for whoever reads the document: kinds, IDs, keys, `for`, the `Change` words). It is a function: it is handed documents and hands back ONE Markdown document for a person or an agent to
act on, and it keeps nothing, reads no clock and gives the same bytes for the same inputs. EVAL's scored ledger says WHAT was
done against what was planned; LEARN says what to look into to find out why, and proposes changes addressed to the module each
concerns. It never states a cause. A person or an agent works that out.

The inputs are a filled `eval-ledger/1`, EVAL's guide document, `phase-issue/1` and `phase-outcome/1` records, the phase documents
concerned (the plans), `improvement/1` lessons, catalogue snapshots and LEARN's own earlier document. Handed less, it makes the best
document the data allows and lists each gap with what would close it; handed nothing it says what it needs and exits 0. The items:

| Item | What it is |
|---|---|
| `lead` | one for each library item (or objective) that was not scored done or met, addressed to the library the ledger row names (leads are grouped by that library); the rows left unknown with nothing behind them are ONE lead. It rests on the plan item and the ledger rows of the item (an objective by its row, `<row>#<key>` where it has a key), and carries forward the plan item's `concerns` (each one token). It carries the item key `for`, the token of the module it is addressed to; what was handed in is BESIDE it (below) |
| `look` | one more place to look under a lead (its `group` is the lead's ID) that LEARN names itself: what the plan item rests on, the item a lesson concerns |
| `proposal` | a change to that library's content or plan, always `proposed` and never applied, and only where an issue or a lesson supports it; none for an item a superseding plan does not carry. It carries `for` (the module it is for, which reads it in that state) and two `shown` rows a receiver reads as data: `Change` (`add-prerequisite`, `plan-first`, `reword`, `look-at-timing`, `other`) and `About` (the item it concerns in the receiver's document); the item's text is the free text |
| `word` | the legend (`legend: true`): what a lead, a look and a proposal are; that a proposal changes nothing until a person takes it in the other module; that nothing here says why |

What was handed in goes `beside` the lead (revision 3), as carried text with the hash of its input and the record's own ID: `Planned`
(the item as planned, once), `Scored` and `Reason` (the scorer's word and one line, each cited by its ledger row), `Intent grade` (the intent grade and its why, written as the scorer wrote it, below), `Issue` for each
issue logged, `Outcome` (the newest) and, for a plan that supersedes an earlier one and does not carry the item, `Not carried` (the
reason). `beside` is outside a lead's hash, so a lead is the same item, hash and all, from cycle to cycle while the same thing is
open, whatever issue is logged or outcome handed in.

Handed-in text is shown as it was written (one line, screened; a carried row is not read for words, hashes or paths), so a proposal
that says an issue was `done` or `applied` needs no mark. What a reader sees beside an item is its `shown` rows; `detail` is data
for programs and is never printed. Causes name what was handed in: a `ledger-row`, an `issue`, an `outcome` or a lesson `record`, so
a cycle handed only a ledger and issues can add, change and retire leads without a plan document. The ledger reader takes what EVAL
writes (`kind`, `key`, `replaces`, `unplanned`, `[[objective]]` rows with `read`) and says the keys it does not know.

The intent grade (EVAL's `intent` and `intent_why` on a piece of work) is read beside the score and kept apart from it: the score says whether
the work was done, the intent grade whether it served what was wanted. A lead for an item shows both, each in its own `beside` row (`Scored`,
`Intent grade`), exactly as written. Four pairs get a lead of their own wording, each saying where to look and never why: done (or done differently)
and the intent not met, "look at whether the plan asked for the right thing" (addressed to the module that planned it, `asks: attention`); done
and the intent met in part, "look at what was left out"; not done or partly done and the intent met, "the intent was met without this work as
planned: look at whether the step is still needed", with a proposal `Look at retiring <step>: its intent was met without it` (`Change` `other`,
`About` the step); and `cannot tell`, one gap, `The intent could not be graded for these.`, that lists the items and says what would close it
(hand in the goal document or the outcome), and one lead for `eval` that holds each reason beside it for the items with no lead of their own.
Done and meets the intent gives no lead. The headline counts how many rows got each of the four words (`Intent graded: 3 meets intent, 2 partly
meets intent, 2 does not meet intent, 3 cannot tell.`). A ledger with no `intent` key is an older, valid ledger: one assumption, no gap, and
every older rule as before. The grade never touches a hash or the hash check.

A second call that is handed the first document keeps every lead that still concerns the same item, and retires a lead whose item
is now scored done or met, with a ledger row as the cause. `--for TOKEN` prints a view: the same document narrowed to what is addressed
to that module (one line says how many others were left out), with `view_of` (the data hash of the full document) and `view_for`; it is
never written with `--out` (exit 2), and a view handed in to another call is named in `built_from` by `view_of`. `describe` declares it
under `phase.view` (the full list of readers). A receiving module matches a lead by the `concerns` it carries forward from the plan item, and reads
the item key `for` (revision 4; `--for TOKEN` narrows by it).

Revision 5, patch 2 (an item for a module says what it asks: `asks: change` on a proposal, `asks: attention` on a lead and a look; the parent line prints a proposed child as `<ID>: <text>`; `beside` is left out when it has no rows; a step scored `done-differently` that the plan lists under `Already done by record` is no disagreement). `item_sha256` of a ledger row is the hash of the scored item in its own document, compared with the plan item's own hash; `row_sha256`, where
present, is compared with the guide's row. A ledger made before (the guide row's hash in `item_sha256`) is read without a false alarm, with one assumption;
only a hash that matches neither is the gap `reads differently now from the item that was scored`. Only work gets a lead: a ledger row for an item whose kind has
`acts: false` (a limit, a goal, an effect), or that the documents handed in do not hold as work, gets none and is not a row left unknown; one assumption says how
many were set aside, and "rows left unknown" names each remaining item by its ID. Gaps with the same wording about several items are ONE gap with `items`, shown once
under "Needs a person" with the IDs. A person's decision about a proposal is shown beside it (`Decided`: accept or reject, by whom) and LEARN applies nothing: the
module the proposal is for does. A proposed child is listed once, on its lead's line (`Proposals: PRP-0001: <its text>`), and each table's lines follow that table.

An outcome never changes the item it names (revision 4, D5). Handed in with no ledger that scores the item, an outcome that says it was
`done` goes beside the lead and a `proposed` row (`RET-<lead ID>`, cause kind `outcome`) suggests retiring the lead; the lead is retired
only by the next ledger that scores the item or by a person's decision, because EVAL's ledger is the accountable record. A plan step listed
under the lane `Already done by record` needs no lead where a ledger row says otherwise: a gap says the ledger and the plan's record
disagree, and an existing lead shows both beside it.
`learn outcome new` and `learn issue new` print the blank forms of the two records a person writes back. `learnlib/data/phase-examples` (a ten-item cycle with a ledger of the older shape, made by running the library) and `learnlib/data/phase-examples-intent` (a small cycle whose ledger carries the intent grade: every pair that gets a lead of its own wording)
each hold an invented run of two cycles, made by `python3 -m tests.make_phase_examples` and compared byte for byte by a test. The
MCP server has a read-only `learn_phase` tool (documents as objects in, the data of the document out).

```sh
learn phase                                                                  # nothing handed in: it says what it needs
learn phase learnlib/data/phase-examples/inputs/PLANS_20261201T090000Z.md learnlib/data/phase-examples/inputs/EVAL_20261201T090000Z.md learnlib/data/phase-examples/inputs/ledger-1.toml learnlib/data/phase-examples/inputs/issue-1.toml learnlib/data/phase-examples/inputs/issue-2.toml learnlib/data/phase-examples/inputs/issue-3.toml learnlib/data/phase-examples/inputs/improvement-1.toml --case C-0001 --made-at 2026-12-08T09:00:00Z
learn phase learnlib/data/phase-examples/inputs/ledger-1.toml --made-at 2026-12-08T09:00:00Z --for eval --json
learn outcome new plans PLN-0004
learn issue new plans PLN-0004 --phase plans
learn phase --made-at yesterday   # exit 2: a time that is not a UTC time
learn phase --help                # prints usage, exit 0; a catalogue snapshot may be handed in as an INPUT
```

Exit codes of `phase`: 0 a document was made, whatever it lists as gap or assumption; 3 a document was made and an input could not
be used (or a text was cut at 400 characters); 1 the file to write already exists; 2 a bad argument or a path that does not exist.
Section "Phase: points settled while building" of `docs/notes.md` says every place the contract or the spec was silent or awkward.

## Intake and analysis

`learn intake FILE... --date D [--severity S] [--priority P] --data DIR` reads `improvement/1` TOML files (the record CLEAR
writes) as hostile input and stores each as `lessons/LRN-NNNN.json`. A file is left out only when it is not valid TOML, is not
a table or does not say `schema = "improvement/1"`, or cannot be read (too large, a link, not a regular file, not there); each
such file is named with its reason. Everything else is kept: a missing or wrongly typed field is a gap note or a default
stated in the lesson (`gap_notes`, `defaults`), an unknown library, kind or phase is kept as written. The same content is not
stored twice (the answer names the lesson it matches); at most 100 files, 100 list entries and 1000 characters a text are read,
and every cut is counted (exit 3). IDs are the highest number plus one, in the order of the sorted file names. A record is
written once and never over another. `--date` is required because nothing here reads a clock.

`learn analyse [--by root-cause|library|phase] --date D --data DIR` groups the stored lessons without a model: by root cause
the key is (kind, library, folded lower-case subject), by library the library, by phase the phase; clusters are in key order,
lesson IDs in number order. The grouping is stored as `analysis/ANC-NNNN.json`; the same lessons already analysed by the same
grouping store nothing new, and the answer says so.

Without `--data` neither command writes anything: they say what they would do (the IDs shown are those they would take).
With a data folder they exit 0 done, 3 served with something left out or cut (some file unreadable, a cut), 1 refused (two files
hold one ID, a record could not be written), 2 when no file was readable or an argument is wrong.

```text
learn intake report-1.toml report-2.toml --date 2026-01-02 --data ./my-lessons
learn analyse --date 2026-01-02 --data ./my-lessons
```

## Proposals

`learn propose LRN-NNNN --date D [--item ID] [--catalogue FILE]... [--verification-observable T --verification-expected T]
[--replaces PRP-NNNN] --data DIR` turns the changes a lesson names (`source_proposals`) into `proposals/PRP-NNNN.json`, one for
each key (library, affected item). The affected item is CHECKED where that can be shown: `--catalogue FILE` is one library's
`catalogue --json` output (`library-catalogue/1`), read as hostile data (schema first, a plain-token library, a size cap,
at most 20,000 item IDs); an item ID named exactly once in the lesson's subject (else in the change) is the item, and the
proposal records the snapshot and the item's hash. Where none, several or no snapshot, the item is the folded subject and
the answer says why in a gap note or a default row. A new lesson whose key matches a live proposal does not change it
(records are written once): it writes a new proposal that names the old one in `replaces` and lists the union of the lessons.
A checked and an unchecked proposal never merge. `get`, `list` and `gaps` take `--catalogue` too: a checked proposal whose item
changed or is gone is served with a note and exit 3; without a snapshot its staleness is "not known", never fresh. Without
`--data` `propose` writes nothing.

## Decisions

`learn accept PRP-NNNN --by NAME --date D --verification-seen --data DIR` and `learn reject PRP-NNNN --by NAME --date D --reason
TEXT --data DIR` write `decisions/DEC-NNNN.json`, a `learn-decision/1` bound to the proposal's hash. A typed name proves
nothing, so a decision is a claim written in a file and every output says so: the states are `accepted-stated` and
`rejected-stated`, never `accepted` or `rejected` (those wait for an authenticated record from the host, which is not built).
`accept` refuses (exit 1) a proposal with no verification, a replaced (superseded) proposal, and a call without
`--verification-seen` (the refusal shows the verification text to read); `reject` needs a reason. `--by` and the reason are read
as one printable line and screened when shown. Deciding again writes a new decision: the later date wins, equal dates the higher
number. A proposal edited by hand after a decision makes that decision stale and it counts for nothing. No MCP tool writes
a proposal or a decision. Without `--data` these commands write nothing.

## The records

A data folder holds one JSON file for each record: `lessons/LRN-NNNN.json`, `proposals/PRP-NNNN.json`,
`analysis/ANC-NNNN.json`, `decisions/DEC-NNNN.json`. The schemas are in `docs/design.md` section 1. Nothing computed is
stored: the state of a lesson or a proposal, its trust word and a decision's standing are derived on every read from the
records present. A key a record does not define (a `state`, say) is reported and ignored, so no file can raise a state.

| State | What makes it |
|---|---|
| `open` | no analysis and no proposal names the lesson |
| `analysed` | an analysis lists it in a cluster |
| `proposed` | a live proposal lists it and no current decision counts |
| `accepted-stated`, `rejected-stated` | a decision bound to the proposal's current hash says so; a typed name proves nothing, so these say "stated" |
| `superseded` (a proposal's only) | another proposal names it in `replaces` |

A lesson with several proposals takes the weakest of their states. A decision written against another version of its
proposal is stale and counts for nothing. Trust words are `skeleton`, `drafted`, `reviewed`, `tested`; nothing a file says
can make a record more than `drafted`.

Text from a record is read as one printable line, at most 1000 characters, before it is shown; a cut is noted. It then goes
through the danger screen (`learnlib/danger.py`, design 7.3): a text that plainly is a trap (a fetch that is run, an opaque
string, words addressed to a model, a defence turned off, access given, a wipe, the shape of a command line) is shown as
`[withheld: <class>]` and the note names the field and the class. The screen is for text from outside only: the library's own
vocabulary (family tokens, schema and state words, its fixed wordings, a sha256) is never withheld. It is no judge of meaning:
what it passes is still data that a person reads.

## The checker, the scenarios and the overlay

`learn check [--data DIR] [--catalogue FILE]... [--json]` runs the independent checker (`learnlib/lint.py`, written from the
design alone; it imports only the standard library) over a data folder: exit 0 clean, 3 only notes, 1 a problem, 2 the folder
cannot be read. Every command that writes runs it first, over the folder as it would be, and refuses (exit 1, the checker's
reasons, nothing written) a record that would bring a hard problem. `learn scenarios [--json]` runs the invented end-to-end
scenarios (`learnlib/data/scenarios/`) and their deliberate breaks of the stored folder, which the checker must refuse. The
shipped example folder was made by running the library (`tests/make_examples.py`), so it checks clean.

The private overlay (`--context DIR`, else `FAMILY_PRIVATE_DIR`) holds, under `learn/`, catalogue snapshots and the list of
people who may be named in `--by`. It can only add caution, and an answer that read it is `private: true`
(`docs/context.md`). `docs/testing.md` says how the suite is organised, how to run it (`LEARN_FUZZ=1500` for a longer fuzz)
and what it does not prove.

## Documents

`docs/design.md` is the design, `docs/decisions.md` the decisions it rests on, `docs/plan.md` the build plan,
`docs/contract-17.md` part 17 of the family contract (HUB's copy, kept equal while HUB reports the same revision and patch; the rest of HUB's contract is HUB's and is no longer copied here), `docs/notes.md` the points the design left open and how they
were settled in the build, `docs/context.md` the private overlay, `docs/testing.md` the tests. `NOTICE` names the third-party
names used.

Tests: `python3 -m unittest discover -t . -s tests`.

Licence: Apache-2.0.
