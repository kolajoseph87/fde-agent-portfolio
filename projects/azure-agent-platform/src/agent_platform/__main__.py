"""Command line.

    python -m agent_platform check <snapshot folder> [--save report.json]
    python -m agent_platform compare <before.json> <after.json>
    python -m agent_platform names <subscription id>

Exit code 1 means at least one check failed (or a regression was found), so CI and scripts can stop.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from agent_platform import compare as cmp
from agent_platform import names, report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agent_platform")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_check = sub.add_parser("check", help="check a snapshot folder")
    p_check.add_argument("folder", type=Path)
    p_check.add_argument("--save", type=Path, help="also save the findings as JSON")

    p_cmp = sub.add_parser("compare", help="compare two saved reports")
    p_cmp.add_argument("before", type=Path)
    p_cmp.add_argument("after", type=Path)

    p_names = sub.add_parser("names", help="show the platform names for a subscription id")
    p_names.add_argument("subscription_id")

    args = parser.parse_args(argv)

    if args.cmd == "check":
        findings = report.run_all(args.folder)
        print(report.render(findings))
        if args.save:
            report.save(findings, args.save)
            print(f"Saved: {args.save}")
        return 0 if all(f.ok for f in findings) else 1

    if args.cmd == "compare":
        c = cmp.compare(report.read_saved(args.before), report.read_saved(args.after))
        print(cmp.render(c))
        return 1 if c.regressed else 0

    sid = args.subscription_id
    print(f"resource group : {names.RESOURCE_GROUP}")
    print(f"registry       : {names.registry_name(sid)}")
    print(f"key vault      : {names.vault_name(sid)}")
    print(f"environment    : {names.ENVIRONMENT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
