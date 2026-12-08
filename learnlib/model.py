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
