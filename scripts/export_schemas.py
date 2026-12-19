"""Export INTERVIEW-X JSON Schema contracts."""

from pathlib import Path

from interview_x.schemas.export import export_json_schemas


def main() -> None:
    repository_root = Path(__file__).resolve().parents[1]
    output_dir = repository_root / "schemas" / "json"

    exported = export_json_schemas(output_dir)

    print(f"Exported {len(exported)} JSON Schemas:")
    for path in exported:
        print(f"  {path.relative_to(repository_root)}")


if __name__ == "__main__":
    main()
