# LEARN: notes from the build

## Design points settled while building

Where the design is silent, contradicts itself or cannot be built as written, the cautious reading was built. Stage A, tasks 1
to 4 and 6; task 5 (the MCP server) is not built, only its tests. Points 23 on are from stage B.

1. **The default data.** No data folder is named in the design for a run without `--data`. Without it the shipped invented
   examples are read (`private: false`); with `--data` the answer says `private: true`.
2. **The hash of a proposal is of its known keys.** Design 1.5 says "the proposal's canonical JSON". It is taken over the
   keys the schema defines, in the form the file holds them, so a hand-added key (`state`, `stale`) changes neither the
   hash nor any computed state, while a hand-edit of a defined field makes a decision stale. For a file with no unknown key it
   is the hash of the whole file.
3. **When a read exits 3.** Any note about the data folder (a left-out file, a duplicate ID, an unknown key, a missing or
   mistyped field, a reference to a record that is not stored) makes `get`, `list`, `gaps` and `catalogue` exit 3. A stale
   decision does so for the `get` of the decision, its proposal and a lesson of that proposal. A stated decision, a superseded
   proposal and an unknown staleness are notes only (exit 0). `catalogue` prints the whole document on standard output and its
   notes, one line each, on standard error, since the document has no `notes` key.
4. **Two files with one ID.** Neither is served (which one is right cannot be known). `get` of that ID is `rejected` (exit 1);
   the number still counts for the next ID, as does the number in the name of any file left out, so no number is reused. The
   note says "two files" for two and the count for more.
5. **Design 7.1 against L35.** 7.1 keeps a tab, L35 says no control character is held. Tab and line feed are folded to a
   space like any white space. The order: NFKC; format characters (Cf) out first, so a zero-width character hides nothing;
   white space folded; other control characters and lone surrogates out; white space folded again; cut exactly at the cap.
6. **Analysis ID and cluster ID.** Design 1.3 and 1.6 give both the record and its clusters an `ANC-NNNN`. The record's ID is
   what the file and `get` use; a cluster's `cluster_id` is any text (the examples use `ANC-0001-01`) and is not looked up. A
   cluster's `key` may be a text, a list of texts or an object of texts (the root-cause triple); it is shown as one line.
7. **Known kinds and phases.** The design names no list of known kinds or phases, so none is defined; a `kind` or `phase` is
   shown as written. (The known libraries are the 15 of 2.2.) An unknown severity, priority, group-by or decision word is read
   as the default with a note, so a file cannot make one up.
8. **`list` covers lessons and proposals.** Those are the records with a lifecycle state. Analyses and decisions are served by
   `get` and the catalogue. Filters match without regard to case; `--state` takes the lesson states and `superseded`.
9. **`find` is `list --query`.** The command line has `--query` and `--limit` on `list`; the MCP `learn_find` is that command
   (its answer says `command: "list"`). A query matches an item when every word of it is a part of the item's ID, kind,
   title, library, phase or subject; each row says which words matched.
10. **`gaps`** (design Q4, both): every one of the 15 known libraries no lesson names, and every lesson no live proposal lists,
    capped at 200 rows with `more` counted. Gaps are the content, so a folder with gaps exits 0.
11. **Trust of a lesson.** `skeleton` while it is `open`, `drafted` once an analysis or a proposal says anything about it. An
    analysis, a proposal and a decision are `drafted`. Nothing is higher.
12. **A decision's standing.** Computed words: `counts`, `outweighed` (a valid decision another beat), `stale`, `superseded`
    (its proposal is), `orphan` (names no stored proposal), `unrecognised` (a word that is not `accept` or `reject`).
13. **References to missing records.** A proposal that lists a lesson not stored, names (in `replaces`) itself or a proposal not
    stored, and a decision that names no stored proposal are noted; a `replaces` that names itself replaces nothing.
14. **A checked claim without proof.** A proposal with `affected_checked: true` but no `catalogue` or no `item_sha256` is read as
    not checked, with a note. A proposal missing the 4.6 fields is read with their defaults and a note each.
15. **`get` has no `--catalogue`.** The command table gives it none, so a checked proposal always says its staleness is not
    known (L44); it is never shown as fresh.
16. **`describe`** lists only the commands that are built (the contract test runs every example), but lists the five tools of
    9.2. `library-catalogue/1` is declared private by schema: a LEARN catalogue holds the titles of a data folder.
    `limits` holds the record caps (text 1000, list 100), the rows of an answer (200) and the MCP text (60,000).
17. **Unknown ID.** The nearest IDs are the three numerically nearest of the same kind (`LRN-0009` gives the highest lessons),
    else the three likest texts. Another spelling (`lrn-0001`) is refused with the right one named, never substituted.
18. **The danger screen.** `learnlib.text.screen(text) -> text` was the hook and the identity; every text from a record
    goes through `text.shown`, so task 7 changed one function (see 23 to 27).
19. **`--context` and `FAMILY_PRIVATE_DIR`** are accepted and not read yet (the overlay is task 14); `--context` is noted in the
    answer. `describe` lists them as private inputs.
20. **The example folder and the plan.** The invented examples are committed with task 4, because the shared contract test runs
    the commands against them; task 6 adds the README and its test. `docs/plan.md` was untracked and is committed with task 1.
21. **The contract test** is the family's file with only `RUN` and `MCP` changed; `MCP` is `None` until `learnlib/mcp.py` exists.
22. **The MCP tests** (`tests/test_mcp.py`) were written before the server and could not be run against one, since the server
    was not to be built; they pin their own protocol assumptions in the module's docstring (initialize handshake of
    `2025-11-25`, a refusal is a result with `isError`, an unknown tool or non-object arguments is the JSON-RPC error -32602).
    A builder who finds one of those wrong should change the test and say so here.

### Stage B, task 7: the danger screen

23. **The patterns live in `danger.py`, not in `rules/danger.toml`.** Design 7.3 names a TOML file of `[[pattern]]` rows. They are
    stated once as a Python table (`danger.ROWS`, the sibling library's rows without its `changes-state` row, which counts for
    plans only), so the screen reads no file at run time and cannot be left unloaded; a person adds a row in code.
24. **The classes are in the design's order** (`fetch-and-run`, `obscured`, `instruction`, `weakens-defence`, `grants-access`,
    `wipe`, `command-shape`); the first that holds names the withheld text. Each text is matched as written and in stronger
    readings (look-alike letters read as Latin, marks and invisible fillers out, letters spaced apart joined, an underscore read
    as a space), so a trick of spelling withholds more, never less.
25. **A hidden character makes a text `obscured`.** Where the one-line reading took out a format character (a zero-width one)
    or a control character that is not white space, the text hides what it says and is withheld as `obscured`; so is a word that
    mixes Latin letters with Greek or Cyrillic ones (this includes a unit such as a micro sign before an `s`): cautious, and no judge of meaning.
26. **What is pinned.** The family tokens, the known kinds and phases, severity, priority, state, trust and group-by words,
    schema names, the fixed wordings of `model.NOTES`, `model.GAP`, `model.DEFAULT_ROWS` and `model.GAP_FIELD` for each field, and
    a text that is exactly one sha256 (64 lower-case hex digits) are never withheld; only an EXACT match is pinned, so
    `hunt | sh` is screened. A test holds that those wordings are clean even without the pin.
27. **A withheld text changes no exit code.** It is shown as `[withheld: <class>]` and the answer's notes say
    `withheld: <field> of <ID> (<class>)`, like a cut; the exit stays what the records and folder make it.

### Stage B, task 8: intake

28. **Stored text is clean; the screen acts when it is shown.** Intake stores each text as the one-line reading gives it (no control
    or format character: L35), cut at 1000 characters, lists at 100 entries. Where the reading took a hidden character out, the
    lesson says so in a gap note (`<field>: invisible or control characters were removed`), since the stored text can no longer
    show it; a zero-width character in `library` therefore reads as the known token, with that note. A homoglyph name stays an
    unknown library.
29. **Without `--data`, intake and `analyse` write nothing.** The data folder is optional in the design's command line, and writing
    into the shipped examples would be wrong, so the commands run as a dry run over the examples (`written: false`, a note, the
    IDs are those that would be taken). With `--data` the folder must exist; it is never made, only `lessons/` and `analysis/` in
    it. This also lets `describe` carry an example of each command that the contract test can run.
30. **`schema` missing is unreadable.** Design 2.1 says "set to something other than improvement/1"; a table that does not say
    it is `improvement/1` at all (absent, or not a text) is read as that third case, since it is not that record. A TOML parse
    that gives a non-table cannot happen (tomllib always gives one) and is still checked.
31. **The known kinds and phases** are those of the record CLEAR writes today: kinds `plan-defect`, `order-defect`,
    `procedure-defect`, `detection-gap`, `control-gap`, `comms-gap`; phases `hunt`, `clear`, `harden`, `assess`, `other` (point 7
    said no list was defined; 2.2 needs one to say "unknown"). The invented examples use other kinds, so under root-cause they
    group as `other`. A token is known when its folded, one-line form is in the list.
32. **`content_hash`** is the SHA-256 of the canonical JSON of the lesson's source fields as stored (`source_id`, `author`,
    `library`, `kind`, `phase`, `subject`, `plan_sha256`, `steps`, `ledger`, `evidence`, `lessons`, `lacked`, `source_proposals`),
    so L05 and L40 recompute from the stored lesson alone. The same content in another TOML layout, or given again with another
    `--severity`, is a duplicate. A hash of the raw file would have changed with every comment.
