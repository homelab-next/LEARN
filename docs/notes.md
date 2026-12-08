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
