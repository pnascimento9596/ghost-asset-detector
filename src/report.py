"""Generate professional markdown ghost asset analysis report.

Produces a comprehensive report covering executive summary,
methodology, findings, financial impact, and recommendations
saved to the output directory.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import pandas as pd

from src.discrepancy_classifier import get_category_summary


def generate_report(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
    impact_analysis: dict[str, Any],
    output_path: Path,
    reference_date: datetime | None = None,
) -> Path:
    """Generate the full ghost asset analysis report.

    Args:
        classified_df: DataFrame with classification and
            discrepancy_category columns.
        contracts_df: Service contract coverage DataFrame.
        impact_analysis: Output from generate_full_impact_analysis().
        output_path: Directory to save the report.
        reference_date: Analysis date. Defaults to 2024-12-15.

    Returns:
        Path to the generated report file.
    """
    if reference_date is None:
        reference_date = datetime(2024, 12, 15)

    report_file = output_path / "ghost_asset_report.md"
    sections = [
        _executive_summary(
            classified_df, impact_analysis, reference_date
        ),
        _methodology(),
        _ghost_summary_by_classification(classified_df),
        _top_ghost_assets(classified_df, contracts_df),
        _department_analysis(classified_df, contracts_df),
        _vendor_impact(impact_analysis),
        _equipment_type_analysis(classified_df, impact_analysis),
        _recommendations(impact_analysis),
        _appendix(),
    ]

    report_content = "\n\n".join(sections)
    report_file.write_text(report_content)

    return report_file


def _format_currency(value: float) -> str:
    """Format a number as currency.

    Args:
        value: Numeric value to format.

    Returns:
        Formatted currency string.
    """
    if value >= 1_000_000:
        return f"${value:,.0f}"
    return f"${value:,.2f}"


def _executive_summary(
    classified_df: pd.DataFrame,
    impact_analysis: dict[str, Any],
    reference_date: datetime,
) -> str:
    """Generate the executive summary section.

    Args:
        classified_df: Classified asset DataFrame.
        impact_analysis: Financial impact analysis results.
        reference_date: Analysis reference date.

    Returns:
        Markdown string for the executive summary.
    """
    total = len(classified_df)
    ghosts = len(
        classified_df[classified_df["classification"] == "Ghost"]
    )
    suspects = len(
        classified_df[classified_df["classification"] == "Suspect"]
    )
    ghost_pct = round(ghosts / total * 100, 1) if total > 0 else 0

    rs = impact_analysis["right_sizing"]
    ghost_cost = rs["annual_savings"]
    projected_savings = rs["annual_savings"]
    pct_reduction = rs["pct_reduction"]

    return f"""# Ghost Asset Detection Report

## Executive Summary

| Metric | Value |
|--------|-------|
| Total Equipment Inventory | {total:,} assets |
| Ghost Assets Identified | {ghosts:,} ({ghost_pct}% of inventory) |
| Suspect Assets Requiring Verification | {suspects:,} |
| Annual Service Contract Spend on Ghost Assets | {_format_currency(ghost_cost)} |
| Projected Annual Savings from Contract Right-Sizing | {_format_currency(projected_savings)} ({pct_reduction}% reduction) |
| Analysis Date | {reference_date.strftime('%B %d, %Y')} |
| Data Sources | Equipment Inventory, Service Contracts, Work Order History, Department Census |"""


def _methodology() -> str:
    """Generate the methodology section.

    Returns:
        Markdown string for the methodology section.
    """
    return """## Methodology

### Multi-Signal Detection Approach

This analysis uses a multi-signal detection engine that evaluates each asset against seven independent indicators of ghost status. Rather than relying on any single data point, the engine aggregates evidence across multiple signals to produce a confidence score, reducing false positives while maximizing detection coverage.

### Detection Signals and Weights

