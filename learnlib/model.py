"""The constants of the design: tokens, words, caps, the four record kinds and what each stores."""

TOKEN = "learn"
CONTRACT = 1

# design 2.2: the family tokens; one not in the list is kept as `unknown-library`, never refused
LIBRARIES = ("hunt", "clear", "harden", "assess", "strat2task", "path", "case", "learn", "asq", "loadout", "goals",
             "plans", "publish", "detect", "dissect")
SEVERITIES = ("low", "medium", "high")
PRIORITIES = ("fix", "mitigate", "monitor")
GROUP_BY = ("root-cause", "library", "phase")
DECISION_WORDS = ("accept", "reject")
GATES = ("none", "approve", "two-person")

# design 5.1: the computed states of a lesson, weakest first for the weakest-of rule of a lesson with several proposals;
# `open` and `analysed` come before any proposal, and `superseded` is a proposal's only
STATES = ("open", "analysed", "proposed", "rejected-stated", "accepted-stated")
PROPOSAL_STATES = ("proposed", "rejected-stated", "accepted-stated", "superseded")
# the standing of a decision, computed from the proposal it names
STANDINGS = ("counts", "outweighed", "stale", "superseded", "orphan", "unrecognised")
# design 5.2: no other word beside these, in any output
TRUST_WORDS = ("skeleton", "drafted", "reviewed", "tested")

TEXT_CAP = 1000      # design 7.2: a text field, a list entry, `change`
LIST_CAP = 100       # entries of a list in a record
ROWS_CAP = 200       # rows of one answer
NOTE_CAP = 20        # notes shown of one answer; the rest are counted
FILE_BYTES = 1 << 20  # the largest record file read
SNAPSHOT_BYTES = 16 << 20   # the largest catalogue snapshot read (design 4.6)
SNAPSHOT_IDS_CAP = 20_000   # the most item IDs read from one snapshot (design 4.6)
FILES_CAP = 10_000   # the most files read from one folder

NOTES = {
    "stated": "stated: this decision is a claim written in a file, not an authenticated record",
    "stale": "stale: the decision was written against a different version of the proposal",
}

# kind -> (folder, schema, ID prefix)
KINDS = {
    "lesson": ("lessons", "learn-lesson/1", "LRN"),
    "proposal": ("proposals", "learn-proposal/1", "PRP"),
    "analysis": ("analysis", "learn-analysis/1", "ANC"),
    "decision": ("decisions", "learn-decision/1", "DEC"),
}
KIND_ORDER = ("lesson", "proposal", "analysis", "decision")

# design 2.2: the kinds and phases `improvement/1` names today (the record CLEAR writes); one not listed is kept as written
# and grouped under `other`, never refused
KNOWN_KINDS = ("plan-defect", "order-defect", "procedure-defect", "detection-gap", "control-gap", "comms-gap")
KNOWN_PHASES = ("hunt", "clear", "harden", "assess", "other")
UNKNOWN_LIBRARY = "unknown-library"
OTHER = "other"
IMPROVEMENT_SCHEMA = "improvement/1"
IMPROVEMENT_KEYS = ("schema", "id", "author", "library", "kind", "phase", "subject", "plan_sha256", "steps", "ledger",
                    "evidence", "lessons", "lacked", "proposal")
REQUIRED_TEXTS = ("id", "author", "library", "kind", "subject", "lessons")
LIST_FIELDS = ("steps", "ledger", "evidence", "proposal")
INTAKE_FILES_CAP = 100   # design 2.4
GAP_NOTES_CAP = 20       # design 2.4

# the fixed wordings of the notes a lesson holds (design 2.2): the screen never withholds these (they are ours, not input)
GAP = {
    "phase": "phase not stated or unknown, defaulted to other",
    "library": "library token not in the known list, kept as unknown-library",
    "kind": "kind not in the known list, grouped under other",
    "no_plan": "names no plan: nothing says what it rests on",
    "stale": "stale: the plan it rests on has changed since",
    "no_cites": "cites no step, ledger line or evidence",
    "no_proposal": "proposes no change of content: it is a lesson only",
}
# one wording each, for a field of the closed lists above; {f} is the field's name
GAP_FIELD = {
    "missing": "required field missing: {f}",
    "not_text": "wrong type: {f} is not a text, read as missing",
    "not_list": "wrong type: {f} is not a list, read as empty",
    "not_hash": "wrong type: {f} is not a sha256 in lower-case hex, read as naming no plan",
    "invisible": "{f}: invisible or control characters were removed",
    "cut_text": "cut: {f} is longer than 1000 characters",
}
DEFAULT_ROWS = {"severity": "severity: {w} (default)", "priority": "priority: {w} (default)",
                "phase": "phase: other (default)", "library": "library: unknown-library (default)"}
