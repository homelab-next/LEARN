"""What LEARN emits, as library-describe/1: its schemas, commands, tools and words. It reads no data folder (L23), so it is
public and the same wherever it is asked.

Only the commands that are built are listed: the contract test runs every example. `tools` lists the five tools of the
read-only MCP server (design 9.2).
"""

from . import __version__, contract
from .answer import SECTIONS
from .spine import REGISTRY, phasedoc
from .model import (CONTRACT, GATES, GROUP_BY, LIBRARIES, LIST_CAP, PRIORITIES, PROPOSAL_STATES, ROWS_CAP, SEVERITIES, STANDINGS,
                    STATES, TEXT_CAP, TOKEN)

STATUS = (
    ("skeleton", "none", "intake stored a stub with no content beyond the source record"),
    ("drafted", "draft", "a person or a model wrote content beyond the source record; nobody else has confirmed it"),
    ("reviewed", "checked", "a person other than the author confirmed it, in an authenticated record from the host"),
    ("tested", "proven", "run against the real thing and recorded in an authenticated record from the host"),
)

SCHEMAS = {
    contract.CATALOGUE: {"private": True, "hash": {"field": "content_sha256", "without": ["content_sha256", "taken"]}},
    contract.DESCRIBE: {"private": False, "hash": None},
    # "private" here is of the schema; each answer says its own
    contract.ANSWER: {"private": False, "hash": None, "maps": ["trust.status", "data.items[].status"]},
    "learn-lesson/1": {"private": True, "form": "json", "hash": None},
    "learn-analysis/1": {"private": True, "form": "json", "hash": None},
    "learn-proposal/1": {"private": True, "form": "json", "hash": None},
    "learn-decision/1": {"private": True, "form": "json", "hash": None},
}

COMMANDS = (
    {"name": "describe", "emits": contract.DESCRIBE, "arguments": [], "action_effect": "read-only",
     "example": ["describe", "--json"]},
    {"name": "catalogue", "emits": contract.CATALOGUE, "arguments": [], "action_effect": "read-only",
     "example": ["catalogue", "--json"]},
    {"name": "get", "emits": contract.ANSWER, "arguments": ["id", "section", "catalogue"], "action_effect": "read-only",
     "example": ["get", "LRN-0004", "--json"], "unknown": ["get", "LRN-9999", "--json"]},
    {"name": "list", "emits": contract.ANSWER, "arguments": ["phase", "library", "state", "query", "limit", "catalogue"],
     "action_effect": "read-only", "example": ["list", "--state", "proposed", "--json"]},
    {"name": "gaps", "emits": contract.ANSWER, "arguments": ["limit", "catalogue"], "action_effect": "read-only",
     "example": ["gaps", "--json"]},
    {"name": "check", "emits": contract.ANSWER, "arguments": ["catalogue"], "action_effect": "read-only",
     "example": ["check", "--json"]},
    {"name": "scenarios", "emits": contract.ANSWER, "arguments": [], "action_effect": "read-only",
     "example": ["scenarios", "--json"]},
    # without --data these two write nothing: they say what they would do (the example reads the shipped examples)
    {"name": "intake", "emits": contract.ANSWER, "arguments": ["files", "severity", "priority", "date"],
     "action_effect": "changes", "example": ["intake", "--date", "2026-01-02", "--json"]},
    {"name": "analyse", "emits": contract.ANSWER, "arguments": ["by", "date"], "action_effect": "changes",
     "example": ["analyse", "--date", "2026-01-02", "--json"]},
    {"name": "propose", "emits": contract.ANSWER,
     "arguments": ["id", "item", "catalogue", "verification-observable", "verification-expected", "replaces", "date"],
     "action_effect": "changes", "example": ["propose", "LRN-0001", "--date", "2026-01-02", "--json"]},
    # a decision is a claim written in a file: `accepted-stated` / `rejected-stated`; no MCP tool writes one
    {"name": "accept", "emits": contract.ANSWER, "arguments": ["id", "by", "date", "verification-seen"],
     "action_effect": "changes",
     "example": ["accept", "PRP-0001", "--by", "B. Reviewer", "--date", "2026-03-12", "--verification-seen", "--json"]},
    {"name": "reject", "emits": contract.ANSWER, "arguments": ["id", "by", "date", "reason"], "action_effect": "changes",
     "example": ["reject", "PRP-0001", "--by", "B. Reviewer", "--date", "2026-03-12", "--reason", "The wording is unclear.",
                 "--json"]},
)

