"""Tests for the discrepancy classifier."""
from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest

from src.discrepancy_classifier import (
    DiscrepancyCategory,
    classify_discrepancies,
    get_category_summary,
)


REFERENCE_DATE = datetime(2024, 12, 15)


def _make_detection_row(overrides: dict | None = None) -> dict:
    """Create a single detection result row."""
    defaults = {
        "asset_id": "EQ-10001",
        "asset_tag": "AT-100001",
        "equipment_type": "Infusion Pump",
        "manufacturer": "Baxter",
        "model": "Sigma Spectrum",
        "serial_number": "SNAB12345678",
        "department": "ICU",
        "building": "Main Hospital",
        "floor": "2",
        "room": "204",
        "acquisition_date": pd.Timestamp("2020-01-15"),
        "acquisition_cost": 5000.00,
        "useful_life_years": 8,
        "depreciation_status": "Active",
        "equipment_status": "Active",
        "risk_category": "Critical",
        "last_pm_date": pd.Timestamp("2024-06-01"),
        "next_pm_due": pd.Timestamp("2024-12-01"),
        "ownership_type": "Owned",
        "triggered_signals": [],
        "confidence_score": 0,
        "classification": "Clean",
    }
    if overrides:
        defaults.update(overrides)
    return defaults


def _make_detection_df(
    rows: list[dict] | None = None,
) -> pd.DataFrame:
    """Create a detection DataFrame from row overrides."""
    if rows is None:
        rows = [{}]
    records = [_make_detection_row(r) for r in rows]
    return pd.DataFrame(records)


class TestClassifyDisposed:
    """Tests for disposed/decommissioned classification."""

    def test_disposed_status(self) -> None:
        df = _make_detection_df([{
            "equipment_status": "Disposed",
            "triggered_signals": ["status_mismatch"],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.GHOST_DISPOSED.value

    def test_decommissioned_status(self) -> None:
        df = _make_detection_df([{
            "equipment_status": "Decommissioned",
            "triggered_signals": ["status_mismatch"],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.GHOST_DISPOSED.value


class TestClassifyTransferred:
    """Tests for transferred/closed department classification."""

    def test_transferred_status(self) -> None:
        df = _make_detection_df([{
            "equipment_status": "Transferred",
            "triggered_signals": ["status_mismatch"],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.GHOST_TRANSFERRED.value

    def test_department_invalid_signal(self) -> None:
        df = _make_detection_df([{
            "triggered_signals": ["department_invalid"],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.GHOST_TRANSFERRED.value


class TestClassifyLost:
    """Tests for lost/cannot-locate classification."""

    def test_no_work_orders_signal(self) -> None:
        df = _make_detection_df([{
            "triggered_signals": ["no_work_orders"],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.GHOST_LOST.value

    def test_no_work_orders_plus_no_contract(self) -> None:
        df = _make_detection_df([{
            "triggered_signals": [
                "no_work_orders", "no_contract_critical",
            ],
            "confidence_score": 35,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.GHOST_LOST.value


class TestClassifyEndOfLife:
    """Tests for end-of-life classification."""

    def test_past_useful_life_signal(self) -> None:
        df = _make_detection_df([{
            "triggered_signals": ["past_useful_life"],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.GHOST_END_OF_LIFE.value


class TestClassifyDuplicate:
    """Tests for duplicate record classification."""

    def test_duplicate_serial_signal(self) -> None:
        df = _make_detection_df([{
            "triggered_signals": ["duplicate_serial"],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.DUPLICATE_RECORD.value


class TestClassifyDataError:
    """Tests for data error classification."""

    def test_future_acquisition_date(self) -> None:
        df = _make_detection_df([{
            "acquisition_date": pd.Timestamp("2025-06-01"),
            "triggered_signals": ["status_mismatch"],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.DATA_ERROR.value

    def test_negative_cost(self) -> None:
        df = _make_detection_df([{
            "acquisition_cost": -500.0,
            "triggered_signals": ["status_mismatch"],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.DATA_ERROR.value


class TestClassifySuspectUnverified:
    """Tests for suspect unverified classification."""

    def test_equipment_dept_mismatch_only(self) -> None:
        df = _make_detection_df([{
            "triggered_signals": [
                "equipment_department_mismatch",
            ],
            "confidence_score": 30,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert (
            category
            == DiscrepancyCategory.SUSPECT_UNVERIFIED.value
        )


class TestCleanAssets:
    """Tests for clean asset handling."""

    def test_clean_gets_empty_category(self) -> None:
        df = _make_detection_df([{
            "classification": "Clean",
            "triggered_signals": [],
            "confidence_score": 0,
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        assert result.iloc[0]["discrepancy_category"] == ""


class TestPriorityOrder:
    """Tests for classification priority."""

    def test_disposed_overrides_other_signals(self) -> None:
        df = _make_detection_df([{
            "equipment_status": "Disposed",
            "triggered_signals": [
                "status_mismatch", "no_work_orders",
                "past_useful_life",
            ],
            "confidence_score": 75,
            "classification": "Ghost",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.GHOST_DISPOSED.value

    def test_duplicate_before_transferred(self) -> None:
        df = _make_detection_df([{
            "triggered_signals": [
                "duplicate_serial", "department_invalid",
            ],
            "confidence_score": 40,
            "classification": "Suspect",
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        category = result.iloc[0]["discrepancy_category"]
        assert category == DiscrepancyCategory.DUPLICATE_RECORD.value


class TestCategorySummary:
    """Tests for the category summary function."""

    def test_summary_counts(self) -> None:
        df = _make_detection_df([
            {
                "asset_id": "EQ-10001",
                "equipment_status": "Disposed",
                "triggered_signals": ["status_mismatch"],
                "confidence_score": 30,
                "classification": "Suspect",
            },
            {
                "asset_id": "EQ-10002",
                "equipment_status": "Disposed",
                "triggered_signals": ["status_mismatch"],
                "confidence_score": 30,
                "classification": "Suspect",
            },
            {
                "asset_id": "EQ-10003",
                "classification": "Clean",
                "triggered_signals": [],
                "confidence_score": 0,
            },
        ])
        result = classify_discrepancies(df, REFERENCE_DATE)
        summary = get_category_summary(result)
        assert len(summary) == 1
        assert summary.iloc[0]["count"] == 2

    def test_empty_when_all_clean(self) -> None:
        df = _make_detection_df([{
            "classification": "Clean",
            "triggered_signals": [],
            "confidence_score": 0,
        }])
        result = classify_discrepancies(df, REFERENCE_DATE)
        summary = get_category_summary(result)
        assert len(summary) == 0
