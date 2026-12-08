# LEARN

LEARN: Lessons, Evidence, Analysis, Root Causes, Next Steps.

LEARN is the lessons-learned library of the family. It keeps lessons (what went wrong or right, in any phase), groups
them by root cause and states proposals (a concrete change to another library's content) that a person accepts or rejects.
It takes no action: no network contact, no credentials, no change to any system. Python 3.11 or later, standard library
only. Package `learnlib`, command `learn`, token `learn`.

**Status: stage A of the plan (`docs/plan.md`), without the MCP server.** What is built: the stored records of four kinds
and their computed state, and the commands that read them by ID. What is not built yet: intake of `improvement/1` files,
analysis, proposals, `accept` and `reject`, the private overlay (`--context` is accepted and ignored, with a note), the independent checker, and the
read-only MCP server (`tests/test_mcp.py` is written and skipped until `learnlib/mcp.py` exists). Real lessons live in your
own data folder, never in this repository, which ships invented examples.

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
learn get DEC-0005   # exit 3: the decision is stale
learn gaps
learn catalogue --json
learn get LRN-9999   # exit 2: an unknown ID, with the nearest valid IDs
```

Exit codes: 0 done; 3 served but incomplete (a damaged or odd data folder, a stale decision); 1 refused or a failed check;
2 input not known or unreadable (an unknown ID, a data folder that cannot be read, a command line that cannot be read).
A traceback never reaches standard output.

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

## Documents

`docs/design.md` is the design, `docs/decisions.md` the decisions it rests on, `docs/plan.md` the build plan,
`docs/contract.md` the family's shared contract (copied unchanged), `docs/notes.md` the points the design left open and how they
were settled in the build.

Tests: `python3 -m unittest discover -t . -s tests`.

Licence: Apache-2.0.
