# LEARN: the tests

Run them all (about 90 seconds):

    python3 -m unittest discover -t . -s tests

One file: `python3 -m unittest tests.test_fuzz`. Nothing is left in a temporary folder (`tests/test_tmp_hygiene.py` holds that,
and every test makes its folders through `tests/support.py`).

## How the suite is organised

| Files | What they hold |
|---|---|
| `test_text`, `test_canon`, `test_danger` | the one-line reading, the hash, the danger screen |
| `test_store`, `test_state`, `test_cli_read`, `test_contract`, `test_mcp` | the records, the computed states, the read commands, the family's shared contract test, the MCP server |
| `test_intake*`, `test_analyse`, `test_snapshot`, `test_propose`, `test_decide` | each write command: every row of the design's tables, hostile input, refusals |
| `test_lint*`, `lintdata.py` | the independent checker: a clean hand-built folder, one break per invariant, every leaf of a record changed, mistyped and deleted, and an AST test that it imports only the standard library |
| `test_guard`, `test_check` | every write is checked before it is kept; `learn check` |
| `test_rulings` | one test for each ruling of the reconciliation (docs/decisions.md, docs/notes.md R1 to R21) |
| `test_examples`, `make_examples.py` | the shipped example folder is made by running the library; a test makes it again and compares the bytes |
| `test_scenarios` | the eight scenarios of `learnlib/data/scenarios/` and their breaks |
| `test_fuzz`, `randomimprovement.py` | the seeded fuzz |
| `test_bounds` | the caps of the design (100 files, 100 list entries, 1000 characters, 20 gap notes, 20,000 snapshot items, the MCP text) in time and size, with 3 times slack |
| `test_context` | the private overlay |
| `test_phase`, `test_spine`, `phase_fixtures.py`, `make_phase_examples.py` | the phase spec row by row, the kit and the independent checker of HUB where HUB sits beside this repository, the vendored spine equal to HUB's, the shipped phase examples made again |
| `test_phase_fuzz` | hostile ledgers, issues and lessons through `learn phase` (`LEARN_FUZZ`, `LEARN_FUZZ_START` as above) |
| `test_docs` | every README command runs and says the exit it says; the README says what is and is not built |

There is no separate oracle: the independent checker is the oracle. Every `--json` answer the tests read is passed through
`lint.check_answer` over the folder it was made from (`tests/support.run_json`), so the states a command shows must equal
`lint.derive_states`, a stated decision must carry the word "stated", a cut must be counted, no text may hold a control
character or a path of the machine.

## The fuzz

`tests/test_fuzz.py` makes, from a seed, hostile and merely odd improvement files (missing and mistyped fields, unknown
words, planted instructions, command shapes, hidden and look-alike characters, texts and lists over their caps, files that are not
TOML) and sometimes a catalogue snapshot, and drives them through intake, analyse, propose, accept and reject in a temporary
folder. For every seed: no traceback and no internal fault; no exit 1 for honest or merely odd input; the stored folder checks with
no hard problem; every answer passes the checker; and the same files given in the reverse order store the same lessons and the
same analysis, byte for byte.

    LEARN_FUZZ=N         how many seeds (default 150, about 15 seconds)
    LEARN_FUZZ_START=K   the first seed (default 0), to look at another stretch or to repeat one

With `LEARN_FUZZ` set, the run ends by printing the share of each exit code. A failing seed is repeatable: the same seed
makes the same files.

## What the tests do NOT prove

- That the design is right. The checker was written from the design text, so where the design is wrong in the same way for both
  authors, both agree and nothing fails. The reconciliation of docs/notes.md R1 to R21 is where they disagreed.
- That a decision was made by the person it names. A decision is a claim written in a file; nothing authenticates it. No test can.
- That the danger screen catches every trap. It names what plainly is one and is no judge of meaning; a text it passes is still
  data that a person reads.
- That the fuzz covers all input. It is random from a fixed set of shapes; a long run (`LEARN_FUZZ=1500`) found nothing more than the
  150-seed one after the findings in docs/notes.md were fixed, which is evidence and not proof.
- Behaviour on another operating system, another Python version than the one the suite ran on, a very large folder, or a folder
  being written by two processes at once beyond the "number taken since the folder was read" case.
- Anything of the other libraries: LEARN reads their catalogue snapshots and never their content, and applies nothing.
- That the time budgets of `test_bounds` hold on a machine much slower than the development machine.
