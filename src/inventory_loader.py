"""Load and validate equipment inventory data from CSV files.

Handles schema enforcement, manufacturer name standardization,
date parsing, and data quality reporting for all input data sources.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd


MANUFACTURER_ALIASES: dict[str, str] = {
    "GE": "GE Healthcare",
    "GE Medical": "GE Healthcare",
    "General Electric": "GE Healthcare",
    "Philips": "Philips Healthcare",
    "Philips Medical": "Philips Healthcare",
    "Siemens": "Siemens Healthineers",
    "Siemens Medical": "Siemens Healthineers",
    "Draeger": "Draeger Medical",
    "Dräger": "Draeger Medical",
    "Hill-Rom (Baxter)": "Hill-Rom",
    "Hillrom": "Hill-Rom",
    "BD (Becton Dickinson)": "BD",
    "Becton Dickinson": "BD",
    "Welch Allyn (Hillrom)": "Welch Allyn",
}

INVENTORY_SCHEMA: dict[str, str] = {
    "asset_id": "string",
    "asset_tag": "string",
    "equipment_type": "string",
    "manufacturer": "string",
    "model": "string",
    "serial_number": "string",
    "department": "string",
    "building": "string",
    "floor": "string",
    "room": "string",
    "acquisition_date": "datetime",
    "acquisition_cost": "float",
    "useful_life_years": "int",
    "depreciation_status": "string",
    "equipment_status": "string",
    "risk_category": "string",
    "last_pm_date": "datetime",
    "next_pm_due": "datetime",
    "ownership_type": "string",
}

CONTRACT_SCHEMA: dict[str, str] = {
    "contract_id": "string",
    "contract_name": "string",
    "vendor_name": "string",
    "asset_id": "string",
    "equipment_type": "string",
    "coverage_type": "string",
    "monthly_cost": "float",
    "annual_cost": "float",
    "contract_start_date": "datetime",
    "contract_end_date": "datetime",
    "response_time_sla": "string",
    "includes_parts": "bool",
}

WORK_ORDER_SCHEMA: dict[str, str] = {
    "wo_number": "string",
    "asset_id": "string",
    "wo_date": "datetime",
    "wo_type": "string",
    "technician_id": "string",
    "labor_hours": "float",
    "parts_cost": "float",
    "total_cost": "float",
    "wo_status": "string",
    "failure_code": "string",
    "resolution": "string",
}

CENSUS_SCHEMA: dict[str, str] = {
    "department": "string",
    "department_status": "string",
    "active_beds": "int",
    "equipment_count_benchmark_per_bed": "int",
    "high_risk_equipment_count": "int",
    "notes": "string",
}


def _validate_and_cast(
    df: pd.DataFrame,
    schema: dict[str, str],
    source_name: str,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Validate DataFrame against schema and cast column types.

    Args:
        df: Raw DataFrame to validate.
        schema: Column name to type mapping.
        source_name: Name of the data source for error messages.

    Returns:
        Tuple of (validated DataFrame, quality summary dict).
    """
    quality: dict[str, Any] = {
        "source": source_name,
        "total_rows": len(df),
        "missing_columns": [],
        "extra_columns": [],
        "rows_with_issues": 0,
        "missing_values": {},
    }

    expected_cols = set(schema.keys())
    actual_cols = set(df.columns)
    quality["missing_columns"] = sorted(expected_cols - actual_cols)
    quality["extra_columns"] = sorted(actual_cols - expected_cols)

    for col in expected_cols - actual_cols:
        df[col] = pd.NA

    row_issue_mask = pd.Series(False, index=df.index)

    for col, dtype in schema.items():
        if col not in df.columns:
            continue

        missing_count = int(df[col].isna().sum())
        if missing_count > 0:
            quality["missing_values"][col] = missing_count
            row_issue_mask |= df[col].isna()

        if dtype == "datetime":
            df[col] = pd.to_datetime(df[col], errors="coerce")
        elif dtype == "float":
            df[col] = pd.to_numeric(df[col], errors="coerce")
        elif dtype == "int":
            df[col] = pd.to_numeric(
                df[col], errors="coerce"
            ).astype("Int64")
        elif dtype == "bool":
            df[col] = df[col].astype(bool)
        elif dtype == "string":
            df[col] = df[col].astype(str).replace("nan", pd.NA)

    quality["rows_with_issues"] = int(row_issue_mask.sum())
    return df, quality