| Signal | Weight | Description |
|--------|--------|-------------|
| Status Mismatch | 30 | Asset status is Disposed, Decommissioned, Transferred, or Missing |
| No Work Orders | 25 | No work orders in 18+ months for Active-status equipment |
| Duplicate Serial | 25 | Multiple asset records share the same serial number |
| Past Useful Life | 20 | Acquisition date exceeds useful life + 3 years with no recent PM |
| Department Invalid | 15 | Assigned to a Closed or Relocated department |
| Equipment-Department Mismatch | 10 | Equipment type inconsistent with assigned department |
| No Contract (Critical) | 10 | Critical-risk equipment with no service contract coverage |

### Classification Thresholds

- **Ghost** (confidence >= 60): High confidence the asset does not physically exist or is non-functional. Recommended for immediate removal from inventory and contract scope.
- **Suspect** (confidence 30-59): Moderate evidence of ghost status. Recommended for physical verification audit.
- **Clean** (confidence < 30): No significant indicators of ghost status."""


def _ghost_summary_by_classification(
    classified_df: pd.DataFrame,
) -> str:
    """Generate ghost summary by classification category.

    Args:
        classified_df: Classified asset DataFrame.

    Returns:
        Markdown string for the classification summary.
    """
    category_summary = get_category_summary(classified_df)

    lines = [
        "## Ghost Asset Summary by Classification",
        "",
        "| Category | Count | % of Flagged Assets"
        " | Contract Cost Impact |",
        "|----------|------:|--------------------:"
        "|-------------------:|",
    ]

    if len(category_summary) == 0:
        lines.append(
            "| No ghost or suspect assets detected | - | - | - |"
        )
    else:
        for _, row in category_summary.iterrows():
            lines.append(
                f"| {row['category']} | {row['count']}"
                f" | {row['percentage']}% | - |"
            )

    return "\n".join(lines)


def _top_ghost_assets(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> str:
    """Generate top 50 ghost assets by contract cost impact.

    Args:
        classified_df: Classified asset DataFrame.
        contracts_df: Service contract DataFrame.

    Returns:
        Markdown string for the top ghost assets table.
    """
    ghosts = classified_df[
        classified_df["classification"] == "Ghost"
    ].copy()

    ghost_costs = (
        contracts_df[
            contracts_df["asset_id"].isin(ghosts["asset_id"])
        ]
        .groupby("asset_id")["annual_cost"]
        .sum()
        .reset_index()
    )
    ghost_costs.columns = ["asset_id", "contract_annual_cost"]

    ghosts = ghosts.merge(ghost_costs, on="asset_id", how="left")
    ghosts["contract_annual_cost"] = (
        ghosts["contract_annual_cost"].fillna(0)
    )
    top_50 = ghosts.nlargest(50, "contract_annual_cost")

    lines = [
        "## Top 50 Ghost Assets by Contract Cost Impact",
        "",
        "| Asset ID | Equipment Type | Manufacturer"
        " | Department | Classification | Confidence"
        " | Annual Contract Cost | Triggered Signals |",
        "|----------|---------------|-------------|"
        "------------|----------------|-----------|"
        "---------------------|------------------|",
    ]

    for _, row in top_50.iterrows():
        signals = row["triggered_signals"]
        if isinstance(signals, list):
            signals_str = ", ".join(signals)
        else:
            signals_str = str(signals)

        cost_str = _format_currency(row["contract_annual_cost"])
        lines.append(
            f"| {row['asset_id']}"
            f" | {row['equipment_type']}"
            f" | {row['manufacturer']}"
            f" | {row['department']}"
            f" | {row['discrepancy_category']}"
            f" | {row['confidence_score']}"
            f" | {cost_str}"
            f" | {signals_str} |"
        )

    return "\n".join(lines)


def _department_analysis(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> str:
    """Generate department-level analysis.

    Args:
        classified_df: Classified asset DataFrame.
        contracts_df: Service contract DataFrame.

    Returns:
        Markdown string for the department analysis.
    """
    dept_total = (
        classified_df.groupby("department")
        .size()
        .reset_index(name="total_assets")
    )
    dept_ghosts = (
        classified_df[classified_df["classification"] == "Ghost"]
        .groupby("department")
        .size()
        .reset_index(name="ghost_assets")
    )

    ghost_ids = set(
        classified_df.loc[
            classified_df["classification"] == "Ghost", "asset_id"
        ]
    )
    ghost_contracts = contracts_df[
        contracts_df["asset_id"].isin(ghost_ids)
    ]

    ghost_contract_by_dept = (
        ghost_contracts.merge(
            classified_df[["asset_id", "department"]],
            on="asset_id",
            how="left",
        )
        .groupby("department")["annual_cost"]
        .sum()
        .reset_index(name="contract_cost_impact")
    )

    dept_summary = dept_total.merge(
        dept_ghosts, on="department", how="left"
    )
    dept_summary = dept_summary.merge(
        ghost_contract_by_dept, on="department", how="left"
    )
    dept_summary["ghost_assets"] = (
        dept_summary["ghost_assets"].fillna(0).astype(int)
    )
    dept_summary["contract_cost_impact"] = (
        dept_summary["contract_cost_impact"].fillna(0)
    )
    dept_summary["ghost_pct"] = (
        (
            dept_summary["ghost_assets"]
            / dept_summary["total_assets"]
            * 100
        )
        .fillna(0)
        .round(1)
    )
    dept_summary = dept_summary.sort_values(
        "ghost_assets", ascending=False
    ).reset_index(drop=True)

    lines = [
        "## Department Analysis",
        "",
        "| Department | Total Assets | Ghost Assets"
        " | Ghost % | Contract Cost Impact |",
        "|------------|------------:|-------------:"
        "|--------:|--------------------:|",
    ]

    for _, row in dept_summary.iterrows():
        flag = " **" if row["ghost_pct"] > 30 else ""
        flag_end = "**" if flag else ""
        cost_str = _format_currency(row["contract_cost_impact"])
        lines.append(
            f"| {flag}{row['department']}{flag_end}"
            f" | {row['total_assets']}"
            f" | {row['ghost_assets']}"
            f" | {flag}{row['ghost_pct']}%{flag_end}"
            f" | {cost_str} |"
        )

    high_ghost_depts = dept_summary[dept_summary["ghost_pct"] > 30]
    if len(high_ghost_depts) > 0:
        dept_names = ", ".join(high_ghost_depts["department"])
        lines.append("")
        lines.append(
            f"> **Alert:** The following departments exceed 30%"
            f" ghost rate and require immediate audit:"
            f" {dept_names}"
        )

    return "\n".join(lines)


def _vendor_impact(impact_analysis: dict[str, Any]) -> str:
    """Generate contract vendor impact section.

    Args:
        impact_analysis: Financial impact analysis results.

    Returns:
        Markdown string for the vendor impact section.
    """
    vendor_df = impact_analysis["by_vendor"]

    lines = [
        "## Contract Vendor Impact",
        "",
        "| Vendor | Total Devices | Ghost Devices"
        " | Annual Cost on Ghosts | % Waste |",
        "|--------|-------------:|-------------:"
        "|---------------------:|--------:|",
    ]

    for _, row in vendor_df.iterrows():
        cost_str = _format_currency(row["annual_cost_on_ghosts"])
        lines.append(
            f"| {row['vendor_name']}"
            f" | {row['total_devices']}"
            f" | {row['ghost_devices']}"
            f" | {cost_str}"
            f" | {row['pct_waste']}% |"
        )

    lines.append("")
    lines.append("### Right-Sizing Recommendations by Vendor")
    lines.append("")

    for _, row in vendor_df.iterrows():
        if row["ghost_devices"] > 0:
            lines.append(
                f"- **{row['vendor_name']}**: Remove"
                f" {row['ghost_devices']} ghost devices from"
                f" contract scope for"
                f" {_format_currency(row['annual_cost_on_ghosts'])}"
                f" annual savings"
            )

    return "\n".join(lines)


def _equipment_type_analysis(
    classified_df: pd.DataFrame,
    impact_analysis: dict[str, Any],
) -> str:
    """Generate equipment type analysis section.

    Args:
        classified_df: Classified asset DataFrame.
        impact_analysis: Financial impact analysis results.

    Returns:
        Markdown string for the equipment type analysis.
    """
    eq_type_counts = (
        classified_df.groupby("equipment_type")
        .agg(
            total=("asset_id", "count"),
            ghosts=(
                "classification",
                lambda x: (x == "Ghost").sum(),
            ),
        )
        .reset_index()
    )
    eq_type_counts["ghost_rate"] = (
        (eq_type_counts["ghosts"] / eq_type_counts["total"] * 100)
        .fillna(0)
        .round(1)
    )
    eq_type_counts = eq_type_counts.sort_values(
        "ghost_rate", ascending=False
    ).reset_index(drop=True)

    mfr_counts = (
        classified_df.groupby("manufacturer")
        .agg(
            total=("asset_id", "count"),
            ghosts=(
                "classification",
                lambda x: (x == "Ghost").sum(),
            ),
        )
        .reset_index()
    )
    mfr_counts["ghost_rate"] = (
        (mfr_counts["ghosts"] / mfr_counts["total"] * 100)
        .fillna(0)
        .round(1)
    )
    mfr_counts = mfr_counts.sort_values(
        "ghost_rate", ascending=False
    ).reset_index(drop=True)

    lines = [
        "## Equipment Type Analysis",
        "",
        "### Ghost Rate by Equipment Type",
        "",
        "| Equipment Type | Total | Ghost | Ghost Rate |",
        "|---------------|------:|------:|-----------:|",
    ]

    for _, row in eq_type_counts.head(15).iterrows():
        lines.append(
            f"| {row['equipment_type']}"
            f" | {row['total']}"
            f" | {row['ghosts']}"
            f" | {row['ghost_rate']}% |"
        )

    lines.extend([
        "",
        "### Ghost Rate by Manufacturer",
        "",
        "| Manufacturer | Total | Ghost | Ghost Rate |",
        "|-------------|------:|------:|-----------:|",
    ])

    for _, row in mfr_counts.iterrows():
        lines.append(
            f"| {row['manufacturer']}"
            f" | {row['total']}"
            f" | {row['ghosts']}"
            f" | {row['ghost_rate']}% |"
        )

    return "\n".join(lines)


def _recommendations(impact_analysis: dict[str, Any]) -> str:
    """Generate recommendations section.

    Args:
        impact_analysis: Financial impact analysis results.

    Returns:
        Markdown string for the recommendations.
    """
    rs = impact_analysis["right_sizing"]
    savings = _format_currency(rs["annual_savings"])

    return f"""## Recommendations

