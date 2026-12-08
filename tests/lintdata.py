"""A clean data folder built by hand from the design, for the checker's tests. It calls no learnlib module: the hashes and
the folding are stated again here, so it and the checker are two readings of the design.

`records()` returns {"lessons": {id: record}, ...}; `write(folder, records)` stores them as the design's paths say;
`snapshot()` is a library-catalogue/1 document for the checked proposal."""
import copy
import hashlib
import json
import os


def canon(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def sha(value):
    return hashlib.sha256(canon(value).encode("utf-8")).hexdigest()


SOURCE = ("source_id", "author", "library", "kind", "phase", "subject", "plan_sha256", "steps", "ledger", "evidence",
          "lessons", "lacked", "source_proposals")


def lesson(n, library, kind, phase, subject, change, *, plan=True, steps=("one step was followed",), ledger=(1,),
           evidence=("one thing seen",), lacked=None, severity="medium", priority="fix", defaults=(), gaps=(),
           date="2026-01-02", rows=True):
    rec = {"schema": "learn-lesson/1", "id": f"LRN-{n:04d}", "source_id": f"src-{n}", "author": "A. Writer",
           "library": library, "kind": kind, "phase": phase, "subject": subject,
           "plan_sha256": sha(f"plan {n}") if plan else None, "steps": list(steps), "ledger": list(ledger),
           "evidence": list(evidence), "lessons": f"What was learned in case {n}.", "lacked": lacked,
           "source_proposals": [{"library": library, "change": change}] if rows else [],
           "severity": severity, "priority": priority, "defaults": list(defaults), "gap_notes": list(gaps),
           "intake_date": date}
    rec["content_hash"] = sha({k: rec[k] for k in SOURCE})
    return rec


def fold(text):
    return " ".join(text.split()).lower()


def proposal(n, lesson_ids, library, change, affected, *, checked=False, catalogue=None, item_sha=None,
             verification=("the section", "it says so"), replaces=None, severity="medium", priority="fix",
             created="2026-02-01"):
    return {"schema": "learn-proposal/1", "id": f"PRP-{n:04d}", "library": library, "change": change,
            "affected_id": affected, "lesson_ids": list(lesson_ids),
            "verification": {"observable": verification[0], "expected": verification[1]} if verification else None,
            "severity": severity, "priority": priority, "target_hash": item_sha if checked else None,
            "created": created, "replaces": replaces, "affected_checked": checked, "catalogue": catalogue,
            "item_sha256": item_sha if checked else None}


def decision(n, prop, word, *, by="B. Decider", date="2026-03-01", reason=None, seen=True):
    return {"schema": "learn-decision/1", "id": f"DEC-{n:04d}", "proposal": prop["id"], "proposal_sha256": sha(prop),
            "decision": word, "by": by, "date": date, "reason": reason, "verification_seen": seen}


def snapshot(item_sha=None):
    return {"schema": "library-catalogue/1", "library": "hunt", "version": "0.1.0",
            "content_sha256": sha("snapshot of hunt"), "vocab": {},
            "items": [{"id": "T1003.001", "kind": "technique", "title": "LSASS", "sections": [], "status": None,
                       "sha256": item_sha or sha("item T1003.001")},
                      {"id": "T1053.005", "kind": "technique", "title": "Tasks", "sections": [], "status": None,
                       "sha256": sha("item T1053.005")}]}


def cluster(aid, n, key, ids, text=""):
    return {"cluster_id": f"{aid}-{n:02d}", "key": key, "lesson_ids": list(ids), "count": len(ids),
            "root_cause_text": text}


def records():
    snap = snapshot()
    cat = {"library": "hunt", "version": "0.1.0", "content_sha256": snap["content_sha256"]}
    item = snap["items"][0]["sha256"]
    lessons = [
        # a checked proposal, accepted
        lesson(1, "hunt", "detection-gap", "hunt", "T1003.001 hunt plan misses a renamed dumper",
               "Add a step that looks at behaviour.", lacked="A step on what the process does."),
        # an unchecked proposal, rejected
        lesson(2, "clear", "plan-defect", "clear", "Containment checklist waits for approval",
               "Name who approves.", severity="high", defaults=["priority: fix (default)"]),
        # a live proposal with no decision
        lesson(3, "harden", "control-gap", "harden", "Baseline for remote login allows weak settings",
               "State the least level.", priority="monitor", defaults=["severity: medium (default)"]),
        # a proposal replaced by another, which is rejected
        lesson(4, "assess", "comms-gap", "assess", "Check for stale accounts has no expected evidence",
               "Name the evidence."),
        # analysed only, an unknown kind, no plan, no change proposed
        lesson(5, "clear", "odd-kind", "clear", "Handover note is missing", "", plan=False, steps=(), ledger=(),
               evidence=("a note",), rows=False,
               gaps=["names no plan: nothing says what it rests on", "kind not in the known list, grouped under other",
                     "proposes no change of content: it is a lesson only"]),
        # open: in no analysis and no proposal
        lesson(6, "hunt", "control-gap", "assess", "Alert has no owner", "Name an owner.", rows=False,
               gaps=["proposes no change of content: it is a lesson only"]),
    ]
    p1 = proposal(1, ["LRN-0001"], "hunt", "Add a step that looks at behaviour.", "T1003.001", checked=True,
                  catalogue=cat, item_sha=item)
    p2 = proposal(2, ["LRN-0002"], "clear", "Name who approves.", fold(lessons[1]["subject"]), severity="high",
                  priority="fix")
    p3 = proposal(3, ["LRN-0003"], "harden", "State the least level.", fold(lessons[2]["subject"]), verification=None,
                  priority="monitor")
    p4 = proposal(4, ["LRN-0004"], "assess", "Name the evidence.", fold(lessons[3]["subject"]), created="2026-02-01")
    p5 = proposal(5, ["LRN-0004"], "assess", "Name the evidence.", fold(lessons[3]["subject"]), replaces="PRP-0004",
                  created="2026-02-09", verification=("the check", "it says what a pass looks like"))
    decisions = [decision(1, p1, "accept"), decision(2, p2, "reject", reason="The approval is needed here."),
                 decision(3, p4, "accept", date="2026-03-02"),
                 decision(4, p5, "reject", reason="Not now.", seen=False, date="2026-03-04")]
    keys = lambda l: [l["kind"] if l["kind"] in ("plan-defect", "order-defect", "procedure-defect", "detection-gap",
                                                  "control-gap", "comms-gap") else "other",
                      l["library"], fold(l["subject"])]
    a1 = {"schema": "learn-analysis/1", "id": "ANC-0001", "group_by": "library", "generated": "2026-02-10",
          "suggested": False,
          "clusters": [cluster("ANC-0001", 1, "assess", ["LRN-0004"]), cluster("ANC-0001", 2, "clear", ["LRN-0002", "LRN-0005"]),
                       cluster("ANC-0001", 3, "harden", ["LRN-0003"]), cluster("ANC-0001", 4, "hunt", ["LRN-0001"])]}
    rc = [(keys(lessons[i]), lessons[i]["id"]) for i in range(5)]
    rc.sort(key=lambda t: t[0])
    a2 = {"schema": "learn-analysis/1", "id": "ANC-0002", "group_by": "root-cause", "generated": "2026-02-11",
          "suggested": False,
          "clusters": [cluster("ANC-0002", i + 1, {"kind": k[0], "library": k[1], "subject": k[2]}, [lid], k[0])
                       for i, (k, lid) in enumerate(rc)]}
    return {"lessons": {r["id"]: r for r in lessons}, "proposals": {r["id"]: r for r in (p1, p2, p3, p4, p5)},
            "analysis": {a1["id"]: a1, a2["id"]: a2}, "decisions": {r["id"]: r for r in decisions}}


def write(folder, recs):
    for sub, items in recs.items():
        os.makedirs(os.path.join(folder, sub), exist_ok=True)
        for rid, rec in items.items():
            with open(os.path.join(folder, sub, rid + ".json"), "w", encoding="utf-8") as fh:
                json.dump(rec, fh, indent=1, sort_keys=True, ensure_ascii=False)


def clean(folder):
    recs = records()
    write(folder, recs)
    return recs


def write_snapshot(path, doc=None):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc or snapshot(), fh, sort_keys=True)


def mutated(recs, sub, rid, change):
    """A deep copy of the records with `change(record)` applied to one of them."""
    out = copy.deepcopy(recs)
    change(out[sub][rid])
    return out
