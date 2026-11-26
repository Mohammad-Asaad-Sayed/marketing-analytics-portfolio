"""Run the complete Marketing Analytics pipeline end to end.

Usage:
    python python/run_pipeline.py
    python python/run_pipeline.py --only database enrich
"""
from __future__ import annotations

import argparse

import build_database
import customer_reviews_enrichment
import export_powerbi
import generate_dashboard_data
import generate_presentation
import validate

STEPS = {
    "database": build_database.main,
    "enrich": customer_reviews_enrichment.main,
    "export": export_powerbi.main,
    "dashboard": generate_dashboard_data.main,
    "presentation": generate_presentation.main,
    "validate": validate.main,
}


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", nargs="+", choices=STEPS, help="run selected steps only")
    args = parser.parse_args(argv)

    selected = args.only or list(STEPS)
    for name in selected:
        print(f"\n=== {name} ===")
        STEPS[name]()


if __name__ == "__main__":
    main()
