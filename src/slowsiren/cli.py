"""Command line: slowsiren calls.csv --stage dispatch=created:assigned --stage drive=assigned:arrived --before 2019 --after 2026"""
from __future__ import annotations

import argparse
import json
import math
import sys

from . import __version__
from .core import Stage, load, split


def _stage(text: str) -> Stage:
    name, eq, rest = text.partition("=")
    start, colon, end = rest.partition(":")
    if not (name and eq and start and colon and end):
        raise argparse.ArgumentTypeError(f"'{text}' should look like drive=assigned:arrived")
    return Stage(name, start, end)


def _period(text: str):
    if ".." in text:
        a, b = text.split("..", 1)
        return a, b
    if not text.isdigit():
        raise argparse.ArgumentTypeError(f"'{text}' should be a year such as 2019 or a range such as 2019-01-01..2019-07-01")
    return int(text)


def _clean(x):
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    return None if isinstance(x, float) and not math.isfinite(x) else x


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="slowsiren", description="Split a change in response time between two periods into stages and case mix.")
    p.add_argument("csv")
    p.add_argument("--stage", action="append", type=_stage, required=True, metavar="NAME=START:END", help="one leg of the response, in order, repeat for each leg")
    p.add_argument("--before", type=_period, required=True, help="year, or START..END with an open end")
    p.add_argument("--after", type=_period, required=True)
    p.add_argument("--by", default="", help="comma separated columns that define like for like, hour and weekend are built in")
    p.add_argument("--where", action="append", default=[], metavar="COLUMN=VALUE", help="keep rows with this value, repeat to narrow further")
    p.add_argument("--late", type=float, default=480, help="seconds after which an arrival counts as late (default 480)")
    p.add_argument("--reps", type=int, default=400, help="bootstrap samples (default 400)")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--json", action="store_true")
    p.add_argument("--version", action="version", version=__version__)
    a = p.parse_args(argv)
    try:
        df = load(a.csv, a.stage)
        for w in a.where:
            c, eq, v = w.partition("=")
            if not eq or c not in df.columns:
                raise KeyError(f"--where needs COLUMN=VALUE with a column from the file, got '{w}'")
            df = df[df[c].astype(str) == v]
        r = split(df, a.stage, a.before, a.after, by=[c for c in a.by.split(",") if c], late=a.late, reps=a.reps, seed=a.seed)
    except (KeyError, ValueError, OSError) as e:
        print(f"slowsiren: {e.args[0] if isinstance(e, KeyError) else e}", file=sys.stderr)
        return 2
    print(json.dumps(_clean(r.to_dict()), indent=2) if a.json else r)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
