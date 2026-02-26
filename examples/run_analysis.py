"""Run the complete ghost asset detection pipeline.

Loads data, detects ghost assets, classifies discrepancies,
calculates financial impact, and generates a report.
"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.contract_impact import generate_full_impact_analysis
from src.discrepancy_classifier import (
    classify_discrepancies,
    get_category_summary,
)
from src.ghost_detector import detect_ghost_assets
from src.inventory_loader import load_all_data
from src.report import generate_report


def main() -> None:
    """Execute the full ghost asset detection pipeline."""
    project_root = Path(__file__).resolve().parent.parent
    data_dir = project_root / "data" / "sample_data"
    output_dir = project_root / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    reference_date = datetime(2024, 12, 15)

    print("=" * 60)
    print("GHOST ASSET DETECTION ANALYSIS")
    print("=" * 60)
    print()

    print("Loading data...")
    inventory_df, contracts_df, work_orders_df, census_df, quality = (
        load_all_data(data_dir)
    )
    print(f"  Equipment inventory: {len(inventory_df):,} assets")
    print(f"  Service contracts: {len(contracts_df):,} records")
    print(f"  Work orders: {len(work_orders_df):,} records")
    print(f"  Department census: {len(census_df):,} departments")
    print()

    for q in quality:
        if q["rows_with_issues"] > 0:
            print(
                f"  Data quality - {q['source']}:"
                f" {q['rows_with_issues']} rows with issues"
            )

    print("Running ghost asset detection...")
    detection_df = detect_ghost_assets(
        inventory_df,
        work_orders_df,
        contracts_df,
        census_df,
        reference_date,
    )

    ghost_count = (
        detection_df["classification"] == "Ghost"
    ).sum()
    suspect_count = (
        detection_df["classification"] == "Suspect"
    ).sum()
    clean_count = (
        detection_df["classification"] == "Clean"
    ).sum()
    total = len(detection_df)
    ghost_pct = round(ghost_count / total * 100, 1)

    print(f"  Ghost assets: {ghost_count:,} ({ghost_pct}%)")
    print(f"  Suspect assets: {suspect_count:,}")
    print(f"  Clean assets: {clean_count:,}")
    print()

    print("Classifying discrepancies...")
    classified_df = classify_discrepancies(
        detection_df, reference_date
    )
    category_summary = get_category_summary(classified_df)

    if len(category_summary) > 0:
        print("  Classification breakdown:")
        for _, row in category_summary.iterrows():
            print(
                f"    {row['category']}: {row['count']}"
                f" ({row['percentage']}%)"
            )
    print()

    print("Calculating financial impact...")
    impact = generate_full_impact_analysis(
        classified_df, contracts_df
    )

    rs = impact["right_sizing"]
    print(
        f"  Current annual contract value:"
        f" ${rs['current_annual_total']:,.2f}"
    )
    print(
        f"  Annual cost on ghost assets:"
        f" ${rs['annual_savings']:,.2f}"
    )
    print(
        f"  Projected savings:"
        f" ${rs['annual_savings']:,.2f}"
        f" ({rs['pct_reduction']}% reduction)"
    )
    print()

    dept_analysis = (
        classified_df.groupby("department")
        .agg(
            total=("asset_id", "count"),
            ghosts=(
                "classification",
                lambda x: (x == "Ghost").sum(),
            ),
        )
        .reset_index()
    )
    dept_analysis["ghost_pct"] = (
        (dept_analysis["ghosts"] / dept_analysis["total"] * 100)
        .round(1)
    )
    dept_analysis = dept_analysis.sort_values(
        "ghosts", ascending=False
    )

    print("Top 5 departments by ghost count:")
    for _, row in dept_analysis.head(5).iterrows():
        print(
            f"  {row['department']}: {row['ghosts']} ghosts"
            f" ({row['ghost_pct']}% of dept inventory)"
        )
    print()

    print("Generating report...")
    report_path = generate_report(
        classified_df,
        contracts_df,
        impact,
        output_dir,
        reference_date,
    )
    print(f"  Report saved to: {report_path}")
    print()
    print("=" * 60)
    print("ANALYSIS COMPLETE")
    print("=" * 60)


if __name__ == "__main__":
    main()
