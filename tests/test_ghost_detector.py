"""Tests for the ghost asset detection engine."""
from __future__ import annotations

from datetime import datetime

import pandas as pd
import pytest

from src.ghost_detector import (
    Classification,
    DetectionSignal,
    SIGNAL_WEIGHTS,
    _check_department_invalid,
    _check_duplicate_serial,
    _check_equipment_department_mismatch,
    _check_no_contract_critical,
    _check_no_work_orders,
    _check_past_useful_life,
    _check_status_mismatch,
    detect_ghost_assets,
)


REFERENCE_DATE = datetime(2024, 12, 15)


def _make_inventory(overrides: dict | None = None) -> pd.DataFrame:
    """Create a minimal inventory DataFrame for testing."""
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
    }
    if overrides:
        defaults.update(overrides)
    return pd.DataFrame([defaults])


def _make_work_orders(
    asset_id: str = "EQ-10001",
    dates: list[str] | None = None,
) -> pd.DataFrame:
    """Create a minimal work orders DataFrame."""
    if dates is None:
        dates = ["2024-06-01"]
    records = []
    for i, date in enumerate(dates):
        records.append({
            "wo_number": f"WO-{i+1:06d}",
            "asset_id": asset_id,
            "wo_date": pd.Timestamp(date),
            "wo_type": "Preventive Maintenance",
            "technician_id": "TECH-001",
            "labor_hours": 1.0,
            "parts_cost": 0.0,
            "total_cost": 75.0,
            "wo_status": "Complete",
            "failure_code": "Scheduled PM",
            "resolution": "PM completed per OEM specs",
        })
    return pd.DataFrame(records)


def _make_contracts(
    asset_id: str = "EQ-10001",
    annual_cost: float = 1200.0,
) -> pd.DataFrame:
    """Create a minimal contracts DataFrame."""
    return pd.DataFrame([{
        "contract_id": "CTR-0001",
        "contract_name": "Test Contract",
        "vendor_name": "TRIMEDX",
        "asset_id": asset_id,
        "equipment_type": "Infusion Pump",
        "coverage_type": "Full Service",
        "monthly_cost": annual_cost / 12,
        "annual_cost": annual_cost,
        "contract_start_date": pd.Timestamp("2024-01-01"),
        "contract_end_date": pd.Timestamp("2025-12-31"),
        "response_time_sla": "4hr",
        "includes_parts": True,
    }])


def _make_census(
    overrides: list[dict] | None = None,
) -> pd.DataFrame:
    """Create a minimal census DataFrame."""
    defaults = [
        {
            "department": "ICU",
            "department_status": "Active",
            "active_beds": 32,
            "equipment_count_benchmark_per_bed": 12,
            "high_risk_equipment_count": 120,
            "notes": "Medical ICU",
        },
        {
            "department": "Outpatient Clinic",
            "department_status": "Closed",
            "active_beds": 0,
            "equipment_count_benchmark_per_bed": 0,
            "high_risk_equipment_count": 0,
            "notes": "Closed March 2023",
        },
    ]
    if overrides:
        defaults = overrides
    return pd.DataFrame(defaults)


class TestSignalNoWorkOrders:
    """Tests for the no_work_orders detection signal."""

    def test_flags_asset_with_no_recent_wo(self) -> None:
        inventory = _make_inventory()
        wo = _make_work_orders(dates=["2022-01-01"])
        result = _check_no_work_orders(
            inventory, wo, REFERENCE_DATE
        )
        assert "EQ-10001" in result

    def test_does_not_flag_asset_with_recent_wo(self) -> None:
        inventory = _make_inventory()
        wo = _make_work_orders(dates=["2024-10-01"])
        result = _check_no_work_orders(
            inventory, wo, REFERENCE_DATE
        )
        assert "EQ-10001" not in result

    def test_flags_inactive_assets_without_wo(self) -> None:
        inventory = _make_inventory(
            {"equipment_status": "Disposed"}
        )
        wo = _make_work_orders(dates=["2022-01-01"])
        result = _check_no_work_orders(
            inventory, wo, REFERENCE_DATE
        )
        assert "EQ-10001" in result

    def test_flags_asset_with_no_wo_at_all(self) -> None:
        inventory = _make_inventory()
        wo = pd.DataFrame(columns=[
            "wo_number", "asset_id", "wo_date", "wo_type",
            "technician_id", "labor_hours", "parts_cost",
            "total_cost", "wo_status", "failure_code", "resolution",
        ])
        wo["wo_date"] = pd.to_datetime(wo["wo_date"])
        result = _check_no_work_orders(
            inventory, wo, REFERENCE_DATE
        )
        assert "EQ-10001" in result


