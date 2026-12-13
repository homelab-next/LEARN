# LEARN

LEARN (Lessons, Evidence, Analysis, Root Causes, Next Steps) keeps lessons from any phase of the work, groups them by root cause, and states proposals (a concrete change to another library's content) that a person accepts or rejects. Apache-2.0. Python 3.11 or later, standard library only. Package `learnlib`, command `learn` (`python3 -m learnlib` from a copy of this folder), token `learn`.

**LEARN takes no action.** It keeps records and prints. A proposal changes nothing until a person applies it, in the other library the proposal is about. `accepted-stated` is a claim written in a file by someone who typed a name: it is not an authenticated decision and nothing is done because of it. **LEARN does not say why something failed: it says where to look.**

## Status

Version 0.2.3, usable for exercises only. It has not been reviewed by a person. Built (Stage B of `docs/plan.md`): intake of `improvement/1` files, the grouping of lessons, proposals checked against catalogue snapshots, stated decisions, an independent checker that every write passes, the invented scenarios and a fuzz, the private overlay, a danger screen on text it reads, the read-only MCP server, and `learn phase` (the phase after EVAL: a scored ledger, the issues and the plans in, one document of leads and proposals out). Not built (Stage C): authenticated decisions (the host's work, not built, so `accepted` and `rejected` do not exist yet), the scheduled review agent that drafts proposals, and the hand-off of an accepted proposal to each library in the form it takes. Real lessons live in your own data folder, never in this repository.

## Try it

Without `--data` the invented examples in the package are read, and a writing command is a dry run.

```sh
learn list
learn get LRN-0004
learn analyse --date 2026-01-02   # a dry run: "nothing was stored: no --data folder was given"
learn check
learn get LRN-9999   # exit 2: an unknown ID, with the nearest valid IDs
learn phase   # nothing handed in: exit 0, and the document says what it needs
```

`list` prints one line for each lesson (`LRN-0001  lesson  analysed  drafted  ...`); `check` prints "0 problems, 0 notes". Exit codes: 0 done; 3 served but incomplete; 1 refused or a failed check; 2 input not known or unreadable.

## Commands

| Command | What it does |
|---|---|
| `learn describe` | what a program reads first |
| `learn list`, `learn get` | read lessons, proposals, analyses and decisions |
| `learn gaps` | what is missing, in the design's words |
| `learn catalogue` | the records as a `library-catalogue/1` |
| `learn intake` | store `improvement/1` files (the record CLEAR writes) as lessons |
| `learn analyse` | group stored lessons by root cause, library or phase, without a model |
| `learn propose` | turn the changes a lesson names into proposals, checked against catalogue snapshots |
| `learn accept`, `learn reject` | a stated decision bound to one proposal's hash |
| `learn check` | the independent checker over a data folder |
| `learn scenarios` | the invented end-to-end scenarios |
| `learn phase` | the loop verb: ledger, issues and plans in, one Markdown document of leads and proposals out (also `learn outcome new`, `learn issue new`) |
| `python3 -m learnlib.mcp` | a read-only MCP server |

Every command takes `--json`, `--data DIR` and `--context DIR`.

## What it does not do

No network contact, no credentials, no change to any system. It reads no clock (`--date` is required where a date is stored). It never applies a proposal: the module the proposal is for does. A traceback never reaches standard output.

## Where it sits in the family

`learn phase` comes after EVAL in the loop that HUB runs; EVAL's scored ledger says what was done against what was planned, and LEARN says where to look and addresses proposals to the module each concerns. See [HUB's family page](https://github.com/homelab-next/HUB/blob/main/docs/family.md). The text of HUB's contract is read from HUB and not copied here, apart from part 17.

## Read more

- `docs/usage.md`: every command, the phase verb in full, intake, proposals, decisions, the records, the checker
- `docs/design.md`, `docs/decisions.md`, `docs/plan.md`, `docs/outline.md`: the design, the decisions it rests on, the build plan, the first outline
- `docs/contract-17.md`, `docs/revision-6.md`: part 17 of the family contract (HUB's copy)
- `docs/phase-spec.md`, `docs/phase-document.md`: what `phase` does and the hand-off for whoever reads its document
- `docs/notes.md`: points the design left open and how the build settled them
- `docs/context.md`: the private overlay; `docs/testing.md`: the tests; `NOTICE`: the third-party names used

Tests: `python3 -m unittest discover -t . -s tests`

Before a push: `tools/check` (leak scan, copies, the suite); `tools/install-prepush-hook.sh` runs it on every push.
