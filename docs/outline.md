# LEARN: Lessons, Evidence, Analysis, Root Causes, Next Steps — outline

Date: 2026-12-07. An outline for the owner to review, not a design. Framework: NIST SP 800-61r3 (April 2025)
ID.IM (Improvement) and the CSF 2.0 outcomes it profiles.

## 1. Purpose

LEARN is the dedicated lessons-learned repository. It collects improvement records from every phase of the lifecycle
(HUNT, CLEAR, HARDEN, ASSESS, and other), analyses them for root causes, and emits proposals back to the libraries
whose content taught something. It sits at the end of each cycle and feeds the start of the next. Like every library
it **takes no action**: no network contact, no credentials, no change to any system. An executor reads its proposals
and decides.

The five words, as jobs:

- **Lessons**: collect and index what was learned from execution (ID.IM-03), one record per lesson, tagged by phase
  and library.
- **Evidence**: tie each lesson to the artefacts behind it — a plan hash, a ledger line, a locator — so the lesson
  is traceable to the bytes that produced it, never a bare assertion.
- **Analysis**: group lessons by root cause, not by symptom; find the pattern across incidents and phases.
- **Root Causes**: identify the defect in a plan, a procedure, a detection or a control that let the incident
  succeed or go undetected (ID.RA-05).
- **Next Steps**: emit proposals — concrete content changes for HUNT, CLEAR, HARDEN, ASSESS, or objective changes
  for Strat2Task — each a change a person can accept or reject.

## 2. What it owns (and what it does not)

LEARN owns the **lessons-learned process**: intake, indexing, analysis, root-cause grouping, and proposal emission.
It does not own the content of any library, the incident response (CLEAR), the hunt plan (HUNT), the hardening plan
(HARDEN), the audit check (ASSESS), the strategy chain (Strat2Task), the ledger (CASE), or data sources (PATH).

| Neighbour | LEARN does not |
|---|---|
| HUNT | write or change a hunt plan; only proposes a change |
| CLEAR | run or change a response plan; only proposes a change |
| HARDEN | apply or change a hardening measure; only proposes a change |
| ASSESS | run or change an audit check; only proposes a change |
| Strat2Task | change a strategy, objective or task; only proposes a change |
| CASE | hold the ledger, run queries, or publish a case |
| PATH | catalogue sources, plan routes, or reach data |

## 3. The objects

### 3.1 The item: a lesson record, pulled by ID

One item per **lesson**, keyed by a generated ID (`LRN-0001`). Each lesson is an `improvement/1` record (TOML,
as defined in the shared improvement-record contract) enriched with analysis fields LEARN adds. The record is
pulled by ID and by section.

Sections (each `learn get LRN-0001 --section S [--json]`):

| section | content |
|---|---|
| `summary` | one paragraph: what happened, what was learned |
| `evidence` | the artefacts: plan hash, ledger line, locator, step id |
| `root-cause` | the defect class and the specific defect |
| `analysis` | grouping, related lessons, pattern notes |
| `proposal` | the proposed change: library, change text, affected id |
| `state` | workflow state: open, analysed, proposed, accepted, rejected |

Catalogue item: `kind = "lesson"`, `action_effect` `read-only`, `state` computed.

### 3.2 The composed document: `learn-analysis/1`

A JSON document grouping lessons by root cause, library, or phase. Output of `learn analyse`. Contains the
grouped lesson ids, the computed root-cause cluster, and the proposals emitted.

### 3.3 The proposal: `learn-proposal/1`

A JSON document: one proposed change to a library's content. Fields: `library` (the target token), `change`
(what to change, in words), `affected_id` (the item or section in that library), `lesson_ids` (which lessons
drove this), `state` (proposed, accepted, rejected). A proposal is never applied; a person accepts or rejects.

### 3.4 ID scheme

Lessons: `LRN-NNNN` (four digits, sequential within a data folder). Proposals: `PRP-NNNN`. Analysis clusters:
`ANC-NNNN`. IDs are plain tokens per contract s6.

### 3.5 Trust status

Computed from records that name a hash, never typed. Words: `skeleton` (tier `none`: intake stored a stub),
`drafted` (tier `draft`: a person or model wrote content), `reviewed` (tier `checked`: a person other than the
author confirmed it), `tested` (tier `proven`: run against the real thing and recorded).

## 4. Inputs and outputs