def _standardize_manufacturers(df: pd.DataFrame) -> pd.DataFrame:
    """Standardize manufacturer names using known aliases.

    Args:
        df: DataFrame with a 'manufacturer' column.

    Returns:
        DataFrame with standardized manufacturer names.
    """
    if "manufacturer" not in df.columns:
        return df
    df["manufacturer"] = df["manufacturer"].replace(MANUFACTURER_ALIASES)
    return df


def load_equipment_inventory(
    file_path: Path,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load and validate equipment inventory CSV.

    Args:
        file_path: Path to the equipment inventory CSV file.

    Returns:
        Tuple of (validated DataFrame, data quality summary).

    Raises:
        FileNotFoundError: If the file does not exist.
        pd.errors.EmptyDataError: If the file is empty.
    """
    df = pd.read_csv(file_path)
    df = _standardize_manufacturers(df)
    df, quality = _validate_and_cast(
        df, INVENTORY_SCHEMA, "equipment_inventory"
    )
    return df, quality


def load_service_contracts(
    file_path: Path,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load and validate service contract coverage CSV.

    Args:
        file_path: Path to the service contract CSV file.

    Returns:
        Tuple of (validated DataFrame, data quality summary).

    Raises:
        FileNotFoundError: If the file does not exist.
        pd.errors.EmptyDataError: If the file is empty.
    """
    df = pd.read_csv(file_path)
    df, quality = _validate_and_cast(
        df, CONTRACT_SCHEMA, "service_contracts"
    )
    return df, quality


def load_work_orders(
    file_path: Path,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load and validate work order history CSV.

    Args:
        file_path: Path to the work order history CSV file.

    Returns:
        Tuple of (validated DataFrame, data quality summary).

    Raises:
        FileNotFoundError: If the file does not exist.
        pd.errors.EmptyDataError: If the file is empty.
    """
    df = pd.read_csv(file_path)
    df, quality = _validate_and_cast(
        df, WORK_ORDER_SCHEMA, "work_orders"
    )
    return df, quality


def load_department_census(
    file_path: Path,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load and validate department census CSV.

    Args:
        file_path: Path to the department census CSV file.

    Returns:
        Tuple of (validated DataFrame, data quality summary).

    Raises:
        FileNotFoundError: If the file does not exist.
        pd.errors.EmptyDataError: If the file is empty.
    """
    df = pd.read_csv(file_path)
    df, quality = _validate_and_cast(
        df, CENSUS_SCHEMA, "department_census"
    )
    return df, quality


def load_all_data(
    data_dir: Path,
) -> tuple[
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    pd.DataFrame,
    list[dict[str, Any]],
]:
    """Load all data sources from a directory.

    Args:
        data_dir: Path to directory containing all CSV files.

    Returns:
        Tuple of (inventory_df, contracts_df, work_orders_df,
        census_df, list of quality summaries).

    Raises:
        FileNotFoundError: If any required file is missing.
    """
    inventory_df, inv_quality = load_equipment_inventory(
        data_dir / "equipment_inventory.csv"
    )
    contracts_df, ctr_quality = load_service_contracts(
        data_dir / "service_contract_coverage.csv"
    )
    work_orders_df, wo_quality = load_work_orders(
        data_dir / "work_order_history.csv"
    )
    census_df, census_quality = load_department_census(
        data_dir / "department_census.csv"
    )

    quality_summaries = [
        inv_quality, ctr_quality, wo_quality, census_quality,
    ]

    return (
        inventory_df,
        contracts_df,
        work_orders_df,
        census_df,
        quality_summaries,
    )