class TestSignalPastUsefulLife:
    """Tests for the past_useful_life detection signal."""

    def test_flags_old_asset_with_no_recent_pm(self) -> None:
        inventory = _make_inventory({
            "acquisition_date": pd.Timestamp("2010-01-01"),
            "useful_life_years": 8,
            "last_pm_date": pd.Timestamp("2022-01-01"),
        })
        result = _check_past_useful_life(inventory, REFERENCE_DATE)
        assert "EQ-10001" in result

    def test_does_not_flag_new_asset(self) -> None:
        inventory = _make_inventory({
            "acquisition_date": pd.Timestamp("2022-01-01"),
            "useful_life_years": 8,
        })
        result = _check_past_useful_life(inventory, REFERENCE_DATE)
        assert "EQ-10001" not in result

    def test_does_not_flag_old_asset_with_recent_pm(self) -> None:
        inventory = _make_inventory({
            "acquisition_date": pd.Timestamp("2010-01-01"),
            "useful_life_years": 8,
            "last_pm_date": pd.Timestamp("2024-10-01"),
        })
        result = _check_past_useful_life(inventory, REFERENCE_DATE)
        assert "EQ-10001" not in result


class TestSignalStatusMismatch:
    """Tests for the status_mismatch detection signal."""

    def test_flags_disposed(self) -> None:
        inventory = _make_inventory(
            {"equipment_status": "Disposed"}
        )
        result = _check_status_mismatch(inventory)
        assert "EQ-10001" in result

    def test_flags_decommissioned(self) -> None:
        inventory = _make_inventory(
            {"equipment_status": "Decommissioned"}
        )
        result = _check_status_mismatch(inventory)
        assert "EQ-10001" in result

    def test_flags_transferred(self) -> None:
        inventory = _make_inventory(
            {"equipment_status": "Transferred"}
        )
        result = _check_status_mismatch(inventory)
        assert "EQ-10001" in result

    def test_flags_missing(self) -> None:
        inventory = _make_inventory(
            {"equipment_status": "Missing"}
        )
        result = _check_status_mismatch(inventory)
        assert "EQ-10001" in result

    def test_does_not_flag_active(self) -> None:
        inventory = _make_inventory(
            {"equipment_status": "Active"}
        )
        result = _check_status_mismatch(inventory)
        assert "EQ-10001" not in result


class TestSignalDepartmentInvalid:
    """Tests for the department_invalid detection signal."""

    def test_flags_closed_department(self) -> None:
        inventory = _make_inventory(
            {"department": "Outpatient Clinic"}
        )
        census = _make_census()
        result = _check_department_invalid(inventory, census)
        assert "EQ-10001" in result

    def test_does_not_flag_active_department(self) -> None:
        inventory = _make_inventory({"department": "ICU"})
        census = _make_census()
        result = _check_department_invalid(inventory, census)
        assert "EQ-10001" not in result


class TestSignalEquipmentDepartmentMismatch:
    """Tests for the equipment_department_mismatch signal."""

    def test_flags_fetal_monitor_in_sterile_processing(self) -> None:
        inventory = _make_inventory({
            "equipment_type": "Fetal Monitor",
            "department": "Sterile Processing",
        })
        result = _check_equipment_department_mismatch(inventory)
        assert "EQ-10001" in result

    def test_does_not_flag_fetal_monitor_in_ld(self) -> None:
        inventory = _make_inventory({
            "equipment_type": "Fetal Monitor",
            "department": "L&D",
        })
        result = _check_equipment_department_mismatch(inventory)
        assert "EQ-10001" not in result

    def test_does_not_flag_unrestricted_equipment(self) -> None:
        inventory = _make_inventory({
            "equipment_type": "Infusion Pump",
            "department": "Radiology",
        })
        result = _check_equipment_department_mismatch(inventory)
        assert "EQ-10001" not in result


class TestSignalNoContractCritical:
    """Tests for the no_contract_critical detection signal."""

    def test_flags_critical_without_contract(self) -> None:
        inventory = _make_inventory({"risk_category": "Critical"})
        contracts = pd.DataFrame(columns=[
            "contract_id", "asset_id", "annual_cost",
        ])
        result = _check_no_contract_critical(inventory, contracts)
        assert "EQ-10001" in result

    def test_does_not_flag_critical_with_contract(self) -> None:
        inventory = _make_inventory({"risk_category": "Critical"})
        contracts = _make_contracts()
        result = _check_no_contract_critical(inventory, contracts)
        assert "EQ-10001" not in result

    def test_does_not_flag_non_critical_without_contract(
        self,
    ) -> None:
        inventory = _make_inventory({"risk_category": "Low"})
        contracts = pd.DataFrame(columns=[
            "contract_id", "asset_id", "annual_cost",
        ])
        result = _check_no_contract_critical(inventory, contracts)
        assert "EQ-10001" not in result


