"""Financial impact analysis for ghost assets on service contracts.

Calculates contract cost waste attributed to ghost and suspect assets,
generates vendor-level summaries, and projects right-sizing savings.
"""
from __future__ import annotations

from typing import Any

import pandas as pd


def calculate_ghost_contract_cost(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> dict[str, Any]:
    """Calculate total contract cost attributed to ghost assets.

    Args:
        classified_df: DataFrame with classification column from
            ghost detection pipeline.
        contracts_df: Service contract coverage DataFrame.

    Returns:
        Dict with ghost_annual_cost, suspect_annual_cost,
        clean_annual_cost, and total_annual_cost.
    """
    merged = contracts_df.merge(
        classified_df[["asset_id", "classification"]],
        on="asset_id",
        how="left",
    )
    merged["classification"] = merged["classification"].fillna("Clean")

    ghost_cost = float(
        merged.loc[
            merged["classification"] == "Ghost", "annual_cost"
        ].sum()
    )
    suspect_cost = float(
        merged.loc[
            merged["classification"] == "Suspect", "annual_cost"
        ].sum()
    )
    clean_cost = float(
        merged.loc[
            merged["classification"] == "Clean", "annual_cost"
        ].sum()
    )
    total_cost = float(merged["annual_cost"].sum())

    return {
        "ghost_annual_cost": ghost_cost,
        "suspect_annual_cost": suspect_cost,
        "clean_annual_cost": clean_cost,
        "total_annual_cost": total_cost,
    }


def breakdown_by_equipment_type(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> pd.DataFrame:
    """Break down ghost-asset contract cost by equipment type.

    Args:
        classified_df: DataFrame with classification column.
        contracts_df: Service contract coverage DataFrame.

    Returns:
        DataFrame with equipment_type, ghost_devices, annual_cost.
    """
    ghost_ids = set(
        classified_df.loc[
            classified_df["classification"] == "Ghost", "asset_id"
        ]
    )
    ghost_contracts = contracts_df[
        contracts_df["asset_id"].isin(ghost_ids)
    ]

    if len(ghost_contracts) == 0:
        return pd.DataFrame(
            columns=[
                "equipment_type", "ghost_devices", "annual_cost",
            ]
        )

    summary = (
        ghost_contracts.groupby("equipment_type")
        .agg(
            ghost_devices=("asset_id", "nunique"),
            annual_cost=("annual_cost", "sum"),
        )
        .reset_index()
        .sort_values("annual_cost", ascending=False)
        .reset_index(drop=True)
    )
    summary["annual_cost"] = summary["annual_cost"].round(2)
    return summary


def breakdown_by_vendor(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> pd.DataFrame:
    """Break down ghost-asset contract cost by contract vendor.

    Args:
        classified_df: DataFrame with classification column.
        contracts_df: Service contract coverage DataFrame.

    Returns:
        DataFrame with vendor_name, total_devices, ghost_devices,
        annual_cost_on_ghosts, and pct_waste.
    """
    merged = contracts_df.merge(
        classified_df[["asset_id", "classification"]],
        on="asset_id",
        how="left",
    )
    merged["classification"] = merged["classification"].fillna("Clean")

    vendor_total = (
        merged.groupby("vendor_name")
        .agg(
            total_devices=("asset_id", "nunique"),
            total_annual_cost=("annual_cost", "sum"),
        )
        .reset_index()
    )

    ghost_merged = merged[merged["classification"] == "Ghost"]
    vendor_ghost = (
        ghost_merged.groupby("vendor_name")
        .agg(
            ghost_devices=("asset_id", "nunique"),
            annual_cost_on_ghosts=("annual_cost", "sum"),
        )
        .reset_index()
    )

    summary = vendor_total.merge(
        vendor_ghost, on="vendor_name", how="left"
    )
    summary["ghost_devices"] = (
        summary["ghost_devices"].fillna(0).astype(int)
    )
    summary["annual_cost_on_ghosts"] = (
        summary["annual_cost_on_ghosts"].fillna(0).round(2)
    )
    summary["pct_waste"] = (
        (
            summary["annual_cost_on_ghosts"]
            / summary["total_annual_cost"]
            * 100
        )
        .fillna(0)
        .round(1)
    )
    summary["total_annual_cost"] = (
        summary["total_annual_cost"].round(2)
    )
    summary = summary.sort_values(
        "annual_cost_on_ghosts", ascending=False
    ).reset_index(drop=True)

    return summary


def breakdown_by_coverage_type(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> pd.DataFrame:
    """Break down ghost-asset contract cost by coverage type.

    Args:
        classified_df: DataFrame with classification column.
        contracts_df: Service contract coverage DataFrame.

    Returns:
        DataFrame with coverage_type, ghost_devices, annual_cost.
    """
    ghost_ids = set(
        classified_df.loc[
            classified_df["classification"] == "Ghost", "asset_id"
        ]
    )
    ghost_contracts = contracts_df[
        contracts_df["asset_id"].isin(ghost_ids)
    ]

    if len(ghost_contracts) == 0:
        return pd.DataFrame(
            columns=[
                "coverage_type", "ghost_devices", "annual_cost",
            ]
        )

    summary = (
        ghost_contracts.groupby("coverage_type")
        .agg(
            ghost_devices=("asset_id", "nunique"),
            annual_cost=("annual_cost", "sum"),
        )
        .reset_index()
        .sort_values("annual_cost", ascending=False)
        .reset_index(drop=True)
    )
    summary["annual_cost"] = summary["annual_cost"].round(2)
    return summary


def breakdown_by_risk_category(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> pd.DataFrame:
    """Break down ghost-asset contract cost by risk category.

    Args:
        classified_df: DataFrame with classification column.
        contracts_df: Service contract coverage DataFrame.

    Returns:
        DataFrame with risk_category, ghost_devices, annual_cost.
    """
    ghost_assets = classified_df[
        classified_df["classification"] == "Ghost"
    ][["asset_id", "risk_category"]]

    ghost_contracts = contracts_df.merge(
        ghost_assets, on="asset_id", how="inner"
    )

    if len(ghost_contracts) == 0:
        return pd.DataFrame(
            columns=[
                "risk_category", "ghost_devices", "annual_cost",
            ]
        )

    summary = (
        ghost_contracts.groupby("risk_category")
        .agg(
            ghost_devices=("asset_id", "nunique"),
            annual_cost=("annual_cost", "sum"),
        )
        .reset_index()
        .sort_values("annual_cost", ascending=False)
        .reset_index(drop=True)
    )
    summary["annual_cost"] = summary["annual_cost"].round(2)
    return summary


def calculate_right_sizing(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> dict[str, Any]:
    """Calculate contract right-sizing projection.

    Args:
        classified_df: DataFrame with classification column.
        contracts_df: Service contract coverage DataFrame.

    Returns:
        Dict with current_total, projected_total,
        savings, and pct_reduction.
    """
    cost_summary = calculate_ghost_contract_cost(
        classified_df, contracts_df
    )

    current_total = cost_summary["total_annual_cost"]
    ghost_savings = cost_summary["ghost_annual_cost"]
    projected_total = current_total - ghost_savings

    pct_reduction = 0.0
    if current_total > 0:
        pct_reduction = round(
            ghost_savings / current_total * 100, 1
        )

    return {
        "current_annual_total": round(current_total, 2),
        "projected_annual_total": round(projected_total, 2),
        "annual_savings": round(ghost_savings, 2),
        "pct_reduction": pct_reduction,
    }


def calculate_cost_per_device(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> dict[str, float]:
    """Calculate average contract cost per device for ghost vs clean.

    Args:
        classified_df: DataFrame with classification column.
        contracts_df: Service contract coverage DataFrame.

    Returns:
        Dict with ghost_cost_per_device and clean_cost_per_device.
    """
    merged = contracts_df.merge(
        classified_df[["asset_id", "classification"]],
        on="asset_id",
        how="left",
    )
    merged["classification"] = merged["classification"].fillna("Clean")

    ghost = merged[merged["classification"] == "Ghost"]
    clean = merged[merged["classification"] == "Clean"]

    ghost_devices = ghost["asset_id"].nunique()
    clean_devices = clean["asset_id"].nunique()

    ghost_cpd = 0.0
    if ghost_devices > 0:
        ghost_cpd = round(
            float(ghost["annual_cost"].sum()) / ghost_devices, 2
        )

    clean_cpd = 0.0
    if clean_devices > 0:
        clean_cpd = round(
            float(clean["annual_cost"].sum()) / clean_devices, 2
        )

    return {
        "ghost_cost_per_device": ghost_cpd,
        "clean_cost_per_device": clean_cpd,
    }


def generate_full_impact_analysis(
    classified_df: pd.DataFrame,
    contracts_df: pd.DataFrame,
) -> dict[str, Any]:
    """Run complete financial impact analysis.

    Args:
        classified_df: DataFrame with classification column.
        contracts_df: Service contract coverage DataFrame.

    Returns:
        Dict containing all financial analysis results.
    """
    return {
        "cost_summary": calculate_ghost_contract_cost(
            classified_df, contracts_df
        ),
        "right_sizing": calculate_right_sizing(
            classified_df, contracts_df
        ),
        "cost_per_device": calculate_cost_per_device(
            classified_df, contracts_df
        ),
        "by_equipment_type": breakdown_by_equipment_type(
            classified_df, contracts_df
        ),
        "by_vendor": breakdown_by_vendor(
            classified_df, contracts_df
        ),
        "by_coverage_type": breakdown_by_coverage_type(
            classified_df, contracts_df
        ),
        "by_risk_category": breakdown_by_risk_category(
            classified_df, contracts_df
        ),
    }
