"""The learn command."""

import argparse
import sys


class Parser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def main(argv=None):
    parser = Parser(prog="learn", description="Lessons learned: records and plans only; nothing here acts.")
    parser.add_argument("command")
    try:
        parser.parse_args(argv if argv is not None else sys.argv[1:])
    except ValueError:
        print("learn: the command line cannot be read", file=sys.stderr)
        return 2
    print("learn: that command is not built", file=sys.stderr)
    return 2
