"""INTERVIEW-X command-line interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from interview_x.io.bundle import validate_bundle
from interview_x.taxonomy.loader import load_taxonomy_files

__version__ = "0.1.0"


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="interview-x",
        description="INTERVIEW-X interview dataset research and validation tools.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"INTERVIEW-X {__version__}",
    )

    commands = parser.add_subparsers(dest="command", required=True)

    taxonomy_parser = commands.add_parser(
        "validate-taxonomy",
        help="Validate the core taxonomy and India profile.",
    )
    taxonomy_parser.add_argument(
        "--repository-root",
        type=Path,
        default=Path.cwd(),
    )

    bundle_parser = commands.add_parser(
        "validate-bundle",
        help="Validate an INTERVIEW-X dataset bundle.",
    )
    bundle_parser.add_argument("bundle_path", type=Path)
    bundle_parser.add_argument(
        "--repository-root",
        type=Path,
        default=Path.cwd(),
    )

    args = parser.parse_args()

    try:
        if args.command == "validate-taxonomy":
            taxonomy, india = load_taxonomy_files(args.repository_root)

            print("INTERVIEW-X taxonomy validation passed")
            print(f"Core taxonomy: {taxonomy.taxonomy_id} v{taxonomy.taxonomy_version}")
            print(f"Question formats: {len(taxonomy.question_formats)}")
            print(f"Competency families: {len(taxonomy.competency_families)}")
            print(f"India profile: {india.country.name} ({india.country.iso_alpha2})")
            print(
                "NSQF levels: "
                f"{india.qualification_framework.levels.minimum}-"
                f"{india.qualification_framework.levels.maximum}"
            )

        elif args.command == "validate-bundle":
            report = validate_bundle(
                bundle_dir=args.bundle_path,
                repository_root=args.repository_root,
            )
            print("INTERVIEW-X bundle validation passed")
            print(json.dumps(report, indent=2))

    except (OSError, ValueError, TypeError) as exc:
        parser.exit(1, f"INTERVIEW-X validation failed: {exc}\n")
