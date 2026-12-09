"""The learn command: describe the library, list what it holds, get one record or one part of it, list what has no proposal,
write the catalogue, store improvement files as lessons (intake), group the lessons (analyse), state the proposals a lesson
names (propose) and write a person's stated decision on one (accept, reject).

With --json a command prints one library-answer/1 (or the catalogue or describe document) and nothing else; a command line
that cannot be read is then answered with the error unknown-argument. Without --json it prints a text form. Only intake,
analyse, propose, accept and reject write, and only their own records under --data; nothing is run or fetched.

Exit 0 done; 3 served with something left out or odd; 1 refused or a failed check; 2 input it does not know or cannot read.
"""

import argparse
import os
import sys
import traceback

from . import analyse, catalogue, checkcmd, context, contract, decide, describe, intake, phasecmd, propose, serve, snapshot, store
from .canon import dumps
from .model import TOKEN

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "examples")
COMMANDS = ("describe", "catalogue", "get", "list", "gaps", "check", "scenarios", "intake", "analyse", "propose", "accept", "reject",
            "phase", "outcome", "issue")


class Unreadable(Exception):
    pass


class Parser(argparse.ArgumentParser):
    def __init__(self, **kw):
        super().__init__(allow_abbrev=False, **kw)

    def error(self, message):
        raise Unreadable(message)


def parser():
    top = Parser(prog=TOKEN, description="Lessons learned: records and plans only; nothing here acts.")
    common = Parser(add_help=False)
    common.add_argument("--json", action="store_true", help="print the library-answer/1 document")
    common.add_argument("--data", help="a data folder of stored records; without it the invented examples are read")
    common.add_argument("--context", help="the private folder; only its learn/ folder is read (else FAMILY_PRIVATE_DIR)")
    snaps = Parser(add_help=False)
    snaps.add_argument("--catalogue", action="append", default=[], metavar="FILE",
                       help="one library's catalogue --json output (library-catalogue/1); repeatable")
    sub = top.add_subparsers(dest="command", parser_class=Parser, required=True)
    sub.add_parser("describe", parents=[common], help="what the library emits")
    sub.add_parser("catalogue", parents=[common], help="the records as a library-catalogue/1 document")
    one = sub.add_parser("get", parents=[common, snaps], help="one record, or one section of it")
    one.add_argument("id")
    one.add_argument("--section")
    many = sub.add_parser("list", parents=[common, snaps], help="lessons and proposals")
    many.add_argument("--phase")
    many.add_argument("--library")
    many.add_argument("--state")
    many.add_argument("--query")
    many.add_argument("--limit")
    gap = sub.add_parser("gaps", parents=[common, snaps], help="libraries with no lesson, lessons with no proposal")
    gap.add_argument("--limit")
    sub.add_parser("check", parents=[common, snaps], help="the independent checker over a data folder")
    only = Parser(add_help=False)
    only.add_argument("--json", action="store_true", help="print the library-answer/1 document")
    sub.add_parser("scenarios", parents=[only], help="run the invented end-to-end scenarios and their deliberate breaks")
    take = sub.add_parser("intake", parents=[common], help="store improvement/1 files as lessons (needs --data)")
    take.add_argument("files", nargs="*", metavar="FILE")
    take.add_argument("--severity")
    take.add_argument("--priority")
    take.add_argument("--date", required=True, help="YYYY-MM-DD: nothing here reads a clock")
    group = sub.add_parser("analyse", parents=[common], help="group the lessons and store the analysis (needs --data)")
    group.add_argument("--by", default="root-cause")
    group.add_argument("--date", required=True, help="YYYY-MM-DD: nothing here reads a clock")
    prop = sub.add_parser("propose", parents=[common, snaps],
                          help="the proposals a lesson names, checked against catalogue snapshots (needs --data to store)")
    prop.add_argument("id")
    prop.add_argument("--item", help="the catalogue item the lesson's proposals are about")
    prop.add_argument("--verification-observable")
    prop.add_argument("--verification-expected")
    prop.add_argument("--replaces", help="the proposal this one replaces (PRP-NNNN)")
    prop.add_argument("--date", required=True, help="YYYY-MM-DD: nothing here reads a clock")
    ph = Parser(add_help=False)
    ph.add_argument("--json", action="store_true", help="print only the data block, as one canonical line")
    ph.add_argument("--context", help="the private folder; only its learn/ folder is read (else FAMILY_PRIVATE_DIR)")
    ph.add_argument("--case", help="the case or effort this belongs to")
    ph.add_argument("--made-at", dest="made_at", help="when this was made: a real UTC time, YYYY-MM-DDTHH:MM:SSZ")
    ph.add_argument("--out", help="write the document into this folder under its name and print the name")
    ph.add_argument("--for", dest="for_", metavar="TOKEN", help="print only what is addressed to this module")
    ph.add_argument("--catalogue", action="append", default=[], metavar="FILE", help="a library-catalogue/1 snapshot; repeatable (an older spelling: a snapshot may be handed in as an INPUT)")
    phase = sub.add_parser("phase", parents=[ph], help="from a scored ledger and issues: where to look, and what to propose")
    phase.add_argument("inputs", nargs="*", metavar="INPUT",
                       help="any number of paths, in any order: phase documents, records, folders, library-catalogue/1 snapshots")
    for word in ("outcome", "issue"):
        form = sub.add_parser(word, parents=[only], help=f"print a blank phase-{word}/1 form to fill (the form is the spine's)")
        form.add_argument("verb", choices=["new"])
        form.add_argument("library", nargs="?", help="the library of the item")
        form.add_argument("item", nargs="?", help="the item's ID")
        form.add_argument("--sha256", default="", help="the item's own hash, if known")
        form.add_argument("--document", default="", help="(outcome) the data hash of the document acted on")
        form.add_argument("--phase", default="", help="(issue) the module's token, so the issue can be routed")
    for word in ("accept", "reject"):
        one = sub.add_parser(word, parents=[common], help=f"write a stated {word} decision on a proposal (needs --data)")
        one.add_argument("id")
        one.add_argument("--by", required=True, help="who decides: a typed name proves nothing, so it is only stated")
        one.add_argument("--date", required=True, help="YYYY-MM-DD: nothing here reads a clock")
        if word == "accept":
            one.add_argument("--verification-seen", action="store_true", help="the proposal's verification was read")
        else:
            one.add_argument("--reason", required=True, help="why")
    return top