### Immediate Actions
1. **Remove confirmed ghost assets from inventory** — All assets classified as Ghost with confidence >= 60 should be flagged for removal in the CMMS. This affects the equipment count used in service contract negotiations.
2. **Notify contract vendors** — Provide each vendor with the list of ghost devices currently under their contract scope. Request contract amendments to remove these devices and adjust pricing.
3. **Initiate contract right-sizing** — The projected annual savings of {savings} ({rs['pct_reduction']}% reduction) should be pursued through formal contract renegotiation within the next 90 days.

### Verification Required
1. **Physical audit of suspect assets** — All assets classified as Suspect (confidence 30-59) require physical verification. Coordinate with department managers to confirm whether equipment is present and operational.
2. **Duplicate serial number resolution** — Assets flagged with duplicate serial numbers need CMMS record review to determine which record is valid and which should be merged or removed.
3. **Closed department equipment sweep** — Conduct a physical walkthrough of Outpatient Clinic and Respiratory Therapy (relocated) areas to confirm all equipment has been properly transferred or disposed.

### Process Improvements
1. **Quarterly inventory reconciliation** — Implement a quarterly cycle where each department verifies its equipment list against physical assets. Use barcode scanning to automate validation.
2. **Disposal documentation workflow** — Require documented disposal records (with photos) before marking equipment as Disposed in the CMMS. Link disposal records to asset records.
3. **Transfer tracking** — Implement a chain-of-custody process for interdepartmental equipment transfers. Both sending and receiving departments must acknowledge the transfer in the CMMS.
4. **Contract review trigger** — Any time more than 50 assets are removed from inventory in a quarter, automatically trigger a contract scope review with all CE service vendors.

