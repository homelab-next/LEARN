"""Records of the four kinds, written to the design's schemas, for the tests to build folders from."""
from learnlib import canon

HEX = "ab" * 32
HEX2 = "cd" * 32


def lesson(n=1, **kw):
    record = {
        "schema": "learn-lesson/1", "id": f"LRN-{n:04d}", "source_id": f"imp-{n}", "author": "A. Writer",
        "library": "hunt", "kind": "missed-detection", "phase": "hunt", "subject": f"Subject number {n}",
        "plan_sha256": HEX, "steps": ["step one"], "ledger": [1, 2], "evidence": ["an observation"],
        "lessons": "The hunt did not look at renamed binaries.", "lacked": None, "severity": "medium",
        "priority": "fix", "defaults": ["severity: medium (default)", "priority: fix (default)"],
        "content_hash": canon.sha256(f"content {n}"), "gap_notes": [], "intake_date": "2026-01-02",
        "source_proposals": [{"library": "hunt", "change": "Add a check for renamed binaries."}]}
    record.update(kw)
    return record


def proposal(n=1, lessons=(1,), **kw):
    record = {
        "schema": "learn-proposal/1", "id": f"PRP-{n:04d}", "library": "hunt",
        "change": "Add a check for renamed binaries.", "affected_id": "t1003.001",
        "lesson_ids": [f"LRN-{k:04d}" for k in lessons],
        "verification": {"observable": "the plan's steps", "expected": "a step names renamed binaries"},
        "severity": "medium", "priority": "fix", "target_hash": None, "created": "2026-01-03", "replaces": None,
        "affected_checked": False, "catalogue": None, "item_sha256": None}
    record.update(kw)
    return record


def checked(n=1, lessons=(1,), **kw):
    """A proposal whose item was checked against a catalogue snapshot."""
    return proposal(n, lessons, affected_id="T1003.001", affected_checked=True, item_sha256=HEX, target_hash=HEX,
                    catalogue={"library": "hunt", "version": "0.1.0", "content_sha256": HEX2}, **kw)


def decision(n, of, word="accept", date="2026-01-04", **kw):
    """of: the proposal record the decision is about (its hash is taken from it as it is)."""
    record = {
        "schema": "learn-decision/1", "id": f"DEC-{n:04d}", "proposal": of["id"], "proposal_sha256": canon.sha256(of),
        "decision": word, "by": "B. Person", "date": date, "reason": "no" if word == "reject" else None,
        "verification_seen": word == "accept"}
    record.update(kw)
    return record


def analysis(n=1, lessons=(1,), **kw):
    record = {
        "schema": "learn-analysis/1", "id": f"ANC-{n:04d}", "group_by": "library",
        "clusters": [{"cluster_id": f"ANC-{n:04d}-01", "key": "hunt", "lesson_ids": [f"LRN-{k:04d}" for k in lessons],
                      "count": len(lessons), "root_cause_text": "missed-detection"}],
        "generated": "2026-01-03", "suggested": False}
    record.update(kw)
    return record


FOLDERS = {"LRN": "lessons", "PRP": "proposals", "ANC": "analysis", "DEC": "decisions"}


def put(root, *records):
    """Write each record under root in its folder, as <id>.json."""
    from .support import write
    for record in records:
        write(root, f"{FOLDERS[record['id'][:3]]}/{record['id']}.json", record)
    return root