def _limit(value):
    if value is None:
        return None
    return int(value) if value.isascii() and value.isdigit() else value


def text_of(document):
    """An answer as the text form: the status line first, then the notes, then what it says."""
    data = document["data"]
    head = document["trust"]["line"] if document.get("trust") else "status: none"
    out = [head] + [f"note: {note}" for note in document["notes"]]
    if "text" in data:
        out.append(data["text"])
    elif "items" in data and document["command"] == "gaps":
        out += [f"{row['type']}  {row['id']}  {row['title']}" for row in data["items"]]
        out.append(f"total: {data['total']}" + (f", {data['more']} more not shown" if data["more"] else ""))
    elif "items" in data:
        out += [f"{row['id']}  {row['kind']}  {row['state']}  {row['status']}  {row['title']}" for row in data["items"]]
        out.append(f"total: {data['total']}" + (f", {data['more']} more not shown" if data["more"] else ""))
    return "\n".join(out) + "\n"


def _emit(out):
    sys.stdout.flush()
    sys.stdout.buffer.write(out.encode("utf-8"))
    sys.stdout.buffer.flush()


def _fail(command, code, message, as_json, private=False, nearest=()):
    document = contract.failure(command, code, message, nearest=nearest, private=private)
    if as_json:
        _emit(dumps(document))
    else:
        print(f"learn: {message}", file=sys.stderr)
    return contract.exit_of(document)


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    as_json = "--json" in argv
    try:
        args = parser().parse_args(argv)
    except Unreadable:
        # the message repeats no value the caller typed
        made_out = next((word for word in argv if word in COMMANDS), "unknown")
        if made_out == "phase":
            print("learn: the command line cannot be read: see learn phase --help", file=sys.stderr)
            return 2
        return _fail(made_out, "unknown-argument", "the command line cannot be read: see learn --help", as_json)
    except SystemExit as stop:      # --help
        return stop.code or 0
    command, as_json = args.command, args.json
    if command in ("outcome", "issue"):
        return phasecmd.form(command, args)
    if command == "phase":
        try:
            return phasecmd.run(args)
        except BrokenPipeError:
            return 0
        except Exception:
            traceback.print_exc(file=sys.stderr)
            print("learn: an internal fault; the detail is on standard error", file=sys.stderr)
            return 1
    try:
        if command == "describe":
            _emit(dumps(describe.build()) if as_json else _describe_text(describe.build()))
            return 0
        if command == "scenarios":
            from . import scenarios
            document, code = scenarios.answer(scenarios.run_all())
            if as_json:
                _emit(dumps(document))
            elif document["ok"]:
                _emit(text_of(document))
            else:
                for said in [document["error"]["message"], *document["error"]["problems"]]:
                    print(f"learn: {said}", file=sys.stderr)
            return code
        overlay = context.load(context.resolve(args.context, os.environ))
        private = args.data is not None or overlay.used
        try:
            library = serve.Library(args.data if args.data is not None else DATA, private)
        except store.DataFolderError as error:
            return _fail(command, "bad-input", str(error), as_json, private)
        extra = list(overlay.notes)
        if command == "catalogue":
            document, incomplete = catalogue.build(library)
            _emit(dumps(document) if as_json else "".join(f"{row['id']}  {row['kind']}  {row['status']}  {row['title']}\n"
                                                          for row in document["items"]))
            for note in library.folder_notes() + extra:
                print(f"learn: note: {note}", file=sys.stderr)
            return 3 if incomplete or overlay.problem else 0
        if command == "check":
            document, code = checkcmd.run(args.data if args.data is not None else DATA,
                                          args.catalogue + overlay.paths_not_in(snapshot.load(args.catalogue)), private)
            if document["ok"]:
                contract.add_notes(document, extra)
                code = 3 if code == 0 and overlay.problem else code
            if as_json:
                _emit(dumps(document))
            elif document["ok"]:
                _emit(text_of(document))
            else:
                for said in [document["error"]["message"], *document["error"]["problems"]]:
                    print(f"learn: {said}", file=sys.stderr)
            return code
        snaps = snapshot.load(getattr(args, "catalogue", []) or [])
        overlay.add_snapshots(snaps)
        snaps.problem = snaps.problem or False
        if command in ("intake", "analyse", "propose", "accept", "reject"):
            if command == "intake":
                document, code = intake.run(library, args.data, args.files, args.severity, args.priority, args.date)
            elif command == "analyse":
                document, code = analyse.run(library, args.data, args.by, args.date)
            elif command in ("accept", "reject"):
                document, code = decide.run(library, args.data, command, args.id, args.by, args.date,
                                            getattr(args, "reason", None), getattr(args, "verification_seen", False),
                                            overlay=overlay)
            else:
                document, code = propose.run(library, args.data, args.id, args.item, snaps, args.verification_observable,
                                             args.verification_expected, args.replaces, args.date)
            if document["ok"]:
                contract.add_notes(document, extra)
                code = 3 if code == 0 and overlay.problem else code
            if as_json:
                _emit(dumps(document))
            elif document["ok"]:
                _emit(text_of(document))
            else:
                for said in [document["error"]["message"], *document["error"]["problems"]]:
                    print(f"learn: {said}", file=sys.stderr)
            return code
        arguments = {"id": getattr(args, "id", None), "section": getattr(args, "section", None),
                     "phase": getattr(args, "phase", None), "library": getattr(args, "library", None),
                     "state": getattr(args, "state", None), "query": getattr(args, "query", None),
                     "limit": _limit(getattr(args, "limit", None))}
        document, code = serve.run(library, command, snaps=snaps, **arguments)
        if document["ok"]:
            contract.add_notes(document, extra)
            code = 3 if code == 0 and overlay.problem else code
        if as_json:
            _emit(dumps(document))
        elif document["ok"]:
            _emit(text_of(document))
        else:
            message = document["error"]["message"]
            print(f"learn: {message}", file=sys.stderr)
        return code
    except BrokenPipeError:
        return 0
    except Exception:
        # whatever it is, no traceback reaches standard output: the detail is on standard error only
        traceback.print_exc(file=sys.stderr)
        return _fail(command, "internal", "an internal fault; the detail is on standard error", as_json)


def _describe_text(found):
    lines = [f"{found['library']} {found['version']}: {found['title']}", "commands:"]
    lines += [f"  {' '.join(command['example'])}" for command in found["commands"]]
    return "\n".join(lines) + "\n"