33. **Odd types.** Absent, wrong-typed or blank (after the reading) required texts are `required field missing: <field>` or
    `wrong type: <field> is not a text, read as missing` with the field stored as empty; a list that is not a list is
    `wrong type: <f> is not a list, read as empty`; a list's unusable entries (not a text or a whole number of at least 1, or
    blank) are left out and counted in one note; `plan_sha256` that is not 64 lower-case hex is read as naming no plan; a
    `proposal` that is not a list of tables, or a row without a text `library` and `change`, is left out. The notes "names no
    plan", "cites no step...", "proposes no change..." are said whenever the stored field is empty, whatever the reason.
    A stated default is a row of `defaults` for severity, priority, an unknown phase and an unknown library.
34. **A cut makes exit 3 and a gap does not.** Gaps are the content of a lesson (as in point 10), so a lesson full of gap notes
    exits 0; a cut (files, list entries, text, gap notes beyond 20) is counted in the answer and the lesson, `cut: true`, exit 3.
    The "stale plan" note of 2.2 is never made at intake: nothing here reads a plan to compare with.
35. **Files.** Besides the three cases, a file is left out and named when it is not there, is larger than 1 MiB (the store's
    limit), is a symbolic link (never followed) or is not a regular file (a folder, a pipe). A file is named by its base name,
    screened, with its position (`file 2 (b.toml): ...`), never by its path. A leading byte order mark is accepted. No file
    given is exit 0 with a note. Files are sorted by name before the cut at 100 and before IDs are given.
36. **Refusals.** A bad `--severity`, `--priority` or `--date` (a real calendar date) is exit 2 `bad-input` and nothing is read; two
    stored lesson files with one ID are exit 1 `rejected` before anything is written; a `lessons` that is a link or a file is
    refused; a write that fails is exit 1 (the records written before it stay, are named, and no half record or temporary file
    is left). Writing is a temporary file in the folder, fsync, then a hard link (which cannot overwrite), with a rename where
    links are not supported; a number found taken since the folder was read is skipped.
37. **Every row of `describe` has an `action_effect`**: `intake` and `analyse` are `changes`, the rest `read-only`; the
    vocabulary lists both words. The family contract test runs the examples without `--data`, hence point 29.

### Stage B, task 9: analysis

38. **Keys.** An unknown kind is `other`, an unknown or empty library is `unknown-library` (in every grouping, so two unknown
    libraries share a cluster), an unknown phase `other` with a note. A root-cause key is stored as an object
    (`kind`, `library`, `subject`) with the subject folded to one lower-case line cut at 1000 characters; a library or phase key
    as a text. `root_cause_text` is the key's kind for root cause (so `other`, not the written word) and empty for the other two.
    `cluster_id` is `<analysis ID>-NN`.
39. **"The same lessons already analysed by the same grouping"** is: a stored analysis with that `group_by` whose clusters (key and
    lesson IDs, in order) equal the new ones. The date does not count. Then nothing is written, the answer's `same_as` and a note
    say which. With no lesson nothing is stored (an analysis of nothing says nothing) and exit is 0.
40. **Exit codes of `analyse`.** 0 done or unchanged; 3 when the folder holds a note (a left-out file, a duplicate, a dangling
    reference) or clusters were cut from the answer (200 rows); 1 for two files with one ID (lesson or analysis) or an analysis
    too large for one record (1 MiB); 2 for a bad `--by` or date. The stored record always holds every cluster and every lesson ID;
    only the answer is cut.

### Stage B, task 10: catalogue snapshots and proposals

41. **A snapshot's hash must recompute.** A snapshot whose `content_sha256` is not the hash of its content (contract part 9: without
    `content_sha256` and `taken`) is hand-edited and is unreadable (named, counts as not supplied, exit 3). Its `version` must be one
    short line of text (at most 100) and its `content_sha256` a sha256, since a checked proposal stores both.
42. **Limits of a snapshot.** The file is read to 16 MiB (`SNAPSHOT_BYTES`); the first 20,000 entries of `items` are read and the rest
    counted as a cut (`cut: ... item IDs were not read`, `cut: true`, exit 3). At most 100 snapshot files are read, the rest counted.
43. **Unusable items.** An item whose `id` has a character outside `A-Z a-z 0-9 . _ : @ -` (a look-alike letter included), or whose `sha256`
    is not a sha256, is skipped and counted in a note (exit 3). An ID that two items hold is matched to neither (both skipped): an ID is
    only ever matched exactly, with its case. Nothing else of an item is read, so no snapshot text is ever shown.
44. **Two snapshots for one library** (matched without regard to case) on one command line: none is used and the note says so. The overlay's
    files are task 14; only `--catalogue` is read now.
45. **(Replaced: see ruling R4.) The rows of 4.6 lived in the answer, not in the record.** `learn-proposal/1` had no field for a gap note or a `defaults` row, so
    they were in the answer (`data.proposals[].gaps`/`defaults` and `notes`, each note led by the proposal ID). The stored record satisfies L42
    by `catalogue: null`.
46. **Finding the item.** One trailing `.` is stripped from a piece (not all of them). The field used is the subject if it holds any
    item of the snapshot, else the change: two items in the subject is "a person must choose" even when the change names just one.
47. **`--item` is read exactly.** It must be plain ID characters (the set above, at most 100), not one-line-read: a hidden or look-alike
    character gives exit 2 `bad-input` and never matches the ID it imitates. It applies to every row of the lesson; a row whose library has
    a snapshot that lacks it is exit 2 with the nearest IDs of that snapshot, and nothing is written. Without a snapshot for a row's library
    it is kept as that row's `affected_id`, unchecked, with the defaults row.
48. **The key includes whether it was checked** (library folded, `affected_id`, `affected_checked`). If a live proposal has the same library
    and item text but the other checked flag, nothing is stored (exit 1): a checked and an unchecked proposal never merge, and one key may
    not be live twice (L43).
49. **The union.** A matching live proposal is replaced, not edited: the new record's `change` is the old and new changes, each distinct
    one once, joined by `; ` (cut at 1000 with a counted cut); `lesson_ids` the union in number order; `severity` the higher and `priority` the
    more urgent of the two; the new `--verification-*` wins, else the old verification is carried over and a note says so. A decision on the
    replaced proposal counts for nothing, and the answer says so. The same lesson and the same words again store nothing (`unchanged`).
50. **`--replaces`.** It must name a stored proposal that is not already replaced (exit 1) and exists (else exit 2); it can only be used
    where the lesson makes one proposal. If the named proposal has the key, it is the union above; if its key differs, the new proposal lists
    only this lesson. If another live proposal already has the new key, nothing is stored (exit 1).
51. **Severity, priority and the subject.** `propose` has no `--severity`/`--priority`: the proposal takes the lesson's. A lesson with a blank
    subject keys its unchecked proposal on its own lower-case ID, so such lessons never merge. A lesson with no `source_proposals` makes no
    proposal (exit 0, a note). A lesson that a live proposal of another key also lists is told so, with the `--replaces` to use.
52. **A snapshot problem is exit 3 even when the proposal is stored** (the proposal is then unchecked, and the note names the file).
53. **Staleness on a read.** `get` gains `staleness` `fresh`, `stale`, `not-known`, `not-applicable`; stale gives the 4.4/4.6 notes and exit 3.
    An item missing from a snapshot that was cut or had items left out is `not-known`, not gone. `list` adds one note when checked proposals
    have no snapshot (staleness not known, none shown fresh) and a note per stale one; `gaps` adds a row `proposal-stale` for each live stale
    proposal. The MCP tools take no snapshot, so they always say not known.
54. **`propose` without `--data`** reads the shipped examples, writes nothing, and says the IDs are those it would take.

### Stage B, task 11: decisions

55. **Dry run.** `accept` and `reject` without `--data` write nothing, say which ID they would take, and still refuse what they would
    refuse (so `describe` can carry an example that the contract test runs over the shipped examples).
56. **Refusals and exit codes.** `accept` refuses with exit 1 (`rejected`): no verification, a superseded proposal, no `--verification-seen`
    (the refusal lists the observable and expected text, screened, so the person can read what they confirm), two files with one decision ID.
    An unknown proposal ID is exit 2 with the nearest PRP IDs (an ID of another kind is unknown, never substituted); a bad date, a blank
    `--by`, a blank `--reason` are exit 2 `bad-input`. A missing `--reason` or `--by` on the command line is exit 2 (unknown-argument).
57. **`reject` of a superseded proposal** is written (the design lists the refusals of `accept` only) with a note that it counts for nothing.
58. **Text.** `--by` and `--reason` are stored as their one-line reading (no control or format character: L35) cut at 1000; a hidden
    character or a cut is noted, and the answer shows the text screened from what was typed, so a hidden character makes it
    `[withheld: obscured]` in every output. `reason` is null for an accept (an `accept --reason` is not an option), `verification_seen` is
    true for an accept and false for a reject.
59. **What a new decision says about the old ones.** The answer says whether the new decision counts (`data.counts`, the later date or on
    equal dates the higher number) or is outweighed, and names the decision it displaces or is displaced by. `data.state` is the
    proposal's state after the write; the decision's own word is `data.word` (`accepted-stated` or `rejected-stated`).
60. **Exit 3 on a write** follows `analyse`: the folder holds a note, or `--by`/`--reason` was cut. A stale earlier decision is a standing,
    not a folder note, so deciding again after a hand edit of the proposal is exit 0.
61. **MCP.** A test lists the server's tools and holds that they are exactly the five read tools, with no decide, propose, intake or
    analyse tool, no person's name or date argument, and `readOnlyHint` on each.

### Stage B, task 12: the checker