class TestSignalDuplicateSerial:
    """Tests for the duplicate_serial detection signal."""

    def test_flags_duplicate_serial_numbers(self) -> None:
        inv1 = _make_inventory({
            "asset_id": "EQ-10001",
            "serial_number": "SNDUP123",
        })
        inv2 = _make_inventory({
            "asset_id": "EQ-10002",
            "serial_number": "SNDUP123",
        })
        inventory = pd.concat([inv1, inv2], ignore_index=True)
        result = _check_duplicate_serial(inventory)
        assert "EQ-10001" in result
        assert "EQ-10002" in result

    def test_does_not_flag_unique_serials(self) -> None:
        inv1 = _make_inventory({
            "asset_id": "EQ-10001",
            "serial_number": "SN001",
        })
        inv2 = _make_inventory({
            "asset_id": "EQ-10002",
            "serial_number": "SN002",
        })
        inventory = pd.concat([inv1, inv2], ignore_index=True)
        result = _check_duplicate_serial(inventory)
        assert len(result) == 0


class TestConfidenceScoring:
    """Tests for confidence score calculation."""

    def test_single_signal_score(self) -> None:
        inventory = _make_inventory({
            "equipment_status": "Inactive",
            "risk_category": "Low",
        })
        wo = _make_work_orders(dates=["2024-10-01"])
        contracts = _make_contracts()
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE
        )
        score = result.iloc[0]["confidence_score"]
        assert score == 0

    def test_status_mismatch_with_recent_wo(self) -> None:
        inventory = _make_inventory(
            {"equipment_status": "Disposed"}
        )
        wo = _make_work_orders(
            asset_id="EQ-10001", dates=["2024-10-01"]
        )
        contracts = _make_contracts()
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE
        )
        score = result.iloc[0]["confidence_score"]
        assert score == SIGNAL_WEIGHTS[
            DetectionSignal.STATUS_MISMATCH
        ]

    def test_multiple_signals_score(self) -> None:
        inventory = _make_inventory({
            "equipment_status": "Disposed",
            "acquisition_date": pd.Timestamp("2008-01-01"),
            "useful_life_years": 8,
            "last_pm_date": pd.Timestamp("2022-01-01"),
        })
        wo = _make_work_orders(dates=["2024-10-01"])
        contracts = _make_contracts()
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE
        )
        score = result.iloc[0]["confidence_score"]
        expected = (
            SIGNAL_WEIGHTS[DetectionSignal.STATUS_MISMATCH]
            + SIGNAL_WEIGHTS[DetectionSignal.PAST_USEFUL_LIFE]
        )
        assert score == expected

    def test_score_capped_at_100(self) -> None:
        inv1 = _make_inventory({
            "asset_id": "EQ-10001",
            "equipment_status": "Disposed",
            "acquisition_date": pd.Timestamp("2005-01-01"),
            "useful_life_years": 7,
            "last_pm_date": pd.Timestamp("2020-01-01"),
            "department": "Outpatient Clinic",
            "equipment_type": "Fetal Monitor",
            "serial_number": "SNDUP999",
            "risk_category": "Critical",
        })
        inv2 = _make_inventory({
            "asset_id": "EQ-10002",
            "serial_number": "SNDUP999",
        })
        inventory = pd.concat([inv1, inv2], ignore_index=True)

        wo = _make_work_orders(
            asset_id="EQ-10002", dates=["2024-10-01"]
        )
        contracts = _make_contracts(asset_id="EQ-10002")
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE
        )
        eq1 = result[result["asset_id"] == "EQ-10001"]
        assert eq1.iloc[0]["confidence_score"] <= 100

    def test_clean_asset_zero_score(self) -> None:
        inventory = _make_inventory()
        wo = _make_work_orders(dates=["2024-10-01"])
        contracts = _make_contracts()
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE
        )
        assert result.iloc[0]["confidence_score"] == 0
        assert result.iloc[0]["classification"] == "Clean"


