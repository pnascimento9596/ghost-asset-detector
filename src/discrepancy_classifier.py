"""Categorize ghost and suspect assets into specific discrepancy types.

Assigns each flagged asset a classification category based on its
triggered detection signals, prioritizing specificity in categorization.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum

import pandas as pd


class DiscrepancyCategory(Enum):
    """Categories for classifying ghost asset discrepancies."""

    GHOST_DISPOSED = "Ghost - Disposed/Decommissioned"
    GHOST_TRANSFERRED = "Ghost - Transferred/Closed Department"
    GHOST_LOST = "Ghost - Lost/Cannot Locate"
    GHOST_END_OF_LIFE = "Ghost - End of Life"
    DUPLICATE_RECORD = "Duplicate Record"
    DATA_ERROR = "Data Error"
    SUSPECT_UNVERIFIED = "Suspect - Unverified"


def classify_discrepancies(
    detection_df: pd.DataFrame,
    reference_date: datetime | None = None,
) -> pd.DataFrame:
    """Classify each ghost or suspect asset into a discrepancy category.

    Args:
        detection_df: DataFrame from ghost_detector.detect_ghost_assets()
            containing triggered_signals and classification columns.
        reference_date: Date to use for age calculations.
            Defaults to 2024-12-15.

    Returns:
        DataFrame with added discrepancy_category column.
    """
    if reference_date is None:
        reference_date = datetime(2024, 12, 15)

    result_df = detection_df.copy()
    categories: list[str] = []

    for _, row in result_df.iterrows():
        classification = row["classification"]
        if classification == "Clean":
            categories.append("")
            continue

        signals = row["triggered_signals"]
        if not isinstance(signals, list):
            signals = []

        category = _determine_category(row, signals, reference_date)
        categories.append(category.value)

    result_df["discrepancy_category"] = categories
    return result_df


def _determine_category(
    row: pd.Series,
    signals: list[str],
    reference_date: datetime,
) -> DiscrepancyCategory:
    """Determine the discrepancy category for a single asset.

    Args:
        row: Single asset row from detection DataFrame.
        signals: List of triggered signal names.
        reference_date: Date to use for age calculations.

    Returns:
        DiscrepancyCategory enum value.
    """
    status = row.get("equipment_status", "")

    if _has_data_errors(row, reference_date):
        return DiscrepancyCategory.DATA_ERROR

    if status in ("Disposed", "Decommissioned"):
        return DiscrepancyCategory.GHOST_DISPOSED

    if "duplicate_serial" in signals:
        return DiscrepancyCategory.DUPLICATE_RECORD

    if status in ("Transferred", "Missing"):
        return DiscrepancyCategory.GHOST_TRANSFERRED

    if "department_invalid" in signals:
        return DiscrepancyCategory.GHOST_TRANSFERRED

    if "past_useful_life" in signals:
        return DiscrepancyCategory.GHOST_END_OF_LIFE

    if (
        "no_work_orders" in signals
        and "no_contract_critical" in signals
    ):
        return DiscrepancyCategory.GHOST_LOST

    if "no_work_orders" in signals:
        return DiscrepancyCategory.GHOST_LOST

    if "equipment_department_mismatch" in signals:
        return DiscrepancyCategory.SUSPECT_UNVERIFIED

    if "status_mismatch" in signals:
        return DiscrepancyCategory.GHOST_DISPOSED

    return DiscrepancyCategory.SUSPECT_UNVERIFIED


def _has_data_errors(
    row: pd.Series,
    reference_date: datetime,
) -> bool:
    """Check if an asset record has obvious data errors.

    Args:
        row: Single asset row.
        reference_date: Date to check against.

    Returns:
        True if the record contains data errors.
    """
    acq_date = row.get("acquisition_date")
    if pd.notna(acq_date):
        if acq_date > pd.Timestamp(reference_date):
            return True

    acq_cost = row.get("acquisition_cost")
    if pd.notna(acq_cost) and acq_cost < 0:
        return True

    return False


def get_category_summary(
    classified_df: pd.DataFrame,
) -> pd.DataFrame:
    """Generate summary counts by discrepancy category.

    Args:
        classified_df: DataFrame with discrepancy_category column.

    Returns:
        Summary DataFrame with category, count, and percentage.
    """
    ghost_suspect = classified_df[
        classified_df["classification"].isin(["Ghost", "Suspect"])
    ]

    if len(ghost_suspect) == 0:
        return pd.DataFrame(
            columns=["category", "count", "percentage"]
        )

    summary = (
        ghost_suspect.groupby("discrepancy_category")
        .size()
        .reset_index(name="count")
    )
    summary = summary.rename(
        columns={"discrepancy_category": "category"}
    )
    total = summary["count"].sum()
    summary["percentage"] = (
        (summary["count"] / total * 100).round(1)
    )
    summary = summary.sort_values("count", ascending=False)
    summary = summary.reset_index(drop=True)

    return summary
