"""Validate all INTERVIEW-X taxonomy files."""

from pathlib import Path

from interview_x.taxonomy.loader import load_taxonomy_files


def main() -> None:
    repository_root = Path(__file__).resolve().parents[1]

    taxonomy, india = load_taxonomy_files(repository_root)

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


if __name__ == "__main__":
    main()
