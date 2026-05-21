from __future__ import annotations

import argparse
import json

from .pipeline import refresh_month
from .storage import analytics_summary, list_articles


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Trend News AI data commands")
    subparsers = parser.add_subparsers(dest="command", required=True)

    refresh = subparsers.add_parser("refresh", help="Fetch and store monthly AI news")
    refresh.add_argument("--month", help="Month in YYYY-MM format", default=None)

    summary = subparsers.add_parser("summary", help="Print analytics summary")
    summary.add_argument("--month", help="Month in YYYY-MM format", default=None)

    list_cmd = subparsers.add_parser("list", help="Print stored articles")
    list_cmd.add_argument("--month", help="Month in YYYY-MM format", default=None)
    list_cmd.add_argument("--company", help="Company filter", default=None)
    list_cmd.add_argument("--limit", type=int, default=20)

    return parser


def main() -> None:
    args = build_parser().parse_args()

    if args.command == "refresh":
        result = refresh_month(month=args.month)
        print(json.dumps(result.__dict__, indent=2, default=list))
        return

    if args.command == "summary":
        print(json.dumps(analytics_summary(month=args.month), indent=2))
        return

    if args.command == "list":
        payload = list_articles(month=args.month, company=args.company, limit=args.limit)
        print(json.dumps(payload, indent=2))
        return


if __name__ == "__main__":
    main()

