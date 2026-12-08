# LEARN: the private overlay

LEARN reads one private folder besides the data folder: `--context DIR`, else the folder the environment variable
`FAMILY_PRIVATE_DIR` names (the argument wins). Only its `learn/` subfolder is read, and only two things in it:

| File | What it holds | Effect |
|---|---|---|
| `learn/catalogues/<token>.json` | one library's `catalogue --json` output (`library-catalogue/1`), named by the library's token (`hunt.json`) | a snapshot to compare checked proposals with, for a library the command line gave none for. A snapshot given with `--catalogue` for the same library wins, usable or not. |
| `learn/deciders.toml` | `deciders = ["B. Reviewer", "C. Reviewer"]` | when the file is there, `--by` of `accept` and `reject` must be one of the names (compared by the one-line reading, case folded); any other is refused (exit 1) and nothing is written. Where the file is not there, anyone may be named, with the note that a name is only a claim. |

## What the overlay cannot do (L25)

- It cannot lower a gate or remove a requirement: nothing in it sets a state, a trust word or a gate. A list of deciders only
  refuses names; a name on it is still `accepted-stated`, a claim written in a file, never an authenticated decision.
- It cannot make anything accepted: an overlay file that holds `state = "accepted"` or any other key changes nothing (those keys
  are never read).
- It cannot make a stale proposal fresh: a snapshot is more to compare with, and the command line's snapshot wins.
- It is never in a public output: an answer that read it says `private: true`. `describe` reads no folder at all (L23) and is the
  same wherever it is asked.

## Hostile files

The overlay is read as hostile data, like every input:

- the `learn/` folder, the `catalogues/` folder and every file in them are read only when they are real (a link is never followed);
- `<token>.json` names must be a plain token (`[a-z][a-z0-9]{1,15}`); anything else is left out with a note, and a snapshot of
  another library than its name says is not used; at most 100 files are read (a cut is counted);
- a snapshot is read as `--catalogue` snapshots are (design 4.6: schema first, its hash must recompute, a size cap, at most 20,000
  item IDs);
- `deciders.toml` is read to 64 KiB, as TOML; at most 200 names are read (a cut is counted); each name is one printable line
  of at most 200 characters; a file that is not TOML, or holds no list of texts, names no one until it is fixed or removed (the
  cautious reading of a file that is there but unreadable);
- every note names a file by its place inside `learn/` (screened if the name is odd) and never a path of the machine; a private
  folder that cannot be read, or that has no `learn/` folder, is a note and exit 3, and its path is not shown.

The MCP server reads the overlay from its own environment (`FAMILY_PRIVATE_DIR`) for snapshots only; no tool takes a folder, a
path or a person's name.