### Contract Renegotiation Timeline
1. **Weeks 1-2**: Finalize ghost asset list and complete physical verification of suspect assets
2. **Weeks 3-4**: Prepare vendor-specific device removal lists and calculate adjusted contract values
3. **Weeks 5-8**: Negotiate amended contracts with each vendor, targeting {rs['pct_reduction']}% overall reduction
4. **Weeks 9-12**: Execute amended contracts and implement ongoing reconciliation processes"""


def _appendix() -> str:
    """Generate the appendix section.

    Returns:
        Markdown string for the appendix.
    """
    return """## Appendix: Detection Signal Reference

### SIGNAL_STATUS_MISMATCH (Weight: 30)
**Definition:** The asset's equipment_status field is set to Disposed, Decommissioned, Transferred, or Missing, yet the asset still appears in the active inventory feed.
**Why it indicates a ghost:** These status values explicitly indicate the asset is no longer in active service. Their presence in the inventory suggests incomplete data cleanup — the status was updated but the record was never removed from the active asset list sent to contract vendors.

### SIGNAL_NO_WORK_ORDERS (Weight: 25)
**Definition:** No work orders (preventive maintenance, corrective maintenance, or safety inspections) have been recorded against this asset in the past 18 months, despite the asset having an Active status.
**Why it indicates a ghost:** Active medical equipment requires regular preventive maintenance per Joint Commission and state DOH regulations. An active asset with no maintenance activity for 18+ months either does not physically exist, has been removed without updating the CMMS, or has been abandoned in place.

