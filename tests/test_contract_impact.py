"""Tests for contract impact financial analysis."""
from __future__ import annotations

import pandas as pd
import pytest

from src.contract_impact import (
    breakdown_by_coverage_type,
    breakdown_by_equipment_type,
    breakdown_by_risk_category,
    breakdown_by_vendor,
    calculate_cost_per_device,
    calculate_ghost_contract_cost,
    calculate_right_sizing,
    generate_full_impact_analysis,
)


def _make_classified_df(
    assets: list[dict] | None = None,
) -> pd.DataFrame:
    """Create a classified DataFrame for testing."""
    if assets is None:
        assets = [
            {
                "asset_id": "EQ-10001",
                "equipment_type": "Ventilator",
                "manufacturer": "Draeger Medical",
                "department": "ICU",
                "risk_category": "Critical",
                "classification": "Ghost",
            },
            {
                "asset_id": "EQ-10002",
                "equipment_type": "Infusion Pump",
                "manufacturer": "Baxter",
                "department": "ICU",
                "risk_category": "Critical",
                "classification": "Clean",
            },
            {
                "asset_id": "EQ-10003",
                "equipment_type": "Patient Monitor",
                "manufacturer": "Philips Healthcare",
                "department": "Emergency",
                "risk_category": "Medium",
                "classification": "Suspect",
            },
        ]
    return pd.DataFrame(assets)


def _make_contracts_df(
    contracts: list[dict] | None = None,
) -> pd.DataFrame:
    """Create a contracts DataFrame for testing."""
    if contracts is None:
        contracts = [
            {
                "contract_id": "CTR-0001",
                "contract_name": "Ventilator Service",
                "vendor_name": "TRIMEDX",
                "asset_id": "EQ-10001",
                "equipment_type": "Ventilator",
                "coverage_type": "Full Service",
                "monthly_cost": 500.0,
                "annual_cost": 6000.0,
                "contract_start_date": "2024-01-01",
                "contract_end_date": "2025-12-31",
                "response_time_sla": "4hr",
                "includes_parts": True,
            },
            {
                "contract_id": "CTR-0002",
                "contract_name": "Pump Service",
                "vendor_name": "Agiliti",
                "asset_id": "EQ-10002",
                "equipment_type": "Infusion Pump",
                "coverage_type": "PM Only",
                "monthly_cost": 50.0,
                "annual_cost": 600.0,
                "contract_start_date": "2024-01-01",
                "contract_end_date": "2025-12-31",
                "response_time_sla": "8hr",
                "includes_parts": False,
            },
            {
                "contract_id": "CTR-0003",
                "contract_name": "Monitor Service",
                "vendor_name": "TRIMEDX",
                "asset_id": "EQ-10003",
                "equipment_type": "Patient Monitor",
                "coverage_type": "Full Service",
                "monthly_cost": 200.0,
                "annual_cost": 2400.0,
                "contract_start_date": "2024-01-01",
                "contract_end_date": "2025-12-31",
                "response_time_sla": "4hr",
                "includes_parts": True,
            },
        ]
    return pd.DataFrame(contracts)