| From | Record | What LEARN takes | What it hands to |
|---|---|---|---|
| CLEAR | `improvement/1` (TOML) | lesson, phase, library, proposals | proposals to HUNT, CLEAR, HARDEN |
| HUNT | `improvement/1` (TOML) | lesson, phase, library, proposals | proposals to HUNT |
| HARDEN | `improvement/1` (TOML) | lesson, phase, library, proposals | proposals to HARDEN |
| ASSESS | `improvement/1` (TOML) | lesson, phase, library, proposals | proposals to ASSESS |
| CASE | ledger extract (JSON) | step ids, hashes, locators | evidence links in lesson records |
| Strat2Task | `improvement/1` (TOML) | lesson, phase, library, proposals | proposals to Strat2Task |
| Person | hand-written `improvement/1` | any lesson from any phase | proposals to any library |

**Gaps nobody produces**: no library currently emits `improvement/1` automatically; records are written by a
person from a template. LEARN marks a missing source as a gap note, never an error.

**With nothing supplied**: `learn intake` with no files prints a template. `learn analyse` with no records
prints an empty analysis. `learn gaps` lists which libraries have no lessons yet.

**One private overlay**: `--context DIR` or `FAMILY_PRIVATE_DIR`, subfolder `learn/`, holding environment-specific
bindings (which person accepts proposals, which library versions are current, local review rules).

**Migration from the old material.** The owner's earlier material stored lessons as Markdown files with structured
front matter (a unique identifier, a title, a summary, a status, a date, an author, system tags, a review date, a
verification pair of observable and expected result, and optional keyword matching). Prose sections covered symptom,
contributing factors, root cause, corrective action, and preventive control. An events sidecar folder held
append-only event files per record. A person converts each old lesson by hand into an `improvement/1` TOML file:
the summary maps to `lessons`, the root-cause and contributing-factors sections map to `root-cause` and `analysis`
sections, corrective-action and preventive-control map to `[[proposal]]` entries, and system tags become the `phase`
and `library` tags. A one-off importer script could automate this field mapping. Deliberately left behind: the
unique identifier scheme (replaced by sequential `LRN-NNNN`), the events sidecar (replaced by computed status), the
keyword matcher (out of scope), the implementation code, the board schema, and all example lesson text, system slugs,
verification commands, and endpoint names from the old material. LEARN defines its own schemas.

## 5. Boundaries with neighbouring repositories

**HUNT**: LEARN proposes changes to hunt plans. It never writes a plan. HUNT owns the plan's content; LEARN owns the proposal's text.

**CLEAR**: LEARN proposes changes to response plans. It never runs a response. CLEAR owns the plan; LEARN owns the proposal.

**HARDEN**: LEARN proposes changes to hardening measures. It never applies a setting. HARDEN owns the measure; LEARN owns the proposal.

**ASSESS**: LEARN proposes changes to audit checks. It never runs a check. ASSESS owns the check; LEARN owns the proposal.

**Strat2Task**: LEARN proposes changes to objectives or tasks. It never changes a chain. Strat2Task owns the chain; LEARN owns the proposal.

**CASE**: LEARN reads ledger extracts for evidence. It never holds the ledger or runs queries. CASE owns custody; LEARN owns the lesson.

**PATH**: no direct boundary. LEARN does not catalogue sources or plan routes. A lesson may reference a source id; PATH owns the source.

**ASQ**: the question register: PIRs, CCIRs, FFIRs and RFIs. A question has a kind, who asks, who may answer, why it matters, priority, due date and an answer with provenance; answers flow back as context to the libraries. LEARN does not produce questions; a lesson may reference an ASQ question id as evidence but never gates one.

**LOADOUT**: the agents' equipment: workflows as data (loops), SOPs and runbooks that point at HUNT/CLEAR/HARDEN/ASSESS items by ID, the catalogue of actions an agent may take with effect labels and gates, roles, personas and skills, domain knowledge, utilities, tools. LEARN does not select tools; a lesson may note a tool gap but the proposal goes to LOADOUT, never applied by LEARN.

**GOALS**: the content of strategy and guidance documents at strategic, operational and tactical levels, objectives, authorities (who may decide or approve what), lines of effort. LEARN does not track goals; a lesson may reference a goal id but proposals about goals go to GOALS.

## 6. Trust and review model

