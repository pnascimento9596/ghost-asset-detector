"""Multi-signal ghost asset detection engine.

Analyzes equipment inventory against work orders, service contracts,
and department census data to identify ghost assets using weighted
confidence scoring across seven detection signals.
"""
from __future__ import annotations

from datetime import datetime
from enum import Enum

import pandas as pd


class DetectionSignal(Enum):
    """Detection signals for identifying ghost assets."""

    NO_WORK_ORDERS = "no_work_orders"
    PAST_USEFUL_LIFE = "past_useful_life"
    STATUS_MISMATCH = "status_mismatch"
    DEPARTMENT_INVALID = "department_invalid"
    EQUIPMENT_DEPARTMENT_MISMATCH = "equipment_department_mismatch"
    NO_CONTRACT_CRITICAL = "no_contract_critical"
    DUPLICATE_SERIAL = "duplicate_serial"


class Classification(Enum):
    """Asset classification based on confidence score."""

    GHOST = "Ghost"
    SUSPECT = "Suspect"
    CLEAN = "Clean"


SIGNAL_WEIGHTS: dict[DetectionSignal, int] = {
    DetectionSignal.STATUS_MISMATCH: 30,
    DetectionSignal.NO_WORK_ORDERS: 25,
    DetectionSignal.DUPLICATE_SERIAL: 25,
    DetectionSignal.PAST_USEFUL_LIFE: 20,
    DetectionSignal.DEPARTMENT_INVALID: 15,
    DetectionSignal.EQUIPMENT_DEPARTMENT_MISMATCH: 10,
    DetectionSignal.NO_CONTRACT_CRITICAL: 10,
}

GHOST_STATUSES = {"Disposed", "Decommissioned", "Transferred", "Missing"}

EQUIPMENT_VALID_DEPARTMENTS: dict[str, set[str]] = {
    "Fetal Monitor": {"L&D", "NICU"},
    "Anesthesia Machine": {"OR", "PACU"},
    "CT Scanner": {"Radiology", "Emergency"},
    "MRI": {"Radiology"},
    "Endoscope": {"Endoscopy", "OR"},
    "Sterilizer (Steam)": {"Sterile Processing"},
    "Sterilizer (ETO)": {"Sterile Processing"},
    "Lab Analyzer (Chemistry)": {"Lab"},
    "Lab Analyzer (Hematology)": {"Lab"},
    "Lab Analyzer (Blood Gas)": {"Lab", "Respiratory Therapy"},
    "C-Arm (Fluoroscopy)": {"OR", "Radiology"},
}


def _check_no_work_orders(
    inventory_df: pd.DataFrame,
    work_orders_df: pd.DataFrame,
    reference_date: datetime,
    months_threshold: int = 18,
) -> set[str]:
    """Find assets with no work orders in threshold period.

    Args:
        inventory_df: Equipment inventory DataFrame.
        work_orders_df: Work order history DataFrame.
        reference_date: Date to calculate recency from.
        months_threshold: Months without work orders to flag.

    Returns:
        Set of asset_ids that triggered this signal.
    """
    all_assets = set(inventory_df["asset_id"])

    cutoff = reference_date - pd.DateOffset(months=months_threshold)
    recent_wo = work_orders_df[
        work_orders_df["wo_date"] >= cutoff
    ]
    assets_with_recent_wo = set(recent_wo["asset_id"])

    return all_assets - assets_with_recent_wo


def _check_past_useful_life(
    inventory_df: pd.DataFrame,
    reference_date: datetime,
    buffer_years: int = 3,
) -> set[str]:
    """Find assets past useful life plus buffer with no recent PM.

    Args:
        inventory_df: Equipment inventory DataFrame.
        reference_date: Date to calculate age from.
        buffer_years: Extra years beyond useful life before flagging.

    Returns:
        Set of asset_ids that triggered this signal.
    """
    flagged = set()
    ref_ts = pd.Timestamp(reference_date)
    pm_cutoff = ref_ts - pd.DateOffset(months=24)

    for _, row in inventory_df.iterrows():
        if pd.isna(row["acquisition_date"]):
            continue
        age_years = (
            (ref_ts - row["acquisition_date"]).days / 365.25
        )
        useful_life = row["useful_life_years"]
        if pd.isna(useful_life):
            continue
        threshold = int(useful_life) + buffer_years
        if age_years > threshold:
            last_pm = row.get("last_pm_date")
            if pd.isna(last_pm) or last_pm < pm_cutoff:
                flagged.add(row["asset_id"])

    return flagged


def _check_status_mismatch(
    inventory_df: pd.DataFrame,
) -> set[str]:
    """Find assets with ghost-indicating status values.

    Args:
        inventory_df: Equipment inventory DataFrame.

    Returns:
        Set of asset_ids that triggered this signal.
    """
    mask = inventory_df["equipment_status"].isin(GHOST_STATUSES)
    return set(inventory_df.loc[mask, "asset_id"])