class TestGhostContractCost:
    """Tests for ghost contract cost calculation."""

    def test_calculates_ghost_cost(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = calculate_ghost_contract_cost(
            classified, contracts
        )
        assert result["ghost_annual_cost"] == 6000.0

    def test_calculates_suspect_cost(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = calculate_ghost_contract_cost(
            classified, contracts
        )
        assert result["suspect_annual_cost"] == 2400.0

    def test_calculates_clean_cost(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = calculate_ghost_contract_cost(
            classified, contracts
        )
        assert result["clean_annual_cost"] == 600.0

    def test_calculates_total_cost(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = calculate_ghost_contract_cost(
            classified, contracts
        )
        assert result["total_annual_cost"] == 9000.0

    def test_zero_ghosts(self) -> None:
        classified = _make_classified_df([
            {
                "asset_id": "EQ-10001",
                "equipment_type": "Ventilator",
                "manufacturer": "Draeger Medical",
                "department": "ICU",
                "risk_category": "Critical",
                "classification": "Clean",
            },
        ])
        contracts = _make_contracts_df([
            {
                "contract_id": "CTR-0001",
                "vendor_name": "TRIMEDX",
                "asset_id": "EQ-10001",
                "equipment_type": "Ventilator",
                "coverage_type": "Full Service",
                "monthly_cost": 500.0,
                "annual_cost": 6000.0,
                "contract_start_date": "2024-01-01",
                "contract_end_date": "2025-12-31",
                "response_time_sla": "4hr",
                "includes_parts": True,
            },
        ])
        result = calculate_ghost_contract_cost(
            classified, contracts
        )
        assert result["ghost_annual_cost"] == 0.0


class TestBreakdownByEquipmentType:
    """Tests for equipment type breakdown."""

    def test_returns_correct_types(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = breakdown_by_equipment_type(classified, contracts)
        assert len(result) == 1
        assert result.iloc[0]["equipment_type"] == "Ventilator"
        assert result.iloc[0]["annual_cost"] == 6000.0

    def test_empty_when_no_ghosts(self) -> None:
        classified = _make_classified_df([
            {
                "asset_id": "EQ-10001",
                "equipment_type": "Ventilator",
                "manufacturer": "Draeger Medical",
                "department": "ICU",
                "risk_category": "Critical",
                "classification": "Clean",
            },
        ])
        contracts = _make_contracts_df()
        result = breakdown_by_equipment_type(classified, contracts)
        assert len(result) == 0


class TestBreakdownByVendor:
    """Tests for vendor breakdown."""

    def test_returns_vendor_summary(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = breakdown_by_vendor(classified, contracts)
        assert len(result) == 2

    def test_calculates_waste_percentage(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = breakdown_by_vendor(classified, contracts)
        trimedx = result[
            result["vendor_name"] == "TRIMEDX"
        ].iloc[0]
        assert trimedx["ghost_devices"] == 1
        assert trimedx["pct_waste"] > 0


class TestBreakdownByCoverageType:
    """Tests for coverage type breakdown."""

    def test_returns_coverage_summary(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = breakdown_by_coverage_type(classified, contracts)
        assert len(result) == 1
        assert result.iloc[0]["coverage_type"] == "Full Service"


class TestBreakdownByRiskCategory:
    """Tests for risk category breakdown."""

    def test_returns_risk_summary(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = breakdown_by_risk_category(classified, contracts)
        assert len(result) == 1
        assert result.iloc[0]["risk_category"] == "Critical"


class TestRightSizing:
    """Tests for contract right-sizing projection."""

    def test_calculates_savings(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = calculate_right_sizing(classified, contracts)
        assert result["current_annual_total"] == 9000.0
        assert result["annual_savings"] == 6000.0
        assert result["projected_annual_total"] == 3000.0

    def test_calculates_percentage(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = calculate_right_sizing(classified, contracts)
        expected_pct = round(6000.0 / 9000.0 * 100, 1)
        assert result["pct_reduction"] == expected_pct


class TestCostPerDevice:
    """Tests for cost-per-device comparison."""

    def test_calculates_ghost_cpd(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = calculate_cost_per_device(classified, contracts)
        assert result["ghost_cost_per_device"] == 6000.0

    def test_calculates_clean_cpd(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = calculate_cost_per_device(classified, contracts)
        assert result["clean_cost_per_device"] == 600.0

    def test_handles_no_ghosts(self) -> None:
        classified = _make_classified_df([
            {
                "asset_id": "EQ-10001",
                "equipment_type": "Ventilator",
                "manufacturer": "Draeger Medical",
                "department": "ICU",
                "risk_category": "Critical",
                "classification": "Clean",
            },
        ])
        contracts = _make_contracts_df([
            {
                "contract_id": "CTR-0001",
                "vendor_name": "TRIMEDX",
                "asset_id": "EQ-10001",
                "equipment_type": "Ventilator",
                "coverage_type": "Full Service",
                "monthly_cost": 500.0,
                "annual_cost": 6000.0,
                "contract_start_date": "2024-01-01",
                "contract_end_date": "2025-12-31",
                "response_time_sla": "4hr",
                "includes_parts": True,
            },
        ])
        result = calculate_cost_per_device(classified, contracts)
        assert result["ghost_cost_per_device"] == 0.0


class TestFullImpactAnalysis:
    """Tests for the complete impact analysis."""

    def test_returns_all_keys(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = generate_full_impact_analysis(
            classified, contracts
        )
        expected_keys = {
            "cost_summary",
            "right_sizing",
            "cost_per_device",
            "by_equipment_type",
            "by_vendor",
            "by_coverage_type",
            "by_risk_category",
        }
        assert set(result.keys()) == expected_keys

    def test_consistent_totals(self) -> None:
        classified = _make_classified_df()
        contracts = _make_contracts_df()
        result = generate_full_impact_analysis(
            classified, contracts
        )
        cost = result["cost_summary"]
        rs = result["right_sizing"]
        assert cost["total_annual_cost"] == rs["current_annual_total"]
        assert cost["ghost_annual_cost"] == rs["annual_savings"]
