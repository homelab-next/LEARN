# Phase spec: what `phase` does in this module

Date: 2026-12-08. It applies part 17 of the family contract (the phase-document contract, held in the HUB repository as
`docs/contract-17.md`) to this module. Schema first: the "complete input" row is the automated case; anything less is an
honest best effort that states its assumptions and gaps. The module prepares; a person or an agent acts and decides.

## LEARN (`learn phase`)

**Job.** From the scored ledger and the issues, say what to look into and propose what to change, addressed to the
module each concerns.

| | |
|---|---|
| Complete input | a filled EVAL ledger with the guide it was scored against; the issues logged during the work; the phase documents concerned |
| Also takes | lesson records (`improvement/1`) from any phase; a reader's feedback on a product; its own earlier document |
| Draws on | its grouping rule (by kind, library and subject); catalogue snapshots, to name the item a lead concerns |
| Items | `lead` (one per item or objective that was not done or not met, grouping every row and issue about it, which are written beside it; addressed to a library), `look` (one more place to look that LEARN names itself), `proposal` (a change to that library's content or plan: always a `proposed` row for the receiving module), `word` (the legend) |
| Same across cycles | a lead is the same while it concerns the same item |
| Recommends | where to look first: the issues logged against the item, in order of time |
| Assumes | nothing about why. It never states a cause. |
| Gaps it states | a ledger row not done with no issue logged and no reason given; a lead that names no library item; a ledger with rows left unknown; an item or a guide row that reads differently now from what was scored. Several items with the same wording are ONE gap with `items` |
| Hands on | each receiving module reads what is addressed to it (`for`), in the state `proposed`, and applies it itself; a proposal carries `Change` and `About` as data (`docs/phase-document.md`). A person's decision about a proposal is shown beside it and applied nowhere here |
| Only work gets a lead | a ledger row for an item whose kind has `acts: false`, or that no document handed in holds as work, gets no lead and is not a row left unknown; one assumption counts them |

**What changes from today.** LEARN's intake, grouping and proposals stay. `phase` is new and reads the ledger, which
nothing reads today.