### SIGNAL_DUPLICATE_SERIAL (Weight: 25)
**Definition:** Two or more asset records in the inventory share the same serial number.
**Why it indicates a ghost:** Each physical device has a unique serial number. Duplicate serial numbers indicate either data entry errors creating phantom records, or an equipment transfer where a new record was created without retiring the old one.

### SIGNAL_PAST_USEFUL_LIFE (Weight: 20)
**Definition:** The asset's age (calculated from acquisition_date) exceeds its useful_life_years plus a 3-year buffer, and the asset has not received preventive maintenance in the past 24 months.
**Why it indicates a ghost:** Equipment significantly past its useful life with no maintenance activity has likely been replaced or retired without updating the CMMS. The 3-year buffer accounts for life extensions through refurbishment.

### SIGNAL_DEPARTMENT_INVALID (Weight: 15)
**Definition:** The asset is assigned to a department that the department_census indicates is Closed or Relocated.
**Why it indicates a ghost:** Equipment assigned to a closed or relocated department was either moved without updating the CMMS record, disposed of during the closure, or the department reference data was never updated after the physical move.

### SIGNAL_EQUIPMENT_DEPARTMENT_MISMATCH (Weight: 10)
**Definition:** The equipment type is inconsistent with its assigned department (e.g., a fetal monitor in Sterile Processing, an anesthesia machine in the Lab).
**Why it indicates a ghost:** While not definitive on its own, equipment in an illogical department suggests a data entry error or a record that was never updated after an equipment move. Combined with other signals, it strengthens the case for ghost status.

### SIGNAL_NO_CONTRACT_CRITICAL (Weight: 10)
**Definition:** The asset has a Critical risk category (life support equipment) but has no service contract coverage.
**Why it indicates a ghost:** Critical equipment (ventilators, defibrillators, infusion pumps) is almost always under service contract due to regulatory requirements and patient safety obligations. Uncovered critical equipment may indicate the asset was removed from contract scope because it no longer exists, but the inventory record was never updated."""
