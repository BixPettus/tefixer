"""Command line interface for TEFixer."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from .io import read_points_from_file
from .library import load_library
from .match import rank_matches


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="tefixer",
        description="Rank aerofoil library matches by geometric similarity.",
    )
    parser.add_argument("--input", required=True, help="Path to DAT/coordinate file")
    parser.add_argument(
        "--library",
        required=True,
        help="Library source: path to .sqlite/.dat/folder, or built-in (e.g. builtin:naca4-basic)",
    )
    parser.add_argument("--topk", type=int, default=10, help="Number of ranked matches to output")
    parser.add_argument("--output", required=True, help="Path to output JSON file")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.topk < 1:
        parser.error("--topk must be >= 1")

    input_path = Path(args.input)
    output_path = Path(args.output)

    query_name, query_points = read_points_from_file(input_path)
    library_entries = load_library(args.library)
    result = rank_matches(query_points, library_entries, topk=int(args.topk))

    payload = {
        "tool": "TEFixer",
        "query": {
            "name": query_name,
            "input_path": str(input_path),
            "point_count": len(query_points),
        },
        "library": {
            "source": args.library,
            "effective_entry_count": result["library_size"],
        },
        "topk": int(args.topk),
        "ranked_matches": result["ranked_matches"],
    }

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    top = payload["ranked_matches"][0]
    print(
        f"Top match: {top['name']} ({top['key']}) score={top['score']:.6f} similarity={top['similarity']:.6f}"
    )
    print(f"Wrote {output_path}")
    return 0
