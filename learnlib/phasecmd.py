"""The `phase` verb of the command line (contract 17.2): the arguments, the exit codes and what is printed."""

import os
import sys

from . import context, phase
from .spine import REGISTRY, inputs, phasedoc, records
from .spine.canon import canonical
from .spine.text import is_time


def say(message):
    print(f"learn: {message}", file=sys.stderr)


def read_all(paths):
    """The inputs, each read on its own so that no one input can stop the others: the spine's reader is HUB's, and it lets a lone
    surrogate in a record reach the hash (UnicodeEncodeError). An input that cannot be read is an unused row with a fault."""
    found = []
    for path in paths:
        try:
            found.append(inputs.read_input(path, REGISTRY))
        except Exception:
            found.append(inputs._unused(os.path.basename(os.fspath(path)) or "input", "cannot be read"))
    return inputs.Loaded(found, REGISTRY)


def document(paths, case, made_at, token=None):
    """(the sealed data, the Markdown text) for some inputs: the whole document, or the view for one module."""
    loaded = read_all(paths)
    data, cuts = phasedoc.prepare(phase.build(loaded, case, made_at))
    if token is not None:
        data, cuts = phasedoc.prepare(phase.narrow_to(data, token))
    return data, phasedoc.render(data)


def run(args, environ=None):
    """The exit code of `learn phase`."""
    environ = os.environ if environ is None else environ
    if args.made_at is not None and not is_time(args.made_at):
        say("--made-at must be a real UTC time, YYYY-MM-DDTHH:MM:SSZ")
        return 2
    if args.out is not None and args.made_at is None:
        say("--out needs --made-at: the file is named for the time it was made")
        return 2
    token = None
    if args.for_ is not None:
        token = phase.library_of(args.for_)
        if token is None:
            say("--for names no module of the registry")
            return 2
        if args.out is not None:
            say("--for makes a view for one module, not a case document: it is printed, never written with --out")
            return 2
    gone = inputs.missing([*args.inputs, *args.catalogue])
    if gone:
        say("an input does not exist")
        return 2
    overlay = context.load(context.resolve(args.context, environ))
    paths = [*args.inputs, *args.catalogue, *overlay.paths_not_in_labels({})]
    for note in overlay.notes:
        say(f"note: {note}")
    data, text = document(paths, args.case, args.made_at, token)
    code = phasedoc.exit_code(data)
    if args.out is not None:
        try:
            name = phasedoc.write(args.out, phase.TOKEN, args.made_at, text)
        except FileExistsError:
            say("the file exists and is never written over")
            return 1
        except (FileNotFoundError, NotADirectoryError):
            say("the folder to write into does not exist")
            return 2
        if not args.json:
            print(name)
    if args.json:
        sys.stdout.write(canonical(data).decode("utf-8") + "\n")
    elif args.out is None:
        sys.stdout.write(text)
    return code


def form(kind, args):
    """`learn outcome new` and `learn issue new`: the blank form of the record, in TOML, with what is known filled in. The form is
    the spine's (HUB's `records.form`); nothing is written."""
    if (args.library is None) != (args.item is None):
        say("name both the library and the item, or neither")
        return 2
    if args.library is not None and phase.library_of(args.library) is None:
        say("the library is not a module of the registry")
        return 2
    library = phase.library_of(args.library) if args.library else ""
    try:
        text = records.form(kind, library=library, id=args.item or "", sha256=args.sha256, document=args.document, phase=args.phase)
    except (ValueError, TypeError):
        say("the form cannot be made")
        return 1
    sys.stdout.write(text)
    return 0


MAX_OBJECTS = 100


def from_objects(objects, case=None, made_at=None, token=None):
    """(the sealed data, the text) for documents handed in as objects (the MCP tool): each object is written to a folder of its
    own, as a file, and read exactly as a file would be, so that nothing is read differently. A phase document is an object of
    the data of a document; a record is an object with a `schema`. The folder is removed by its exact path."""
    import json
    import shutil
    import tempfile
    from pathlib import Path
    folder = Path(tempfile.mkdtemp(prefix="learn-phase-"))
    try:
        paths = []
        for number, value in enumerate(objects[:MAX_OBJECTS], 1):
            if isinstance(value, dict) and value.get("schema") == phasedoc.SCHEMA:
                path = folder / f"document-{number:03d}.md"
                try:
                    path.write_text(phasedoc.render(value), encoding="utf-8")
                except (ValueError, TypeError, KeyError, AttributeError):
                    path = folder / f"document-{number:03d}.json"      # not a document: read, and set aside as unusable
                    path.write_text(json.dumps(value, default=str), encoding="utf-8")
            else:
                path = folder / f"record-{number:03d}.json"
                try:
                    path.write_text(json.dumps(value, allow_nan=False), encoding="utf-8")
                except (ValueError, TypeError, RecursionError):
                    path.write_text("null", encoding="utf-8")
            paths.append(path)
        return document(paths, case, made_at, token)
    finally:
        shutil.rmtree(folder, ignore_errors=True)
