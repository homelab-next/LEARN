"""Text from anywhere is held to one printable line, with a limit, before anything else is done with it (design 7.1, 7.2).

`screen` is the hook of the danger screen (design 7.3, task 7): it is the identity until that task is built, so nothing is
withheld yet. Every text that comes from a record goes through `shown`, so the screen has one place to be put.
"""

import hashlib
import re
import unicodedata

from .model import TEXT_CAP

TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._:-]{0,99}")
_FORM = re.compile(r"x-[0-9a-f]{16}")


def record_id(prefix):
    """The pattern of the IDs of a kind: `LRN-` and four digits or more (design 10, L01 to L04)."""
    return re.compile(prefix + r"-[0-9]{4,}")


def _fold(value):
    return " ".join(value.split())


def one_line(value, cap=TEXT_CAP):
    """(one printable line, whether it was cut). A value that is not a text gives ("", False).

    The order: NFKC; the format characters (category Cf) out first, so a zero-width character hides nothing; white space
    (tab and line feed too) folded to one space; the other control characters and lone surrogates out; white space folded
    again, so no removal leaves two spaces; stripped; then cut at cap exactly there (a space the cut leaves at the end is
    kept). The cap is of characters of the folded line.
    """
    if not isinstance(value, str):
        return "", False
    value = unicodedata.normalize("NFKC", value)
    value = _fold("".join(c for c in value if unicodedata.category(c) != "Cf"))
    line = _fold("".join(c for c in value if unicodedata.category(c) not in ("Cc", "Cs")))
    return (line, False) if len(line) <= cap else (line[:cap], True)


def fold(value):
    """One line of lower case with nothing hidden in it, for matching and for keys: spacing and case hide nothing."""
    return one_line(value, cap=10 ** 9)[0].casefold()


def screen(line):
    """The danger screen of design 7.3: the hook. Task 7 puts the classes here; until then it is the identity."""
    return line


def shown(value, cap=TEXT_CAP):
    """(the text as it may be shown, whether it was cut): one line, cut, then screened."""
    line, cut = one_line(value, cap)
    return screen(line), cut


def safe_id(value):
    """An ID or a target of an input as part of one of ours: itself when it is plainly a token, else `x-` and the first 16
    hex digits of the SHA-256 of its text, so the same text is always the same and two texts that differ in a hidden
    character are two."""
    given = value if isinstance(value, str) else repr(value)
    if TOKEN.fullmatch(given) and not _FORM.fullmatch(given):
        return given
    return "x-" + hashlib.sha256(given.encode("utf-8", "surrogatepass")).hexdigest()[:16]