class TestClassification:
    """Tests for classification assignment."""

    def test_ghost_classification(self) -> None:
        inventory = _make_inventory({
            "equipment_status": "Disposed",
            "acquisition_date": pd.Timestamp("2008-01-01"),
            "useful_life_years": 8,
            "last_pm_date": pd.Timestamp("2022-01-01"),
        })
        wo = _make_work_orders(dates=["2022-01-01"])
        contracts = _make_contracts()
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE
        )
        assert result.iloc[0]["classification"] == "Ghost"

    def test_suspect_classification(self) -> None:
        inventory = _make_inventory({
            "equipment_status": "Disposed",
        })
        wo = _make_work_orders(dates=["2024-10-01"])
        contracts = _make_contracts()
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE
        )
        assert result.iloc[0]["classification"] == "Suspect"

    def test_clean_classification(self) -> None:
        inventory = _make_inventory()
        wo = _make_work_orders(dates=["2024-10-01"])
        contracts = _make_contracts()
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE
        )
        assert result.iloc[0]["classification"] == "Clean"


class TestEdgeCases:
    """Tests for edge cases in ghost detection."""

    def test_all_assets_clean(self) -> None:
        records = []
        for i in range(5):
            inv = _make_inventory({
                "asset_id": f"EQ-{10001+i}",
                "serial_number": f"SN-UNIQUE-{i}",
            })
            records.append(inv)
        inventory = pd.concat(records, ignore_index=True)

        wo_records = []
        for i in range(5):
            wo = _make_work_orders(
                asset_id=f"EQ-{10001+i}",
                dates=["2024-10-01"],
            )
            wo_records.append(wo)
        work_orders = pd.concat(wo_records, ignore_index=True)

        contract_records = []
        for i in range(5):
            c = _make_contracts(asset_id=f"EQ-{10001+i}")
            contract_records.append(c)
        contracts = pd.concat(contract_records, ignore_index=True)
        census = _make_census()

        result = detect_ghost_assets(
            inventory, work_orders, contracts, census,
            REFERENCE_DATE,
        )
        ghost_count = (
            result["classification"] == "Ghost"
        ).sum()
        assert ghost_count == 0

    def test_all_assets_ghost(self) -> None:
        records = []
        for i in range(5):
            inv = _make_inventory({
                "asset_id": f"EQ-{10001+i}",
                "equipment_status": "Disposed",
                "acquisition_date": pd.Timestamp("2005-01-01"),
                "useful_life_years": 7,
                "last_pm_date": pd.Timestamp("2020-01-01"),
                "serial_number": f"SN-UNIQUE-{i}",
            })
            records.append(inv)
        inventory = pd.concat(records, ignore_index=True)

        wo = pd.DataFrame(columns=[
            "wo_number", "asset_id", "wo_date", "wo_type",
            "technician_id", "labor_hours", "parts_cost",
            "total_cost", "wo_status", "failure_code", "resolution",
        ])
        wo["wo_date"] = pd.to_datetime(wo["wo_date"])

        contracts = pd.DataFrame(columns=[
            "contract_id", "contract_name", "vendor_name",
            "asset_id", "equipment_type", "coverage_type",
            "monthly_cost", "annual_cost", "contract_start_date",
            "contract_end_date", "response_time_sla",
            "includes_parts",
        ])
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE,
        )
        ghost_count = (
            result["classification"] == "Ghost"
        ).sum()
        assert ghost_count == 5

    def test_missing_contract_data(self) -> None:
        inventory = _make_inventory()
        wo = _make_work_orders(dates=["2024-10-01"])
        contracts = pd.DataFrame(columns=[
            "contract_id", "contract_name", "vendor_name",
            "asset_id", "equipment_type", "coverage_type",
            "monthly_cost", "annual_cost", "contract_start_date",
            "contract_end_date", "response_time_sla",
            "includes_parts",
        ])
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE,
        )
        assert len(result) == 1
        signals = result.iloc[0]["triggered_signals"]
        assert "no_contract_critical" in signals

    def test_asset_with_no_department_in_census(self) -> None:
        inventory = _make_inventory(
            {"department": "Unknown Dept"}
        )
        wo = _make_work_orders(dates=["2024-10-01"])
        contracts = _make_contracts()
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE,
        )
        assert len(result) == 1

    def test_output_contains_required_columns(self) -> None:
        inventory = _make_inventory()
        wo = _make_work_orders(dates=["2024-10-01"])
        contracts = _make_contracts()
        census = _make_census()

        result = detect_ghost_assets(
            inventory, wo, contracts, census, REFERENCE_DATE,
        )
        assert "triggered_signals" in result.columns
        assert "confidence_score" in result.columns
        assert "classification" in result.columns
