#!/usr/bin/env python3
"""Validate the public CRE integration hub without network access."""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

PUBLIC_FIELDS = {
    "address",
    "also_listed_on",
    "asking_amount_usd",
    "asking_price_or_rent",
    "asset_class",
    "broker_company",
    "broker_company_website",
    "broker_email",
    "broker_license_numbers",
    "broker_name",
    "broker_phone",
    "broker_profile_url",
    "building_size_sqft",
    "cap_rate",
    "change_detected_at",
    "change_type",
    "city",
    "country",
    "currency",
    "days_on_market",
    "estimated_annual_rent",
    "estimated_monthly_rent",
    "first_seen_at",
    "is_cross_listed",
    "last_seen_at",
    "listing_url",
    "lot_size_acres",
    "lot_size_sqft",
    "market",
    "noi",
    "previous_asking_amount_usd",
    "previous_status",
    "price_per_sqft",
    "price_per_unit",
    "rent_per_sqft_per_year",
    "scraped_at",
    "source",
    "source_listing_id",
    "state",
    "status",
    "sub_type",
    "total_available_sqft",
    "transaction_type",
    "units",
    "year_built",
    "zip",
}

DEPRECATED_FIELDS = {
    "address_full",
    "asking_price_usd",
    "cap_rate_normalized",
    "cap_rate_source",
    "enrichment_status",
    "noi_source",
    "noi_usd",
    "sqft",
}

TEXT_GLOBS = ("*.md", "*.py", "*.mjs", "*.html")


def public_text_files() -> list[Path]:
    files: list[Path] = []
    for pattern in TEXT_GLOBS:
        files.extend(ROOT.rglob(pattern))
    return sorted(
        path
        for path in files
        if ".git" not in path.parts and path.resolve() != Path(__file__).resolve()
    )


def validate_readme() -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    required = (
        "# LoopNet Scraper + Crexi Scraper API Examples",
        "does not contain the private Actor source code",
        "assets/cre-market-file-workflow-final.png",
        "## LoopNet scraper API example",
        "## Crexi scraper API example",
    )
    missing = [value for value in required if value not in readme]
    assert not missing, f"README is missing required discovery copy: {missing}"


def validate_deprecated_fields() -> None:
    violations: list[str] = []
    for path in public_text_files():
        content = path.read_text(encoding="utf-8")
        for field in sorted(DEPRECATED_FIELDS):
            pattern = rf"(?<![A-Za-z0-9_]){re.escape(field)}(?![A-Za-z0-9_])"
            if re.search(pattern, content):
                violations.append(f"{path.relative_to(ROOT)}: {field}")
    assert not violations, "Deprecated public fields remain:\n" + "\n".join(violations)


def validate_samples() -> None:
    json_path = ROOT / "sample-data" / "example-output.json"
    rows = json.loads(json_path.read_text(encoding="utf-8"))
    assert isinstance(rows, list) and rows, "JSON sample must contain rows"
    json_fields = {key for row in rows for key in row}
    unknown_json = json_fields - PUBLIC_FIELDS
    assert not unknown_json, f"Unknown JSON sample fields: {sorted(unknown_json)}"
    invalid_cells = [
        f"row {index}: {key}"
        for index, row in enumerate(rows, start=1)
        for key, value in row.items()
        if value is None or isinstance(value, (list, dict))
    ]
    assert not invalid_cells, (
        "JSON sample cells must match the flat public dataset contract:\n"
        + "\n".join(invalid_cells)
    )
    assert rows[1]["cap_rate"] == "not public"
    assert rows[1]["noi"] == "not public"

    csv_path = ROOT / "sample-data" / "dallas-market-file-sample.csv"
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        assert reader.fieldnames, "CSV sample must contain a header"
        unknown_csv = set(reader.fieldnames) - PUBLIC_FIELDS
        assert not unknown_csv, f"Unknown CSV sample fields: {sorted(unknown_csv)}"
        csv_rows = list(reader)
        assert csv_rows, "CSV sample must contain at least one row"
        assert csv_rows[1]["cap_rate"] == "not public"
        assert csv_rows[1]["noi"] == "not public"


def validate_asset() -> None:
    asset = ROOT / "assets" / "cre-market-file-workflow-final.png"
    assert asset.is_file() and asset.stat().st_size > 0, "Final README asset is missing"


def main() -> None:
    validate_readme()
    validate_deprecated_fields()
    validate_samples()
    validate_asset()
    print("Public hub validation passed.")


if __name__ == "__main__":
    main()