Trust status is computed from records that name a hash, never typed by a data file. The four words are `skeleton`
(tier `none`), `drafted` (tier `draft`), `reviewed` (tier `checked`), and `tested` (tier `proven`). A lesson starts
at `skeleton` when intake stores it. A person or model writes content (`drafted`). A person other than the author
confirms it (`reviewed`). A test against the real thing records `tested`.

Workflow state is a separate field (`state` on the lesson or proposal record). A lesson's state progresses through
`open`, `analysed`, `proposed`, `accepted`, `rejected`. A proposal's state is `proposed`, `accepted`, or `rejected`.
These are workflow states, not trust statuses.

Person-only gates: only a person accepts or rejects a proposal. A model may draft analysis text or suggest a
grouping, but its suggestion is labelled `suggested` and counts for nothing until a person confirms it.

Hostile-text rules: text from improvement records, hand-overs and model output is hostile data. Every line is
a single printable line; a danger screen is shown before display. No command lines or product names in public
content (same rule as every library).

## 7. Risks

- **Stale proposals.** A library's content changes after a proposal is written. LEARN marks a proposal against
  a plan hash; if the hash is gone the proposal is stale, not silently applied.
- **Proposal flood.** Many lessons produce many proposals for the same library. LEARN groups by affected id
  so a person sees one proposal per item, not fifty.
- **Root-cause drift.** Analysis is subjective. LEARN records who grouped and when; a different person may
  regroup, and both groupings are kept.
- **Missing evidence.** A lesson names a plan hash that no longer exists. LEARN notes the gap; the lesson is
  still valid but weaker.
- **Scope creep into incident review.** LEARN is not a post-incident review meeting. It stores and analyses
  records; the meeting is a person's activity.
- **Model-drafted analysis.** A model's grouping is a lead, not a conclusion. It is labelled and never gates.
- **Cross-phase confusion.** A lesson learned in ASSESS may concern HUNT's content. LEARN keeps `phase` and
  `library` separate; a reader sorts by either.

## 8. Staged build plan

**Stage A: the library by ID with the shared contract.** Token `learn`. Copy `contract.py`, `describe.py`,
`mcp.py`, `tests/test_contract.py` from HUNT. Commands: `learn get LRN-0001 [--section S] [--json]`,
`learn list [--phase P --library L --state S] [--json]`, `learn catalogue --json`, `learn describe --json`,
`learn gaps [--json]`. MCP: `learn_describe`, `learn_get`, `learn_list`, `learn_find`, `learn_gaps`. Read-only,
no tool accepts or rejects.

**Stage B: the first useful slice.** `learn intake FILE...` reads `improvement/1` TOML files and stores them.
`learn analyse [--by root-cause|library|phase] [--json]` groups lessons and emits `learn-analysis/1`.
`learn propose LRN-0001 [--json]` emits a `learn-proposal/1`. `learn accept PRP-0001 --by NAME --date D`
and `learn reject PRP-0001 --by NAME --date D` are person gates. A CLEAR scenario's improvement records round-trip
into a proposal for HUNT.

**Stage C: later.** Cross-library analysis (lessons from multiple phases grouped by root cause). Export of
proposals in a format Strat2Task or CASE can ingest. A lessons-learned agent loop that routinely scans open
lessons and drafts proposals. Defer: automatic proposal generation from ledger analysis; integration with
CASE's publish gate; a web interface.

## 9. Owner decisions needed

1. **Item key**: sequential `LRN-NNNN` (adopted: simple, no external dependency).
2. **Does LEARN compose analyses**: yes, grouping is the core value (adopted: yes, from stage B onward).
3. **Proposal granularity**: one proposal per affected library item (adopted: yes, to avoid flood).
4. **Gate words**: reuse `approve` for accept, add `reject` (adopted: reuse family pattern).
5. **Storage format for enriched lessons**: keep `improvement/1` as-is and store analysis separately (adopted: no new schema).
6. **Package and command names**: `learnlib` / `learn` (adopted: matches the token and the family pattern).
7. **Whether LEARN stores copies of ledger lines**: hashes and locators only (adopted: CASE owns the ledger).
8. **Severity and priority fields**: add `severity` (low/medium/high) and `priority` (fix/mitigate/monitor) in stage B, defaulting to `medium` and `fix` (adopted: add in stage B).
9. **Verification model**: optional in stage A, required in stage B (adopted: progressive).
10. **Scheduled review agent**: defer to stage C (adopted: stage A and B are person-driven).

