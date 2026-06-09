#!/usr/bin/env python3
import argparse
import logging
import sys

from scix_grabber.grab import grab


def parse_args():
    parser = argparse.ArgumentParser(
        prog="scix-grabber",
        description="Search SciX/ADS for papers by keyword and generate a summarized report.",
    )
    parser.add_argument(
        "--keyword", "-k", required=True,
        help="Keyword to search for in abstract and title.",
    )
    parser.add_argument(
        "--max-results", "-m", type=int, default=None,
        help="Maximum number of papers to retrieve (default: all).",
    )
    parser.add_argument(
        "--output", "-o", type=str, default=None,
        help="Output .txt file path (default: output/<keyword>.txt).",
    )
    parser.add_argument(
        "--config", "-c", type=str, default=None,
        help="Path to config.yaml (default: looks in current dir then package dir).",
    )
    parser.add_argument(
        "--sort", "-s",
        choices=["relevance", "date_new", "date_old", "citations", "citations_asc", "reads", "reads_asc"],
        default="relevance",
        help="Sort order for results (default: relevance).",
    )
    parser.add_argument(
        "--verbose", "-v", action="store_true",
        help="Enable debug logging.",
    )
    return parser.parse_args()


def main():
    args = parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )

    try:
        result = grab(
            keyword=args.keyword,
            output=args.output,
            config_path=args.config,
            max_results=args.max_results,
            sort_by=args.sort,
            verbose=args.verbose,
        )
    except ValueError as exc:
        print(f"Error: {exc}")
        sys.exit(1)

    if result["new_count"] == 0:
        if result["total_count"] > 0:
            print("No new papers found. Existing file is up to date.")
        else:
            print("No papers found matching the keyword.")
    else:
        print(f"\nReport written to: {result['output_path']}")