The checker (`learnlib/lint.py`) was written from the design alone and imports the standard library only
(`tests/test_lint_independent.py` holds that by AST). `python3 -m learnlib.lint --data DIR [--catalogue FILE]... [--json]`;
exit 0 clean, 1 a problem, 3 only notes, 2 the folder cannot be read. `check_folder(path, catalogues=()) -> (problems, notes)`,
`derive_states(folder)`, `derive_standings(folder)` and `check_answer(document, folder, catalogues=()) -> problems`.

**Checker: invariants and how each is checked**

| L | How | Where / why |
|---|---|---|
| L01 to L04 | records | id shape `PREFIX-\d{4,}`, equal to the file name, schema of its folder; two files with one id is "duplicate id: ... appears in two files". The id of a cluster is free text (notes 6): only the analysis id is checked; a `cluster_id` other than `<analysis id>-NN` is a note |
| L05, L40 | records | `content_hash` recomputed over the source fields as notes 32 lists them (the design names no field list); a decision's `proposal_sha256` over the proposal's canonical JSON, or over its defined keys only (notes 2); a catalogue's own hashes cannot be recomputed (contract 9), only compared |
| L06 | records | two lessons with one `content_hash` |
| L07 | records | `state`, `trust_status`, `stale` as a key at any depth of any record |
| L08 | answer | a `state` shown beside an id equals `derive_states` |
| L09 | records and answer | stale decision is a note; shown, it needs a note that says "stale" |
| L10 | answer | `accepted-stated`/`rejected-stated` or a decision shown needs "stated" in the notes; bare `accepted`/`rejected` as a state is a problem |
| L11 | records | an `accept` of a proposal whose verification is null; an accept with `verification_seen` false is a note. The refusal itself (exit 1) is a command's: not checkable here |
| L12 | records | `by` non-empty, `date` a real date, reject needs a reason, accept holds null; the arguments being required is a command's |
| L13 | records and answer | no trust field is stored; a trust word shown that is `reviewed` or `tested` is a problem |
| L14 | records | `suggested` is a boolean; true is a note (stages A and B never store it). "Never replaces the deterministic one" is not checkable: no record says which grouping was shown |
| L15, L16 | not checkable | what a command does with input files; no stored record shows it |
| L17 | records | gap notes at most 20, every text at most 1000 characters, one line |
| L18 | records | text is one folded line: control or format characters are L35, other un-folded text (spaces, not NFKC) is a note |
| L19 | answer | a placeholder `[withheld: C]` names a class of 7.3 and the notes say withheld. The screen itself is not checkable from a stored record (it is withheld at display, stored text is clean) |
| L20 | answer | no "Traceback (most recent call last)" in an answer. Standard output as a whole is a harness's |
| L21 | not checkable by one document | needs two runs and a byte comparison; the checker only checks the parts it can see (L22, L36, no float) |
| L22 | records and answer | dates `YYYY-MM-DD` and real; a clock time in an answer is L36 |
| L23 | not checkable | whether `describe` read a folder is a command's behaviour |
| L24, L25 | not checkable | the MCP tool list and the overlay are not in a data folder |
| L26 | records (with a snapshot) | a stale proposal is a note, never a problem; "served, not refused" is a command's |
| L27 | not checkable | an exit code, not in a document |
| L28 | answer | the eight envelope keys and their types, `data` with ok true, `error` with ok false |
| L29 | answer | ok false carries `error.code` among the contract's codes. That an unknown id exits 2 is a command's |
| L30, L38 | answer | `cut: true` needs `data.more` a whole number of at least 1; `more` above 0 or a "cut:" note with `cut: false` is a problem |
| L31 | not checkable by this checker | a source scan of the other modules, which this checker may not read (independence); a test of the library's owner can do it |
| L32 | records | defaults rows of exact wording and equal to the stored severity or priority; gap notes of the wordings of 2.2 and notes 33; expected notes (no plan, no cites, no proposal, unknown kind or library, defaults row for an unknown library) are notes since a cut can drop them; a default that was used but not listed is not checkable (a given `--severity medium` looks the same) |
| L33 | records | every `lesson_ids` entry of a proposal and of an analysis cluster is a stored lesson; cluster count, order, key and one cluster per lesson |
| L34 | records | every decision names a stored proposal |
| L35 | records and answer | no Cc, Cf or Cs character in any stored text or shown text |
| L36 | answer | the machine's own paths (the folder and where it is, the working, home and temporary folders), clock time, user or host name; a path a record's text holds is data (R15) |
| L37 | records | `replaces` names a stored proposal, not itself, no cycle. "Written once" (no edit) is not checkable from one state of a folder |
| L39 | records | as L01 to L04, across all kinds |
| L41 | records | checked needs a catalogue object, `item_sha256`, `target_hash` equal to it, the target library; with a snapshot the item is in it and its hash is the snapshot's |
| L42 | records | unchecked has null `item_sha256` and `target_hash`; a catalogue object then needs a `defaults` or `gap_notes` row that says why |
| L43 | records | an unchecked `affected_id` is the folded lower-case subject of every lesson it lists; each lesson has a row for the library; no two live proposals share (library, affected_id) |
| L44 | answer | a checked proposal shown without a catalogue needs a note "not known" and no `stale: false` |

**Design points the checker met** (the cautious reading is built):

- 5.1 says a superseded proposal "gives its lessons no state": a lesson in only superseded proposals falls through to `analysed` or `open`.
- 5.1 "the later date wins": among decisions that are valid (hash equal); a stale one never wins. A decision that names a superseded proposal has standing `superseded`.
- L41 says `affected_id` is an item of the supplied snapshot; 4.4 says an item gone from a LATER snapshot is stale (a note). Both held: it is a problem when the snapshot is the one the proposal names (equal `content_sha256`), a note when it is another.
- 4.6 says `defaults` and gap-note rows are added to a proposal, but 1.4 gives a proposal no such field. They are accepted as optional lists, in the wordings of 4.6; L42 is met by `catalogue: null` or by such a row.
- 7.1 keeps a tab, L35 forbids it: L35 wins (a tab in a stored text is a problem), as in point 5.
- L03 speaks of a cluster's id; 1.3 gives the record the `ANC` id and a cluster a free `cluster_id`.
- 3.4 orders clusters "by key alphabetically"; a root-cause key is compared as the triple (kind, library, subject). `root_cause_text` has a meaning for root-cause only (3.1).
- 11.1 says L01 to L40; the table of invariants goes to L44. All 44 are listed above.
- The design says an unknown `phase` is "read as other"; a stored phase that is not a known one is a note.
- 4.2 says `change` comes from the source row; a proposal whose `change` is none of its lessons' rows for the library is a note (a replacement may be edited).
- 2.2 "stale plan" note: never checkable (no plan to compare with).

### Stage B, task 13: every write is checked; the reconciliation

The library, the checker, the example folder and the design were set side by side. Each disagreement was judged from the design
text (docs/decisions.md overrides it), the wrong side was fixed with a test first, and the design was amended where it was silent or
contradicted itself. The ruling is in docs/decisions.md; the tests of the rulings are `tests/test_rulings.py`. Who was wrong:

| # | Disagreement | Who was wrong | Ruling |
|---|---|---|---|
| R1 | `content_hash`: the design names no field list | the design | the 13 source fields are listed in 2.3 (notes 32 was right; the checker already read it so); the shipped example hashes were wrong (hand-made) |
| R2 | a lesson only in superseded proposals | neither (they agreed); the design was silent | falls to `analysed` or `open` (5.1) |
| R3 | L41 against 4.4: an item missing from a snapshot | the design was ambiguous | a problem when the snapshot is the one the proposal names (same `content_sha256`), a note (stale) when it is a later one |
| R4 | the rows of 4.6 (gap notes, `defaults`) against 1.4 | the library (it kept them in the answer only; notes 45) | stored on the proposal as `gap_notes` and `defaults` lists, shown by `get` in a `gaps` section; an absent key reads as empty with no note |
| R5 | 7.1 keeps a tab, L35 forbids a control character | the design | a tab is white space folded to one space; a stored tab is a problem |
| R6 | L03 speaks of a cluster's id, 1.3 gives the record the `ANC` id | the design | the analysis has the `ANC` ID; a cluster's `cluster_id` is `<ID>-NN`, a label (a free one is a note) |
| R7 | 11.1 says L01 to L40, the list runs to L44 | the design | L01 to L44 |
| R8 | an unknown stored phase | neither: the library stores `other` for an unknown phase, so only a hand edit holds one | the checker's note stays |
| R9 | `root_cause_text` | the design was silent | for root-cause the `kind` of the key as grouped (`other` for an unknown kind), empty for the other two groupings |
| R10 | a replacement's `change` text (the checker noted any change not a row's) | the checker | the changes of the rows joined by `; ` are the text of a proposal that unites lessons (4.2); anything else stays a note |
| R11 | `--item` without a snapshot: the key is the person's item, the checker wanted the subject (L43) | the checker | the person's `--item` is kept as written with the `defaults` row (design 4.6 says "kept") |
| R12 | a lesson with no subject keys on its own lower-case ID (notes 51), the checker wanted the empty subject | the checker | such lessons never merge |
| R13 | tokens: `HUNT`, `Hunt ` against the library list | the checker (it compared as written; the library compares by the one-line reading, case folded) | a library, kind, phase or subject is matched by its case-folded one-line reading (7.1) |
| R14 | the proposal's unchecked `defaults` wordings: `library: unknown-library (default)` was refused by the checker | the checker | allowed |
| R15 | L36: the checker flagged any path-looking text (`/etc/hosts` in an author's words) | the checker | L36 is about the machine: the data folder and where it is, the working, home and temporary folders, host and user; a path a record holds is data |
| R16 | L10: the checker read the states an error lists (`--state accepted` names `accepted-stated`) as a decision shown | the checker | only an answer's `data` shows a decision |
| R17 | L30, L38: `cut: true` with `data.more` 0; a `cut:` note with `cut: false` | the library | a `cut:` note makes the answer a cut and `data.more` counts each such note (a cut text or list inside a record is one); `decide` and `analyse` carry `more` |
| R18 | L10: `list` and a lesson's `get` showed a stated word with no stated note | the library | the note is added whenever a stated word is shown |
| R19 | L08: `accept`/`reject` answers had `data.state` (the proposal's) beside the decision's `id` | the library | renamed `proposal_state` |
| R20 | L19: a refusal or a withheld file name said nothing of the withheld text; a `gaps` title was withheld unsaid | the library | the failure answer carries notes; the file name and the shown titles are noted |
| R21 | L19: a record's text `[withheld: wipe]` was shown as written | the library | a text that imitates the placeholder is withheld as `obscured` (the old test that called it "a space" is changed) |

Other points:

62. **Every write is checked before it is kept.** `write.guard` runs the independent checker over the folder as it would be
    with the new records in it (`lint.check_folder(folder, extra=...)`, the records not yet written) and refuses (exit 1 `rejected`,
    `error.problems` the checker's lines, nothing written) when the result holds a hard problem that the folder did not already have. A folder that
    was already damaged is not made to refuse every later write: only what the write would add is its fault. Intake and propose
    check all the records of a call together, before the first is written.
63. **`learn check [--data DIR] [--catalogue FILE]... [--json]`** runs the checker: exit 0 clean, 3 only notes, 1 a problem (the
    problems are `error.problems`), 2 the folder cannot be read. It also reads the overlay's snapshots (task 14).
64. **The shipped examples are made by running the library** (`tests/make_examples.py`; `--ship` replaces the folder; a test makes
    it again and compares the bytes). They lint clean with no note. A stale decision, a lesson that is `open` and a decision
    whose proposal was edited need a hand edit or another intake, so they are test fixtures (`tests/support.stale_examples`), not
    shipped. The sequence is documented in the module.
65. **Every `--json` answer in the tests is passed through `lint.check_answer`** over the folder it was made from
    (`tests/support.run_json`), so a disagreement is a test failure wherever it shows. The scenarios do the same for each step.
66. **Scenarios** (`learnlib/scenarios.py`, `learnlib/data/scenarios/`): eight invented runs, each with the exit of every step and the
    states and standings it must end in, then 12 or more of the 16 breaks of the stored folder, which the checker must refuse.
    One break (a proposal edited after its decision) is a note, not a problem: the design says a stale decision counts for nothing and
    is reported, not that the folder is wrong. A date that is not a date and a decision word that is not one are reported under `SCHEMA`.
67. **The fuzz** (`tests/randomimprovement.py`, `tests/test_fuzz.py`) drives hostile improvement files and snapshots through intake,
    analyse, propose, accept and reject in a temporary folder: no traceback, no exit 1 for honest or odd input, the folder always
    checks, every answer passes the checker, and the files given in the reverse order store the same lessons and analysis bytes.
    It found R15 to R21 and the L43 key of a blank subject.
68. **The overlay** is task 14 (docs/context.md). `describe` does not read it (L23); every other command and the MCP server do; an
    answer that read it is `private: true`.

## Phase: points settled while building

Date: 2026-12-08. Every place where part 17 of the family contract (`docs/contract-17.md`) or the phase spec (`docs/phase-spec.md`)
was silent, awkward or in the way of this module, and what was done. Said bluntly: some of these are faults of the contract, not of
LEARN, and the fix is HUB's.

**Where the contract is awkward for LEARN (the fix is HUB's)**

P1. **A ledger row cannot be cited.** Part 17 gives a record that has no `id` no IDs (17.4, and `_held_ids` in the checker). An
    `eval-ledger/1` has `[[row]]` entries and no top-level `id`, so an item can neither rest on a ledger row nor name one as the
    cause of a change. LEARN's leads therefore rest on what the ledger's rows point at that a DOCUMENT holds: the plan item the row
    names, and the guide row it is. Handed only a ledger, a lead rests on nothing (and `item rests on an input that is not handed in`
    is a note only where the earlier document is missing). The fix is a line in 17.4: the `row` IDs of an `eval-ledger/1` are the
    IDs it holds.
P2. **Consequence: changes need a document.** The only cause that can justify adding or changing an applied item is an
    `upstream-item` that a handed-in document holds (17.5; a lesson never changes an item by itself). So in a second cycle a NEW
    lead, step, or a changed step is made only where the plan document (or the guide) that holds the item was handed in. Where it
    was not, the item is not touched and a gap `GAP-kept-...` (for the hub) says what to hand in. A ledger-only second cycle can
    therefore not add or change anything; it can still retire (P3). A lead that comes from a lesson or an issue alone has no
    document that holds it, so in a later cycle it cannot be added either: it is shown in the first cycle and a gap in the next.
    The alternative (a `proposed` item with a `lesson` cause) was tried on paper and rejected: it turns the whole of section 3
    into rows "to take or leave".
P3. **Retiring "with the ledger as the cause".** 17.5 allows `upstream-item` for a retirement "because its input no longer holds it".
    LEARN names the NEW ledger as the input and, as the ID, something the lead rested on (the plan item, else a guide row, else an
    issue). That passes both checkers (the ledger is not a document, so it "no longer holds" anything) but it is the nearest legal
    shape, not the true one. A lead that rested on nothing cannot be retired by any input: a gap says so, and a person's decision
    can still retire it.
P4. **HUB's registry lists no `eval-ledger/1` and no `improvement/1`** (EVAL has `schemas = []`), so HUB's reader sets a ledger
    aside as "a schema the registry does not list". The spine's registry is HUB's data plus four additions made in code in
    `learnlib/spine/__init__.py` (the two schemas; the item kinds `lead` and `look`). Without them nothing here reads a ledger. A
    test holds the registry data byte-equal to HUB's and the additions to those four. HUB's own in-process check
    (`phasedoc.check`) reads the registry at its default, so the tests set that default to LEARN's for their duration. The shape
    of a `proposal` ID is HUB's `PRP-nnnn`, which is also the shape of LEARN's stored proposals (`learn-proposal/1`): two
    namespaces with one shape.
P5. **Two defects of HUB's code, found by the fuzz.** (a) A JSON record that holds a lone surrogate (`"\ud800"`) reaches `canonical`
    in `inputs.read_file` and raises `UnicodeEncodeError`, which `read_file` does not catch; the independent checker hashes the same
    file without trouble, so the two readers disagree about whether it is an input. LEARN reads each input on its own
    (`phasecmd.read_all`) and sets such a file aside as unreadable (exit 3). (b) `phasedoc.check` given inputs then raises; the
    fuzz skips that one check for a set that holds such a file and says so.
P6. **The independent checker reads a proposal's line, carried text and all.** A proposed item printed beside `done`, `applied`,
    `adopted` or `accepted` is "proposed but its line reads as applied", even in carried text. An issue that says "it was done late"
    would make the document fail. LEARN breaks those four words with a dot inside a proposal's text (`d·one`) and says so in an
    assumption (`ASM-dot`); the step that shows the issue as written keeps the words. Likewise a run of hex digits in carried text
    (a hash, or what looks like one) is shown as `[hash]`, because a hash may be printed only in sections 8 and 9.
P7. **The checker removes every string of a carried row from the text before looking for paths.** A row's `kind` (`look`) and
    `state` (`current`) go too, so a key written `look/plans/PLN-0004` left `/plans/PLN-0004`, which reads as a path. Keys are
    written with spaces for that reason, never a slash.
P8. **Two screens.** The kit fails any note, including "more than two screens". A real run is longer: the shipped examples are 125
    and 138 lines of text, four screens for sections 1 to 5. The kit and the small tests use a two-item case that fits. LEARN makes
    the length a note (as the contract does), not a failure.
P9. **`--for` makes a view, not a case document.** Narrowed, a document no longer holds the items of its `revised_from`, so the
    checker with inputs would call that items dropped. `--for` is therefore only printed (`--out` with it is exit 2), keeps
    `revised_from` and the changes and proposals of the items it keeps, and is judged alone.

**Where the phase spec was silent (LEARN's reading)**

P10. **Which rows need a look.** Scores that need none: `done`, `met`, `not-applicable`, `no-target`. Everything else is a lead:
    `done-differently`, `partly`, `not-done`, `unknown`, `not-met`, `partly-met`, `no-value`. A `done` item with a measure `not-met`
    is therefore a lead; an item with no row at all is not.
P11. **Measure rows and objective rows** carry the library and item of their own row; the spec does not say how a measure is tied to
    its item. LEARN takes the row's `library` and `item` (assumption `ASM-measures`). An objective row is told by its `read`;
    `unplanned` is read and set aside; a row another row names in `replaces` is dropped.
P12. **"Unknown with nothing behind it"** is a row scored `unknown` for an item with no issue and no outcome handed in; the
    scorer's reason is not counted (it is boilerplate for `unknown`). One lead, addressed to `eval`, lists them. An unknown row with
    an issue behind it is a lead of its own.
P13. **One lead is not one item of the document.** The lead says where to look; the steps are items of kind `look` under it
    (`rests_on` the plan, the guide row or the issue each shows), and so are the proposals. "One lead per item" holds; a document of
    seven leads has 17 steps. They are grouped under a heading for the library they are addressed to, not under the lead's ID: the
    renderer starts a new table at every change of kind, and grouping under the lead printed three tables for each lead.
P14. **The key of an item is its `detail`:** `addressed_to:<token> <kind> <library> <item> <step>`. A detail may hold no outcome
    word, so an ID that holds one (an item called `done`), looks like a hash, a clock time or a path is not carried: the row is left
    out and a gap says so. A step is the same while its key is, so a changed step is a `changed` row.
P15. **Issues.** An issue about an item scored done or met makes no lead (it is read, `nothing-to-change`). An issue with no item
    makes one lead for the module in its `phase` and the gap "a lead that names no library item". Kinds `wrong` and `other` support
    no proposal (the spec names four kinds); `missing`, `unclear`, `blocked` and `slow` each propose one thing, with the issue's own
    words carried. A row with a reason but no issue proposes nothing, and is still the gap `not done, and nothing was noted about why`
    unless a reason was given.
P16. **Lessons.** An `improvement/1` file is one lead (keyed on its `id`), two steps, one proposal for each `proposal` row it
    holds, addressed to that row's library. The item it concerns is named by the 4.6 rule against a snapshot of the library handed
    in; none handed in is a gap for a person. A lesson whose library is not a module of the registry is a gap, never a guess.
P17. **An outcome handed to LEARN** is `unused` with `fault: false` (the checker requires that, 17.8) and also read: its own
    account is a step under the lead for its item. An outcome alone, with no ledger row and no issue, makes no lead.
P18. **A person's decision about a LEARN item** is read as 17.4 says (accept makes a proposal `current`, reject retires it, a model's
    counts for nothing, a changed item is `stale`). A `phase-proposal/1` is set aside: LEARN makes no item from a line of text.
P19. **A text that is cut** (the step's label and text together are more than 400 characters) is an `unused` row with `fault: true`,
    so exit 3, as 17.2 says. The first build cut silently, and a second call then saw every such step as changed.
P20. **Not guarded:** an item whose ID is the name of the machine or the account the checker runs on would be a problem to the
    checker. Guarding it needs the environment, which a module must not read (17.1). It is a problem only for an ID that is that name.
P21. **Alias.** A ledger row naming `hublib` is addressed to `hub`: the token of the registry, never an alias.
P22. **Version.** `__version__` stays 0.1.0: the shipped examples and a test fixture hold it.
P23. **Existing tests changed.** The pinned lists of the tools of the MCP server (in `test_mcp`, `test_cli_read` and `test_decide`) now
    hold `learn_phase`; no test of the 481 was deleted or loosened, and no other line of them changed.
P24. **`learn outcome new` and `learn issue new`** are not in `describe`'s `commands` (the contract test pins that list and each
    entry's example must emit its schema); `describe` names them under `phase.forms`. They print the spine's blank forms, which pass
    HUB's record check.
P25. **MCP.** `learn_phase` takes `documents` (objects), `case`, `made_at`, `for`, writes each object to a folder of its own, reads
    it as a file, answers the data of the document as `structuredContent` and the text of the document as `content`, and removes the
    folder by its exact path.

**The example documents** (`learnlib/data/phase-examples/documents/`): cycle 1 is 125 lines (28 items: 7 leads, 17 steps, 4
proposals; 3 gaps; 4 proposals waiting); cycle 2 is 138 lines (28 items, 17 of them byte-for-byte as before, 11 retired with the new
ledger as the cause, none changed; 2 proposals still waiting). The retired leads are the two items now scored done.

## Following revision 2

Date: 2026-12-08. LEARN now follows part 17, revision 2 (`docs/contract-17.md`, "part 17, revision 2"; HUB's amendments A1 to A12).
The spine is HUB's three files again, unchanged (and the small parts under them and the registry data); `describe --json` says
`part17_revision: 2`. Points P1, P2, P3, P4, P6, P7, P8, P9, P13 and P14 above describe the awkwardness that revision 2 removed;
they are left as they were written, as the record of what was worked around.

**What changed**

R1. **The registry.** HUB's registry lists `lead`, `look`, `proposal`, `improvement/1` and EVAL's `eval-ledger/1`. The `EXTRA_*`
    patch in `learnlib/spine/__init__.py` is gone, and no test patches a global default; `phasecmd` hands `registry=` to the reader
    and the tests hand it to `phasedoc.check`. A test holds LEARN's `describe` phase block to HUB's registry entry for `learn`.
R2. **No wording workaround.** The `d·one` dots, `ASM-dot` and the `[hash]` mask of carried text are gone: a carried row is
    exempt from the hash rule and no checker reads the words of a text. A proposal whose text holds done, applied, adopted and
    accepted passes both checkers unchanged (a test for each). `ledgers.carriable` no longer refuses an ID that holds an outcome word
    (the contract no longer has the list); it still refuses what a checker takes for a hash, a time or a path.
R3. **Steps under their lead.** A `look`'s `group` is its lead's ID, and so is a proposal's where it is addressed to the same
    library; a proposal for another library is grouped under the heading `for <library>`. A lead's `group` is that heading. The
    items are written in the order lead, steps, proposals for one item.
R4. **`shown`, not `detail`.** `For`, `Score`, `Reason` and `Issues` are `shown` rows; the lead's and the step's sentence lost the
    score and the count it used to repeat. `detail` (`addressed_to:... key`) is data only and is never printed.
R5. **Causes and what a lead rests on.** A lead rests on the plan item (where handed in), the ledger rows of its item (a ledger's
    `row` IDs are citable, A4) and its issues. Causes: `ledger-row` (the row), `issue` (the record's hash; an issue has no `id`),
    `outcome`, `record` (a lesson, by its `id`). Retiring cites a ledger row. A lead is added or changed in a cycle handed only a ledger
    and issues; `GAP-kept-...` is left for the case where nothing at all can be cited. The test that said such a lead could not be
    added now says it is, with the ledger row as the cause.
R6. **Views.** `--for` prints `view_of`, `view_for`; `--out` with it is still exit 2; a view handed in is named by `view_of` in
    `built_from` and is not the earlier document. `phase.view` lists every token of the registry.
R7. **EVAL's real ledger** (read from `evallib ledger new` and the examples EVAL ships, nothing else). What it writes and the old
    reader did not take: `kind` (`row`, `measure-row`); `key` and `replaces` (a correction repeats the `row` ID with a new `key`, and
    `replaces` is the `key` of the row it replaces; a row with no `key` is called by its `row`, so the old reader would have dropped the
    correction as a repeated ID); `unplanned` rows with an empty `item` (counted, no lead: `ASM-unplanned`); objectives written under
    their own list `[[objective]]`, not under `[[row]]`; measure rows scored `unknown`; blank scores in a form not yet filled (not
    scored: counted and a gap). Keys the reader does not know are kept and named in `ASM-ledger-keys`. `tests/test_phase_eval.py` feeds
    every example ledger of EVAL, with its own folder's guide and plan documents, and holds: no traceback, both checkers pass, one lead for
    each item not scored done or met and none for an item scored done. On the examples as they were read: 5 ledgers, 3 read, 2 skipped (both
    are blank forms, nothing scored: a printed SKIP, counted).

**What is still awkward**

W1. **An objective cannot be cited.** The checkers hold a ledger's citable IDs to its list `row` (A4); EVAL writes objectives under
    `[[objective]]`. An objective's lead is made, but it rests on no ledger row and cites none: in a later cycle, with no plan, issue or
    outcome behind it, it is the gap `GAP-kept-...`. The fix is a line in 17.5: the `row` IDs of every list of an `eval-ledger/1`.
W2. **"One lead per item" and the joined lead.** The rows left unknown with nothing behind them are still ONE lead (existing tests
    and the examples hold that). The cross test therefore counts an item as led once if its own lead exists or the joined lead rests
    on one of its rows.
W3. **A score that needs no look** is `done`, `met`, `not-applicable`, `no-target` (P10). A reader of the brief may want a lead for a
    `not-applicable`; none is made.
W4. **A lead is a heading row with steps under it, all in one table.** The renderer puts a lead and its steps (and proposals) in one
    table with the columns Kind, State, Why, For, Score, Issues, Reason: wide, and a row that holds a handed-in sentence is over 120
    characters, which the screen count wraps. 26 of the 76 lines of sections 1 to 5 of the first example are that long.
W5. **Two screens still not met.** The examples are 116 and 129 lines of text (from 125 and 138); sections 1 to 5 take 103 and 99
    screen lines (they took 125 and 125): three screens, from four. There is no legend, because LEARN has no item kind for one in the
    registry (`word` is EVAL's), so none is made. What would shorten them: section 2 repeats every gap and every proposal that
    sections 5 and 6 hold again (12 lines); the step "as planned" repeats a plan item's sentence (7 lines); a step for each ledger row
    and each issue could be one step per item; the wrapped lines could be cut at 120 characters (the cut text is then `unused` with a
    fault, exit 3, which is worse). None of these is the contract's to remove without losing what a reader needs.
W6. **The kit and the view.** `phase.view.values` lists the whole registry, so the kit makes a view for each of the eighteen tokens
    (about ten seconds, and every one is a document the independent checker reads). A shorter list would be a smaller promise.
W7. **Existing tests changed.** No test was deleted or loosened. Tests that asserted the workaround or the old shape were turned
    to assert the new one: the dot (`Masks`) now asserts the words are shown as written; `test_without_the_plan_...` now asserts the
    lead is added with a ledger row as its cause; the `group`, `describe` keys, `upstream-item` cause and "scored ..." text
    assertions look at the new places (group is the lead's ID; `view`; `ledger-row`; `shown`). `registry_file` in `tests/support.py` is
    HUB's data as vendored.

**The example documents** (regenerated by `python3 -m tests.make_phase_examples --ship`, compared byte for byte): cycle 1 is 116
lines (before 125; 28 items: 7 leads, 17 steps, 4 proposals; 3 gaps; 4 proposals waiting); cycle 2 is 129 lines (before 138; 11 items
retired with a ledger row as the cause, none changed; 2 proposals still waiting). Both pass HUB's independent checker alone and with
the inputs, with `--registry`, and the whole kit (the three new rules included).

## Following revision 3

Date: 2026-12-08. LEARN now follows part 17, revision 3 (`docs/contract-17.md`, "part 17, revision 3"; HUB's changes C1 to C16). The
spine (`phasedoc.py`, `records.py`, `inputs.py`, and `registry.py` with the registry file) and the contract are HUB's again, unchanged
(`tests/test_spine.py` holds them equal); `describe --json` says `part17_revision: 3`. `learnlib/lint.py` is not touched.

**What changed**

V1. **What was handed in goes beside the lead (C1).** `shown` was where the score, the reason, the issue count and the "as planned"
    step lived; a new issue changed the lead's count and its `rests_on`, so the lead changed every cycle. Now a lead's `shown` is
    `For` only, and its `beside` rows are `Planned` (once), `Scored` and `Reason` (the scorer's, each cited by its ledger row),
    `Issue` (each, in time order), `Outcome` (the newest) and, for a lesson, `Lesson` and `Says`. Each is carried text with the hash
    of its input and the record's own ID where it has one. A lead no longer rests on its issues (a proposal does), and its text holds
    no count (except the joined lead of the rows left unknown, whose text says how many). So a lead is the same item, hash and all,
    while the same thing is open, whatever issue is logged: a test logs three issues in cycle 2 and holds every lead's item equal
    but for `beside`. Handing in an outcome changes `beside` and nothing else (the kit's `beside-does-not-edit-an-item`); an outcome a
    `beside` row names is not `unused`, an older one and one for an item with no lead are (not a fault).
V2. **Objectives (C2).** The registry lists `objective` as citable beside `row`; a ledger is cited as `<row>#<key>` where a row has a
    key (`Row.cite`). An objective scored not-met or partly-met has a lead of its own that rests on its row, and a ledger that holds
    only `[[objective]]` rows is read (`row` and `objective` are each optional in EVAL's ledger).
V3. **`also` (C3).** A lead's `changes` row has the ledger row as `cause` and the issue and the outcome as `also`.
V4. **Legend.** Four `word` items with `legend: true` (what a lead, a look and a proposal are; a proposal changes nothing until a
    person takes it in the other module; nothing here says why), not counted in the two screens, kept in a view.
V5. **`concerns` and `under` (C12, C13).** A lead, and its proposals, carry forward the `concerns` of the plan item the lead is
    about, and what that item sits `under` as `plans:<id>` references, so the receiving module can match them. Nothing is read from
    `detail`.
V6. **A superseding plan (C8).** The newest plan document that `supersedes` another and lists an item in `not_carried` makes a lead
    about that item carry `Planned` (the row's text) and `Not carried` (the reason, and `by`) beside it, and propose nothing.
V7. **Shorter.** Section 5 lists only gaps not for a person (HUB's renderer); a look is only what LEARN itself names (the plan item's
    own `rests_on`, the item a lesson concerns), so the item as planned, each row, each issue and the outcome are carried once, beside
    the lead. A proposal no longer says `in <library>` (the `For` column does). Two assumptions are one line each.
V8. **`phase.view`** keeps the full list of readers (every token of the registry); the kit now tries the first and the last.

**Lines** (sections 1 to 5, a screen is 40 lines of 120 characters, the legend not counted): before 103 and 99 (three screens);
now 77 and 73 (two). Whole files: 116 and 129 lines before, 115 and 121 now. Cycle 2: 15 items, all 15 with the same hash as in
cycle 1, 6 byte for byte the same (the four legend items, one lead, one proposal); the others differ only in the hash of the new
ledger they cite (`beside` and `rests_on` `input`), and 4 are retired (2 leads, 2 proposals) with a ledger row as the cause.

**What is still awkward**

X1. **Two screens depends on the ledger.** The ten-item example fits (77 lines) because most of its leads have one issue at most. A
    lead with three issues and a measure is one beside line of 300 characters, three lines; and every proposal is printed twice (section 2
    and its lead's table), two lines each when the issue it carries is longer than 60 characters. A proposal that says only what to
    change, and not the issue's words, would be short; the issue's words are the evidence the proposal rests on.
X2. **"Byte for byte" is not the whole of beside.** A beside row names its input by hash, so a new ledger changes the `input` of every
    `Scored` row though nothing said changed. The contract keeps `beside` out of the hash for this reason; "the same item" is its hash.
X3. **A lead that rests on nothing but issues** (no plan handed in, no ledger row) still rests on its issues, so a new issue moves it;
    the issues that name no item make a lead that rests on nothing. Said here; no checker asks for more.
X4. **`Scored` for a measure or an objective** is `<word> (<row>)`, because a beside line prints only label and text and two `Scored` rows
    would otherwise not be told apart. The row ID is carried text, not a LEARN sentence.
X5. **Existing tests changed, none loosened.** Those that asserted steps under a lead (as planned, row, issue, outcome) now assert
    the same things in `beside`; the count of items in the second example, the `citable` flag of an objective (now true), the proposal
    wording (no `in <library>`) and the `part17_revision` follow the contract. `tests/test_phase_r3.py` is new.

## Following revision 4

Date: 2026-12-08. LEARN now follows part 17, revision 4 (`docs/contract-17.md`, "part 17, revision 4"; HUB's changes D1 to D13). The
spine (`phasedoc.py`, `records.py`, `inputs.py`, `canon.py`, `text.py`, `danger.py`, `registry.py` and the registry file) and the contract
are HUB's again, unchanged (every import was already relative; `tests/test_spine.py` holds them equal); `describe --json` says
`part17_revision: 4`. `learnlib/lint.py` is not touched.

**What changed**

W1. **`for` (D7).** Every lead, look and proposal carries the item key `for`, the token of the module it is addressed to; it is in the
    item's hash (so every item of the examples has a new hash once, and an item of a revision 3 document of LEARN is "changed" the first
    time). The shown label `For` is gone: a lead has no `shown` at all. `--for TOKEN` narrows by `for`. `detail` still holds
    `addressed_to:<token>` and the key that makes two items the same across cycles; it is data and is never printed.
W2. **Narrow tables (D11).** With `For` gone no `shown` column is left; a look's reason is the `Why` on the line under the table, and the
    `beside` rows follow it. Nothing was added that could make a fifth column.
W3. **An outcome and the lead (D5).** An outcome never changes the item it names, but may cause a change to another. A new outcome that
    says `done`, handed in with no ledger that scores that item, is written beside the item's lead (`Outcome`) and a `proposed` row
    `RET-<lead ID>` (change `retired`, cause kind `outcome`) suggests retiring the lead. The lead is NOT retired on an outcome alone.
    Assumptions: EVAL's ledger is the accountable record of what was done, so only the next ledger that scores the item (or a person's
    `phase-decision/1` naming the row in `about.proposal`) retires it; `done-differently`, `partly`, `not-done` and `not-applicable` suggest
    nothing; the newest outcome of an item counts. A ledger that scores the item retires the lead as before and the row goes.
W4. **`lane` (D6).** A plan step listed under the lane `Already done by record` needs no lead where a ledger row says not-done and no issue
    was logged for it: a gap `GAP-lane-<library>-<item>` (for a person) says the ledger and the plan's record disagree. A lead that
    already exists is kept as it was, and its `beside` shows the lane (`Lane`) and the scores. LEARN sets no lane of its own.
W5. **`concerns` (D12).** What a lead carries forward is one token each: a subject word of letters, digits and hyphens, or `<token>:<id>`
    split at the FIRST colon (the ID may hold colons). An entry that is neither is left out rather than make the document fail its check.
W6. **Examples.** Regenerated by `python3 -m tests.make_phase_examples --ship` (a test compares them byte for byte). Cycle 1 is 115
    lines and cycle 2 is 121; sections 1 to 5 are 77 and 73 lines, two screens each; all 15 items of cycle 2 have the hash they had in
    cycle 1 (retired ones included). Both documents, alone and with their inputs (`--registry`), pass HUB's independent checker, and the kit.
W7. **Existing tests changed, none loosened.** The assertions that a lead's `shown` was `For`, and that `part17_revision` was 3, now assert
    `for` and 4. `tests/test_phase_r4.py` is new. The cross test against EVAL's shipped ledgers stays; a ledger that does not parse is a
    counted skip with its reason printed.

**What is still awkward**

Y1. **A proposal is still printed in its lead's table.** `phasedoc.render` prints every item as a row of section 3, and a proposal is an
    item (it is what a person accepts), so it is in "Needs a person" (section 2), under "Proposed, not applied" (section 6) and as an
    arrow row under its lead. A line `Proposals: PRP-0001, PRP-0003` under the lead would only add a line, since the row is there and
    the renderer cannot print an item by its ID alone; so the proposals stay directly under their lead, with no `For` column left, and
    nothing was added. A renderer that listed a `proposed` item by ID only in section 3 would remove the repeat.
Y2. **The retire suggestion is a row to a lead, not an item.** It has no item of its own (a change to an existing item has an ID no item
    has, 17.5), so it is read in sections 2 and 6 only.

## Following revision 5

Date: 2026-12-08. LEARN now follows part 17, revision 5, patch 1 (`docs/contract-17.md`, HUB's E1 to E10 and 5.1). The spine
(`phasedoc.py`, `records.py`, `inputs.py`, `registry.py`, `canon.py`, `text.py`, `danger.py` and the registry file) and the contract are HUB's
again, unchanged (every import was already relative; `tests/test_spine.py` holds them equal). `describe --json` says `part17_revision: 5`,
`part17_patch: 1` and `phase.kinds` as `{kind, acts}` for `lead`, `look` and `proposal`, all false, as HUB's registry has them (a test holds
the two equal). `learnlib/lint.py` is not touched. `docs/phase-document.md` is new: the hand-off for whoever reads a LEARN document.

**What changed**

Z1. **The hash is the item's (E3).** `item_sha256` of a ledger row is compared with the plan item's own hash and, where the row has it,
    `row_sha256` with the guide's row. Where `item_sha256` is neither the plan item's hash nor present but equals the guide row's hash, the ledger
    is an older one: it is read without a gap and ONE assumption (`ASM-older-ledger`) says how many rows are of that shape. Only a hash that
    matches neither is the gap `reads differently now from the item that was scored`; a guide row that reads differently from its `row_sha256` is
    `GAP-guide-changed`. Without the guide handed in an older ledger cannot be told from a changed item, so it is the gap (the guide's own gap
    already says it is missing). The three false `GAP-changed-*` rows of the walk are gone.
Z2. **Only work gets a lead (E2).** A ledger row of kind `row` whose item has `acts: false` in the registry (a limit, a goal, an effect), or
    that a document of its library handed in does not hold as work, gets no lead and is not a row left unknown; one assumption
    (`ASM-not-work`) counts the rows not scored done or met that were set aside. Where no document of the library was handed in, the shape
    of the ID decides (`E-01` is an effect: set aside; `T-01` is a task: work) and a shape that fits no kind is taken as work, not guessed
    away. A measure row and an objective row are read whatever the kind of the item they name, and an issue logged against such an item still makes
    its lead. "Rows left unknown" names every item by its ID, one `beside` row each: the cap of eight is gone, because a count would drop
    content. The gap `GAP-rows-unknown` carries the same IDs as `items`.
Z3. **One gap, many items (E5).** Gaps with the same wording about different items are ONE gap with `items`: `GAP-why-not-done` (`not done, and
    nothing was noted about why`), `GAP-why-no-value` (the measures nobody measured), `GAP-changed`, `GAP-guide-changed`. One item alone is
    the gap it always was (`GAP-why-plans-PLN-0006`, with the item in its text). "Needs a person" shows the gap once, `<text>: M-01, M-02`.
Z4. **The hand-off (E1).** A proposal stays `proposed` with `for` = the module it is for; the receiving module reads it in that state. It has two
    `shown` rows, `Change` (`add-prerequisite`, `plan-first`, `reword`, `look-at-timing`, `other`) and `About` (the item in the receiver's
    document); its text is the free text. A person's decision about it is shown beside it (`Decided`: `accept, person:owner, 2026-12-21`) and
    its `read` effect is `nothing-to-change`: LEARN applies nothing, the module the lesson is for does. A model's or a persona's decision counts
    for nothing, as before; a decision with another hash is `stale`.
Z5. **Layout 4.1.** There was no workaround in the code to remove: a proposal's `group` was always its lead, and the spine now prints it once.
    The document looks like this. Section 2 lists each proposal once (`proposal | PRP-0001 | Take or leave: ...`). Section 3 has, for each
    module a lead is addressed to, a table of its leads (and looks, with their `Kind` and `Concerns`) with NO row for a proposal; the line
    under that table is `LED-0003: Planned: ...; Scored: ...; Issue: ...; Proposals: PRP-0001`, so each table's lines follow that table. A
    proposal is a row again only in section 6, under "Proposed, not applied". The `Change` and `About` rows are in the data block: a proposed
    child has no cells of its own in the text.
Z6. **Help and catalogues (E8).** `learn phase --help` prints usage and exits 0 (it did); a catalogue snapshot handed in as an input is a row of
    `built_from`, no fault, the same exit; a snapshot with no `content_sha256` is set aside with `fault: false` rather than refused (the
    strict reading of `learn propose --catalogue` is unchanged).
Z7. **The rule `none-for-this-module` is not LEARN's to keep.** Both checkers accept that row only from a module other than LEARN. A document of LEARN
    handed in beside the one LEARN revises is `unused` (`an earlier document of this module`, `fault: false`), which is how LEARN says it
    holds nothing it reads; no `read` row is written for it, because both checkers reject one.

**Numbers.** The shipped examples, made again (`python3 -m tests.make_phase_examples --ship`): 115 and 121 lines before, 111 and 119 now;
rows under "Needs a person": 7 and 5 before, 7 and 5 now (the example has one step with nothing noted about it, so the pooling does not show in it;
it is shown in `tests/test_phase_r5.py`). All 15 items of cycle 2 have the hash they had in cycle 1. The walk of `tests/loop/run_loop.py`
(HUB, read only, five real libraries): LEARN cycle 1, 147 lines before and 136 now, "Needs a person" 15 rows before and 5 now; "rows left
unknown" 18 before, 7 now (`STEP-0003`, `T-01` to `T-06`); 21 of the 22 items of cycle 2 have their cycle-1 hash. The committed
walk of HUB (EVAL's old ledger, `item_sha256` the guide row's hash, 13 rows) read by LEARN now: no `GAP-changed-*`, `ASM-older-ledger`,
`ASM-not-work` (11 rows: four limits, three effects, four legend words), "rows left unknown" 7, "Needs a person" 5.

**Tests.** `tests/test_phase_r5.py` is new (25 tests: the hash, only work, one gap, the hand-off, the decision, help and catalogues, the kit).
Existing tests changed because a ruling changed, none loosened: the three that said `part17_revision` was 4 say 5 (and 1); the keys of `describe`
gain `kinds`; the test that said no item has a `shown` row says only a proposal has two, `Change` and `About`; the test that a person's accept
makes a proposal `current` now says it stays `proposed`, shows `Decided` and applies nothing. The cross test over EVAL's shipped ledgers stays and
passes with EVAL's present examples (the old and the new ledger shape are both read in `test_phase_r5.py`).

**What is still awkward**

A1. **HUB's kit cannot be passed whole by a module that writes lessons.** The rules `a-lesson-for-this-module-is-proposed-and-a-persons-accept-applies-it`
    and `a-models-decision-about-a-lesson-counts-for-nothing` hand LEARN a LEARN-shaped document with an item for `learn` and ask for a `read`
    row about it; both checkers read "another module" as another library, and reject that row for a document of LEARN's own library. And
    `legend-after-the-work` asks for a table row for every item, which a proposed child no longer has (4.1). `test_the_kit_runs_clean_against_learn_phase`
    (unchanged) therefore fails on those three rules; `TheKit` in `test_phase_r5.py` runs the kit on a cycle whose issues propose nothing and
    holds every other rule, `phase-help-works` and `a-catalogue-is-an-input` included. A decision for HUB's kit: leave the lesson rules out for the
    module that writes the lessons, and make the legend rule skip a proposed child.
A2. **The tasks of a strategy are work.** With S2T's document not handed in, `T-01` to `T-06` are work by the shape of their IDs and are named under
    "rows left unknown" though the plan holds their steps. Handing in S2T's document makes them `task` items of a document; the lead stays.
A3. **A proposal's `Change` and `About` are not in the text.** They are in the data block, for a program; the carried text says the same in words.

## Following revision 5, patch 2

Date: 2026-12-08. LEARN follows part 17, revision 5, patch 2 (HUB's "Revision 5.2", H1 to H7). The spine's `phasedoc.py` and the contract are HUB's
again (only `phasedoc.py` changed; every import was relative); `describe --json` says `part17_patch: 2`. `learnlib/lint.py` is not touched.

B1. **`asks` (H1).** A proposal carries `asks: change`; a lead and a look carry `asks: attention`. It is in the item hash, so the items of a
    document made before 5.2 are read as they were and are not re-hashed; a new item has it.
B2. **No empty `beside`.** `beside` is written only with at least one row, on a new item and on a carried one (the lead "Rows left unknown"
    of a second cycle had `beside: []`).
B3. **Done differently is done (E6).** A step the ledger scores `done-differently` that the plan lists under `Already done by record` is no
    disagreement: no `GAP-lane-*` and no lead. A step scored `not-done` or `partly` under that lane still is the gap.
B4. **"The plan of plans was not handed in" was wrong.** The gap was raised for a ledger row whose item the plan does not hold as an item (the
    measure `credential-store-reads` of PLANS) although the plan was among the inputs. It is now raised only where no document of the library
    was handed in (as for `s2t` in the walk, which is true).
B5. **The kit (H2, H3).** The three lesson rules report `not run: this module writes the lessons`; a proposed child is on its parent's line as
    `<ID>: <text>`, which the spine prints. A1 above is thereby closed.

## The intent grade, and the pinning rule

Date: 2026-12-08. EVAL's work rows now carry `intent` and `intent_why`; HUB's `docs/adopting.md` section 10 says what a library pins.

C1. **Pinning (HUB `adopting.md`, section 10).** `tests/test_spine.py` now says it in its own words: the spine code is HUB's (import lines apart);
    the registry copy is a CONSISTENT PART of HUB's (parsed; every entry the copy holds equals HUB's; HUB may hold more; an entry HUB lacks or that
    differs fails; one test proves it with a doctored copy in a temporary folder); `contract-17.md` is HUB's while both report the same
    `part17_revision` and `part17_patch` (else skipped, with the reason printed). `docs/contract.md`, the older copy of HUB's whole contract,
    is no longer copied: it had gone out of date and HUB's rule is that no other HUB document is copied. The `hub` entry of the registry copy held
    three fewer schemas (`hub-case/1`, `hub-index/1`, `hub-run/1`) than HUB's entry, which the rule calls an entry that differs; that one entry
    was taken again, so the copy is again byte-equal to HUB's.
C2. **Two grades, kept apart.** The score says whether the work was done, the intent grade whether it served what was wanted. A lead shows both
    in `Scored` and `Intent` rows, as written. `Held.combo` is the one place where the pair is read: done (or done differently) and
    `does not meet intent` is a lead for the module that planned it ("look at whether the plan asked for the right thing"); done and `partly meets
    intent` ("look at what was left out"); `not-done` or `partly` and `meets intent` ("the intent was met without this work as planned: look
    at whether the step is still needed") with a proposal to look at retiring it. Done and `meets intent` gives no lead. No wording says why.
    A `done-differently` step with an intent met still gets the lead it always had (the older rule), with the `Intent` row beside it.
C3. **`cannot tell`.** One gap with `items`. A gap holds no `beside` (17.3), and the scorer's reasons must be beside something, so one more lead,
    for `eval`, holds them (as the lead for rows left unknown does); an item with a lead of its own shows its reason there. This is a lead
    the brief did not name: the other way was to put the reasons in the gap's text, which carries LEARN's words and not the scorer's.
C4. **The count is in the headline,** not in an item: the spine renders the headline as the first line of the text and any item would be
    either a lead (it is not a place to look) or an assumption (it assumes nothing). The headline is one line and now ends with the count.
C5. **An older ledger** (no `intent` key on any piece of work) gives `ASM-no-intent` and nothing else. `tests/fixtures/eval-older-ledger` is a
    copy of EVAL's first example with its `intent` lines taken out, with the guide and plan documents of its folder, kept so that the older
    shape is read where EVAL is not beside the repository. `intent` and `intent_why` are keys the reader now knows: they are no longer named
    in `ASM-ledger-keys`.
C6. **Nothing touches a hash.** `reading` and `guide_changed` do not look at the grade; a lead's hash is the same whatever grade its row
    carries where the wording is the same (a test changes the word and the hash holds), and `beside` is outside the hash anyway. The lead's
    own text does move with the pair, so a lead whose pair changes between cycles is a changed lead, as any change of text is.
C7. **Two shipped examples, and length (only reported).** The ten-item example (`learnlib/data/phase-examples`) keeps its ledger of the older shape
    and is the example of an older ledger (`ASM-no-intent`): its documents are 111 and 119 lines before and 112 and 120 now, two screens. A
    second example, `learnlib/data/phase-examples-intent`, is a small cycle whose ledger carries the grade on every piece of work and holds every
    pair (done and not met, done and met in part, not done and met with its proposal, done and met with no lead, cannot tell): its documents are
    92 and 100 lines, two screens, and HUB's checker finds no problem and no note in either. The first try put the grade on the ten-item example;
    that took it to three screens (88 screen lines of 80) and `test_the_ten_item_example_fits_two_screens...` failed. The test was left as it
    is and the demonstration was moved to a folder of its own; nothing was cut or shortened. `tests/make_phase_examples.py` makes both.
C8. **Existing tests.** None was loosened or changed. The cross test over EVAL's shipped ledgers had said "no lead for an item scored done"; it
    now says "none unless its intent grade says the intent was not met or met in part" (it is the one test whose rule the intent grade changed),
    and gains the older copy of a ledger as a second source. `tests/test_phase_intent.py` is new (21 tests); `learnlib/lint.py` is not touched.

What is still awkward: a `cannot tell` item is in a gap and in a lead or beside another lead, which says the same thing in two places; and the
screen note on the shipped examples (above) now fires.

## Following revision 6

Date: 2026-12-09. LEARN follows part 17, revision 6, patch 0 (HUB's `docs/revision-6.md`; `docs/adopting.md`, section 11). Version 0.2.0.

D1. **Re-vendored.** `phasedoc.py`, `records.py`, `registry.toml`, `contract-17.md` are HUB's again (the spine code byte-equal, import lines apart), and
    `docs/revision-6.md` is a copy of HUB's spec. `describe --json` says `part17_revision: 6`, `part17_patch: 0`, `phase.decisions: "delegable"`.
D2. **`records.counts` for every decision.** `about_item` is `{library: learn, kind: <the kind of the item the decision is about>, change: None}`: a
    LEARN item is not changed by a lesson, so there is no `Change` word, and the independent checker asks the same question the same way. A delegate's
    decision that counts is applied as a person's (a rejection retires the item); the `changes` row's `also` holds the list and the entry, and
    every `read` row of such a decision (applied, stale, nothing-to-change) carries `under`. A decision that does not count is
    `counts-for-nothing` and its `unused` row is `counts for nothing: <the rule's reason>`. The old reason with no list handed in
    (`a decision counts only when a person made it`) is now the rule's own, `no list of authorized actions was handed in`.
D3. **The same-item rule** (`phase.same_item`). LEARN's own rows from proposals and decisions are its `proposed` rows and its `changes` rows caused
    by a decision; a waiting row concerns the item it changes (the retire proposal for a lead) or itself. LEARN today makes one row for an item
    (a decided retire proposal leaves `proposed`), so a document never gets the rows; a test drives the rule with two. LEARN reads no lesson
    addressed to itself (it writes them), so the `concerns` form `learn:<ID>` never applies.
D4. **Section 7 (a): what became of what was recommended.** Counts per maker and origin are `assumptions` rows (the data has no other free place:
    an item would be a lead or a look and a count is neither), carried because a maker's name is handed-in text. One `look` for the hub per maker at
    a share of 0.7 or more over at least 5; the look rests on the maker's recommended decisions, is added and changed as any item is (the cause is
    the maker's newest decision, a `record` cause) and is retired when the share falls under the line. A decision with no `origin` is `not stated`
    and is never counted among the recommended. The numbers are in the method row and in `phase.LOOK_SHARE`, `phase.LOOK_OVER`.
D5. **Section 7 (b): the label is `Intent grade`** on every `beside` row LEARN writes for it. A `beside` row labelled `Intent` in an earlier
    document is made again as `Intent grade` when the lead is renewed from a ledger (`SCORE_LABELS` still lists the old word for that).
D6. **Existing tests changed because the rule changed, none loosened:** the six that said `part17_revision` was 5 (patch 2) say 6 (0); those that
    read the label `Intent` say `Intent grade`. `tests/test_phase_r6.py` is new.

## Following revision 6, patch 1

Date: 2026-12-09. Version 0.2.1; `part17_patch: 1`. The spine, `registry.toml` and `contract-17.md` are HUB's again.

E1. **P2.** Leads and proposals about an existing item name it in `concerns` (`plans:PLN-0004`); `Lead.propose` adds the `about` item for the module it is
    addressed to. Four existing tests said a lead's `concerns` held only what the plan item gave; they now include the lead's own item.
E2. **P3, P4.** `Also about this item` rows are `{label, id, text}`, no `input`, made afresh (carried ones are dropped); the gap needs a waiting row and
    its `items` are the row IDs. Rows are those waiting or applied in THIS document (P4 as narrowed by HUB's corrected text).
E3. **P5, P6, P7.** Already so: the reason of `counts` is used word for word with or without a list; a decision `records.problems` faults is `unused`
    with `fault: true` and no `read` row; LEARN reads no lesson addressed to itself, so P1 (kinds from a lesson's `concerns`) does not arise: a decision is
    about an item of LEARN's own document and `kind` is that item's.

## Following revision 6, patch 2

Date: 2026-12-09. Version 0.2.2; `part17_patch: 2`. `phasedoc.py` (Q1) and `contract-17.md` are HUB's again; `docs/revision-6.md` is HUB's copy again.

F1. **Q2.** The same-item gap is one for each item the rows concern (`GAP-same-item-<ID>`): `these concern <ID> and may not all be wanted`, closing with
    `decide which of them is wanted; deciding one does not decide the other`; `items` stays the row IDs. The item is always one of this document.
F2. **One fact, one place.** A row left unknown because nothing was handed in is named once, in `GAP-rows-unknown`. `GAP-intent-cannot-tell` now holds
    only the other `cannot tell` rows (those with an outcome or an issue behind them); the lead for rows left unknown still asks the plan's owner for the
    outcome and still shows `Scored: unknown`, but no longer carries an `Intent grade: cannot tell` row. Its other grades are shown as before. The
    headline count of `cannot tell` is unchanged: it is a count of grades.
F3. **Plural.** `phase.noun(n, word)` writes a count with its noun (`1 issue for plans names no library item`, `2 issues for plans name ...`), and the
    verbs of those sentences agree with it. The same was done for the other gaps and assumptions that write a count.
F4. **Order.** Items of one library are written by the number of their lead's ID (`LED-0010` before `LED-0016`), new and carried alike, each lead
    followed by its steps and proposals. The shipped examples did not hold any of these cases, so they are byte-for-byte as before.

## Version 0.2.3

Date: 2026-12-10. A measure scored with nothing noted is named in its gap line by its row ID and its name (`M-01 (PLN-0004): no-value, and nothing was noted about why.`), is one gap for each measure and is never pooled with others, and a measure scored `not-met` says `not-met` rather than `not done`. The gaps about items are as they were; the other sentences about a row or a measure already name it.
