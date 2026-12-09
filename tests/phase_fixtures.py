"""Invented inputs for `learn phase`: a ten-item plan document, an EVAL-shaped guide document, a filled ledger, issues and a
lesson. Nothing here is real: roles, not persons; generic invented work. The plan and the guide are made with the vendored
spine (`phasedoc.make`), as the modules that make them would; the ledger is written by hand to the shape the phase spec gives
(EVAL is built apart from this library). Used by the make script of the shipped examples and by the tests.
"""

from pathlib import Path

from learnlib.spine import phasedoc

T0, T1, T2, T3 = "2026-12-01T09:00:00Z", "2026-12-08T09:00:00Z", "2026-12-15T09:00:00Z", "2026-12-22T09:00:00Z"
PLAN_ITEMS = [
    ("PLN-0001", "Write the intake checklist for new log sources."),
    ("PLN-0002", "Agree the retention period for audit logs with the records owner."),
    ("PLN-0003", "Build the weekly report template."),
    ("PLN-0004", "Collect the list of service accounts from the directory team."),
    ("PLN-0005", "Enable the new alert route for after-hours pages."),
    ("PLN-0006", "Review the escalation contacts list."),
    ("PLN-0007", "Test the restore of the reporting database from backup."),
    ("PLN-0008", "Train the duty analysts on the new triage steps."),
    ("PLN-0009", "Publish the quarterly summary to the steering group."),
    ("PLN-0010", "Retire the old shared mailbox."),
]
SCORES = {  # item -> (score, reason) in the first ledger
    "PLN-0001": ("done", ""), "PLN-0002": ("done", ""), "PLN-0003": ("done-differently", "A shared table was used instead of a template."),
    "PLN-0004": ("not-done", "The list was not received."), "PLN-0005": ("partly", "The route works for weekdays only."),
    "PLN-0006": ("not-done", ""), "PLN-0007": ("not-done", "The restore could not be started."),
    "PLN-0008": ("unknown", ""), "PLN-0009": ("unknown", ""), "PLN-0010": ("done", ""),
}


def plan_document(folder, library="plans", made_at=T0):
    items = [phasedoc.new_item(i, "item", text) for i, text in PLAN_ITEMS]
    data = {"library": library, "version": "1.0.0", "case": "C-0001", "made_at": made_at, "headline": "Ten planned items.", "built_from": [],
            "revised_from": None, "items": items, "assumptions": [], "gaps": [], "changes": [], "proposed": [], "asked": [],
            "answers": [], "read": [], "unused": [], "suggested_timing": []}
    prepared, _ = phasedoc.prepare(data)
    path = Path(folder) / "PLANS_20261201T090000Z.md"
    path.write_text(phasedoc.render(prepared), encoding="utf-8")
    return path, prepared


def guide_document(folder, plan, made_at=T0):
    rows = [phasedoc.new_item(f"R-{n:02d}", "row", f"Score {item['id']}: what was done against what was planned.",
                              rests_on=[{"input": plan["sha256"], "id": item["id"]}]) for n, item in enumerate(plan["items"], 1)]
    rows += [phasedoc.new_item("M-01", "measure", "Time from request to answer for PLN-0004."),
             phasedoc.new_item("M-02", "measure", "Pages answered in the first ten minutes for PLN-0005.")]
    data = {"library": "eval", "version": "1.0.0", "case": "C-0001", "made_at": made_at, "headline": "The scoring guide.",
            "built_from": [{"name": "PLANS_20261201T090000Z.md", "kind": "phase-document", "sha256": plan["sha256"]}],
            "revised_from": None, "items": rows, "assumptions": [], "gaps": [], "changes": [], "proposed": [], "asked": [],
            "answers": [], "read": [], "unused": [], "suggested_timing": []}
    prepared, _ = phasedoc.prepare(data)
    path = Path(folder) / "EVAL_20261201T090000Z.md"
    path.write_text(phasedoc.render(prepared), encoding="utf-8")
    return path, prepared


def ledger(folder, plan, guide, scores, made_at, name, by="persona:scorer", measure=("not-met", "No value was recorded within the target."),
           older=False, intents=None):
    """A filled ledger. Revision 5 shape: `item_sha256` is the plan item's own hash and `row_sha256` the guide row's. `older=True` writes
    what EVAL wrote before: the guide row's hash in `item_sha256` and no `row_sha256`. `intents` is {item: (word, why)}: the intent grade EVAL
    writes since (`intent` and `intent_why` on a piece of work); with none, no row has an `intent` key, which is an older ledger and a valid one."""
    sha = {i["id"]: i["sha256"] for i in plan["items"]}
    rows = {i["id"]: i["sha256"] for i in guide["items"]}
    out = [f'schema = "eval-ledger/1"', f'guide = "{guide["sha256"]}"', f'by = "{by}"', f'made_at = "{made_at}"', ""]
    for n, (item, _) in enumerate(PLAN_ITEMS, 1):
        score, reason = scores[item]
        row = f"R-{n:02d}"
        out += ["[[row]]", f'row = "{row}"', 'library = "plans"', f'item = "{item}"',
                f'item_sha256 = "{rows[row] if older else sha[item]}"', *([] if older else [f'row_sha256 = "{rows[row]}"']),
                f'score = "{score}"', f'reason = "{reason}"', "evidence = []",
                *([f'intent = "{intents[item][0]}"', f'intent_why = "{intents[item][1]}"'] if intents and item in intents else []), ""]
    out += ["[[row]]", 'row = "M-01"', 'library = "plans"', 'item = "PLN-0004"',
            f'item_sha256 = "{rows["M-01"] if older else sha["PLN-0004"]}"', *([] if older else [f'row_sha256 = "{rows["M-01"]}"']),
            f'score = "{measure[0]}"', f'reason = "{measure[1]}"', "evidence = []", ""]
    path = Path(folder) / name
    path.write_text("\n".join(out), encoding="utf-8")
    return path