# the MCP server's tools, each with the command it answers as (a find is a list with a query)
TOOLS = (("describe", "describe"), ("find", "list"), ("gaps", "gaps"), ("get", "get"), ("list", "list"), ("phase", "phase"))


PHASE = {
    # contract 17.7: what `phase` says about itself
    "inputs": ["phase-document", "record", "folder", "catalogue"],
    "item_kinds": ["lead", "look", "proposal"],
    # 17.7, revision 5 E2: whether an operator can do an item of the kind and write an outcome against it; LEARN's items are all to be read
    "kinds": [{"kind": "lead", "acts": False}, {"kind": "look", "acts": False}, {"kind": "proposal", "acts": False}],
    "id_shape": {"lead": "LED-[0-9]{4,}", "look": "LOK-[0-9]{4,}", "proposal": "PRP-[0-9]{4,}"},
    "same_thing": {
        "lead": "the same while it concerns the same item (or objective) of the same library (a lesson: the same improvement record ID; "
                "issues that name no item: the same module); a lead whose item is now scored done or met is retired. What was handed in "
                "about it (the plan text, the score and reason, the issues, the outcome) is beside it, outside its hash",
        "look": "the same place to look under the same lead: what the plan item rests on, the item a lesson concerns",
        "proposal": "the same change for the same lead, from the same issue (by its lesson ID) or the same lesson and position",
    },
    "catalogues": ["any library's library-catalogue/1 snapshot, to name the item a lesson concerns (design 4.6)"],
    "siblings": [],
    "reference_content": [],
    "case_work": ["eval-ledger/1", "phase-issue/1", "phase-outcome/1", "phase-decision/1", "improvement/1", "phase-document/1",
                  "library-catalogue/1"],
    "complete_input": "a filled eval-ledger/1 with the guide document it was scored against, the phase-issue/1 records logged during "
                      "the work, and the phase documents (plans) the ledger concerns",
    "forms": ["outcome new LIBRARY ITEM", "issue new [LIBRARY ITEM]"],
    # 17.3, A8: `--for TOKEN` prints a view of the document for one module; it is never written with --out
    "view": {"option": "--for", "values": sorted(REGISTRY.modules)},
    # revision 6: a decision counts when a person made it or when a list of authorized actions at the level in force allows its maker
    "decisions": "delegable",
}


def build():
    return {
        "schema": contract.DESCRIBE, "contract": CONTRACT,
        "part17_revision": phasedoc.REVISION, "part17_patch": phasedoc.PATCH,
        "library": TOKEN, "version": __version__, "title": "Lessons learned: records, root causes and proposals",
        "schemas": {name: dict(rule) for name, rule in SCHEMAS.items()},
        "commands": [dict(command) for command in COMMANDS],
        "tools": [{"name": f"{TOKEN}_{name}", "command": command} for name, command in TOOLS],
        "vocab": {
            "status": [{"word": word, "tier": tier, "means": means} for word, tier, means in STATUS],
            "status_scope": None,
            "states": list(STATES),
            "proposal_states": list(PROPOSAL_STATES),
            "standings": list(STANDINGS),
            "sections": {kind: list(names) for kind, names in SECTIONS.items()},
            "kinds": ["lesson", "proposal", "analysis", "decision"],
            # `changes` writes a record under --data; nothing changes a system
            "action_effect": ["read-only", "changes"],
            "gates": list(GATES),
            "severity": list(SEVERITIES),
            "priority": list(PRIORITIES),
            "group_by": list(GROUP_BY),
            "libraries": list(LIBRARIES),
        },
        "common_arguments": ["json", "data", "context"],
        "private_inputs": ["--data", "--context", "FAMILY_PRIVATE_DIR"],
        # the private overlay: only its learn/ folder is read, only to add caution; an answer that read it is private
        "overlay": {"folder": "learn", "files": ["learn/catalogues/<token>.json", "learn/deciders.toml"],
                    "adds": "caution only: a snapshot to compare with, a list of who may be named in --by",
                    "private": True},
        "phase": {key: (list(value) if isinstance(value, (list, tuple)) else dict(value) if isinstance(value, dict) else value)
                  for key, value in PHASE.items()},
        "checks": {"command": "check", "invariants": "L01 to L44", "every_write_is_checked": True},
        "exit": {"0": "done", "1": "refused or a failed check", "2": "input it does not know or cannot read",
                 "3": "served, incomplete"},
        "limits": {"text": TEXT_CAP, "list": LIST_CAP, "rows": ROWS_CAP, "mcp_text": 60_000, "files_per_intake": 100,
                   "gap_notes": 20, "snapshot_items": 20_000, "record_bytes": 1 << 20, "deciders": 200},
    }
