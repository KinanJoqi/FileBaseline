import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from baseline import diff, read_manifest
from .reconcile import reconcile
from .store import check_store, labels, lookup, open_store, remember


def main():
    parser = argparse.ArgumentParser(description="Review local FileBaseline manifests across releases")
    parser.add_argument("--db", required=True)
    sub = parser.add_subparsers(dest="command", required=True)
    save = sub.add_parser("remember")
    save.add_argument("label")
    save.add_argument("manifest", type=Path)
    sub.add_parser("list")
    sub.add_parser("verify")
    compare = sub.add_parser("diff")
    compare.add_argument("before")
    compare.add_argument("after")
    review = sub.add_parser("review")
    for field in ("base", "planned", "observed"):
        review.add_argument(field)
    args = parser.parse_args()
    code = 0
    try:
        with closing(open_store(args.db)) as db:
            if args.command == "remember":
                result = remember(db, args.label, read_manifest(args.manifest))
            elif args.command == "list":
                result = labels(db)
            elif args.command == "verify":
                result = check_store(db)
                code = int(any(result.values()))
            elif args.command == "diff":
                result = diff(lookup(db, args.before), lookup(db, args.after))
                code = int(any(result.values()))
            else:
                result = reconcile(*(lookup(db, x) for x in (args.base, args.planned, args.observed)))
                code = int(result["needs_review"])
            print(json.dumps(result, indent=2))
    except (OSError, sqlite3.Error, ValueError) as exc:
        print(exc, file=sys.stderr)
        return 2
    return code


if __name__ == "__main__":
    raise SystemExit(main())