def issue(folder, name, kind, what, item=None, plan=None, phase="plans", by="person:duty analyst", made_at="2026-12-04T10:00:00Z"):
    lines = ['schema = "phase-issue/1"', f'phase = "{phase}"', f'kind = "{kind}"', f'what = "{what}"', f'by = "{by}"', f'made_at = "{made_at}"']
    if item:
        sha = next(i["sha256"] for i in plan["items"] if i["id"] == item)
        lines += ["", "[item]", 'library = "plans"', f'id = "{item}"', f'sha256 = "{sha}"']
    path = Path(folder) / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def lesson(folder, name="improvement-1.toml"):
    text = '''schema = "improvement/1"
id = "IMP-0001"
author = "person:reviewer"
library = "plans"
kind = "plan-defect"
phase = "other"
subject = "PLN-0007 has no step that checks the backup exists before the restore test"
lessons = "The restore test was planned without checking that a recent backup was there to restore."
steps = ["restore test"]

[[proposal]]
library = "plans"
change = "Add a step before PLN-0007 that confirms a recent backup exists."
'''
    path = Path(folder) / name
    path.write_text(text, encoding="utf-8")
    return path


def first_cycle(folder, intents=None):
    """Every input of the first cycle, in `folder`: (list of paths, plan data, guide data). `intents` as `ledger` takes it."""
    plan_path, plan = plan_document(folder)
    guide_path, guide = guide_document(folder, plan)
    led = ledger(folder, plan, guide, SCORES, T1, "ledger-1.toml", intents=intents)
    issues = [
        issue(folder, "issue-1.toml", "missing", "The directory team had not been asked for the list.", "PLN-0004", plan),
        issue(folder, "issue-2.toml", "unclear", "It is not said which weekdays or which pages are meant.", "PLN-0005", plan,
              made_at="2026-12-05T10:00:00Z"),
        issue(folder, "issue-3.toml", "blocked", "The backup host was down for the whole week.", "PLN-0007", plan,
              made_at="2026-12-06T10:00:00Z"),
    ]
    return [plan_path, guide_path, led, *issues, lesson(folder)], plan, guide


MEETS, PARTLY, NOT_MEET, CANNOT = "meets intent", "partly meets intent", "does not meet intent", "cannot tell"
# the intent grade of the small cycle of the intent example, item -> (word, why): every pair that matters, one grade that gives no lead, and one
# that cannot be told
SMALL_INTENTS = {
    "PLN-0001": (NOT_MEET, "The checklist exists, but no log source was ever onboarded with it."),
    "PLN-0002": (MEETS, ""),
    "PLN-0003": (PARTLY, "Only the weekly sections are covered."),
    "PLN-0004": (MEETS, "The directory feed made the list unnecessary."),
    "PLN-0005": (CANNOT, "No intent was handed in."),
    **{f"PLN-{n:04d}": (MEETS, "") for n in range(6, 11)},
}
SMALL_NOW_INTENTS = {**SMALL_INTENTS, "PLN-0001": (MEETS, "Three log sources were onboarded with it."), "PLN-0003": (PARTLY, "The monthly sections are still missing.")}

NOW_DONE = {**SCORES, "PLN-0004": ("done", ""), "PLN-0007": ("done", "")}
MET = ("met", "")


SMALL = {item: ("done", "") for item, _ in PLAN_ITEMS}
SMALL["PLN-0004"] = ("not-done", "The list was not received.")
SMALL["PLN-0005"] = ("partly", "The route works for weekdays only.")


def small_cycle(folder, scores=None, made_at=T1, measure=("met", ""), intents=None):
    """A first cycle that fits two screens: two items left undone, each with an issue."""
    plan_path, plan = plan_document(folder)
    guide_path, guide = guide_document(folder, plan)
    led = ledger(folder, plan, guide, scores or SMALL, made_at, "ledger-1.toml", measure=measure, intents=intents)
    issues = [issue(folder, "issue-1.toml", "missing", "The directory team had not been asked for the list.", "PLN-0004", plan),
              issue(folder, "issue-2.toml", "unclear", "It is not said which weekdays or which pages are meant.", "PLN-0005", plan,
                    made_at="2026-12-05T10:00:00Z")]
    return [plan_path, guide_path, led, *issues], plan, guide
