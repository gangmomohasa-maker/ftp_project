"""Command-line interface for paper search."""

from __future__ import annotations

import argparse
import json
from dataclasses import asdict

from paper_search.engine import PaperSearchEngine
from paper_search.settings import Settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Search and enrich academic paper metadata.")
    parser.add_argument("query", help="Natural language, title, DOI, or keyword query")
    parser.add_argument("--settings", default="config/settings.example.json", help="Path to external JSON settings")
    parser.add_argument("--limit", type=int, default=None, help="Maximum number of OpenAlex results")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    engine = PaperSearchEngine(Settings.load(args.settings))
    records = engine.search(args.query, args.limit)
    print(json.dumps([asdict(record) for record in records], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