def _check_department_invalid(
    inventory_df: pd.DataFrame,
    census_df: pd.DataFrame,
) -> set[str]:
    """Find assets assigned to closed or relocated departments.

    Args:
        inventory_df: Equipment inventory DataFrame.
        census_df: Department census DataFrame.

    Returns:
        Set of asset_ids that triggered this signal.
    """
    invalid_depts = set(
        census_df.loc[
            census_df["department_status"].isin(
                ["Closed", "Relocated"]
            ),
            "department",
        ]
    )
    mask = inventory_df["department"].isin(invalid_depts)
    return set(inventory_df.loc[mask, "asset_id"])


def _check_equipment_department_mismatch(
    inventory_df: pd.DataFrame,
) -> set[str]:
    """Find equipment types in inappropriate departments.

    Args:
        inventory_df: Equipment inventory DataFrame.

    Returns:
        Set of asset_ids that triggered this signal.
    """
    flagged = set()
    for _, row in inventory_df.iterrows():
        eq_type = row["equipment_type"]
        dept = row["department"]
        if eq_type in EQUIPMENT_VALID_DEPARTMENTS:
            valid = EQUIPMENT_VALID_DEPARTMENTS[eq_type]
            if dept not in valid:
                flagged.add(row["asset_id"])
    return flagged


def _check_no_contract_critical(
    inventory_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> set[str]:
    """Find critical-risk assets with no service contract.

    Args:
        inventory_df: Equipment inventory DataFrame.
        contracts_df: Service contract DataFrame.

    Returns:
        Set of asset_ids that triggered this signal.
    """
    critical_assets = set(
        inventory_df.loc[
            (inventory_df["risk_category"] == "Critical")
            & (inventory_df["equipment_status"] == "Active"),
            "asset_id",
        ]
    )
    covered_assets = set(contracts_df["asset_id"])
    return critical_assets - covered_assets


def _check_duplicate_serial(
    inventory_df: pd.DataFrame,
) -> set[str]:
    """Find assets sharing serial numbers with other records.

    Args:
        inventory_df: Equipment inventory DataFrame.

    Returns:
        Set of asset_ids that triggered this signal.
    """
    serial_counts = inventory_df["serial_number"].value_counts()
    duplicate_serials = set(
        serial_counts[serial_counts > 1].index
    )
    mask = inventory_df["serial_number"].isin(duplicate_serials)
    return set(inventory_df.loc[mask, "asset_id"])


def detect_ghost_assets(
    inventory_df: pd.DataFrame,
    work_orders_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
    census_df: pd.DataFrame,
    reference_date: datetime | None = None,
) -> pd.DataFrame:
    """Run all detection signals and score each asset.

    Args:
        inventory_df: Equipment inventory DataFrame.
        work_orders_df: Work order history DataFrame.
        contracts_df: Service contract coverage DataFrame.
        census_df: Department census DataFrame.
        reference_date: Date to use as 'now' for calculations.
            Defaults to 2024-12-15.

    Returns:
        DataFrame with original fields plus triggered_signals,
        confidence_score, and classification columns.
    """
    if reference_date is None:
        reference_date = datetime(2024, 12, 15)

    signal_results: dict[DetectionSignal, set[str]] = {
        DetectionSignal.NO_WORK_ORDERS: _check_no_work_orders(
            inventory_df, work_orders_df, reference_date
        ),
        DetectionSignal.PAST_USEFUL_LIFE: _check_past_useful_life(
            inventory_df, reference_date
        ),
        DetectionSignal.STATUS_MISMATCH: _check_status_mismatch(
            inventory_df
        ),
        DetectionSignal.DEPARTMENT_INVALID: _check_department_invalid(
            inventory_df, census_df
        ),
        DetectionSignal.EQUIPMENT_DEPARTMENT_MISMATCH: (
            _check_equipment_department_mismatch(inventory_df)
        ),
        DetectionSignal.NO_CONTRACT_CRITICAL: (
            _check_no_contract_critical(inventory_df, contracts_df)
        ),
        DetectionSignal.DUPLICATE_SERIAL: _check_duplicate_serial(
            inventory_df
        ),
    }

    result_df = inventory_df.copy()
    triggered_signals: list[list[str]] = []
    confidence_scores: list[int] = []
    classifications: list[str] = []

    for _, row in result_df.iterrows():
        asset_id = row["asset_id"]
        signals: list[str] = []
        score = 0

        for signal, asset_ids in signal_results.items():
            if asset_id in asset_ids:
                signals.append(signal.value)
                score += SIGNAL_WEIGHTS[signal]

        score = min(score, 100)

        if score >= 60:
            classification = Classification.GHOST.value
        elif score >= 30:
            classification = Classification.SUSPECT.value
        else:
            classification = Classification.CLEAN.value

        triggered_signals.append(signals)
        confidence_scores.append(score)
        classifications.append(classification)

    result_df["triggered_signals"] = triggered_signals
    result_df["confidence_score"] = confidence_scores
    result_df["classification"] = classifications

    return result_df
