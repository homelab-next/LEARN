"""The vendored spine of the phase-document contract (family contract part 17): HUB's `phasedoc.py`, `records.py` and
`inputs.py`, with the four small parts they stand on (`canon.py`, `text.py`, `danger.py`, `registry.py`) and the registry data,
copied byte for byte. Every import in them is relative, so no import path had to change. `tests/test_spine.py` holds each file
equal to HUB's where HUB sits beside this repository.

The one thing this file does is say which registry the spine reads. HUB's registry does not yet list the `eval-ledger/1`
record, the `improvement/1` record, or the item kinds `lead` and `look` of LEARN, so a ledger would be set aside as a schema
nobody lists. The registry the spine uses is HUB's data plus those four additions, made here in code so that the copy of the
data stays HUB's.
"""

from . import registry

EXTRA_SCHEMAS = {"learn": ("improvement/1",), "eval": ("eval-ledger/1",)}
EXTRA_KINDS = {"learn": {"lead": "LED-[0-9]{4,}", "look": "LOK-[0-9]{4,}"}}


def extended(base=None):
    """HUB's registry with the additions above."""
    base = base or registry.load()
    modules = []
    for module in base.modules.values():
        module = dict(module)
        token = module["token"]
        module["schemas"] = sorted({*module["schemas"], *EXTRA_SCHEMAS.get(token, ())})
        module["kinds"] = {**module["kinds"], **EXTRA_KINDS.get(token, {})}
        modules.append(module)
    return registry.Registry(modules)


REGISTRY = extended()
registry._default = REGISTRY
