"""Semantic Kernel plugin for validating and cleaning retail sales CSV data."""

import json
from pathlib import Path
from typing import Annotated

import pandas as pd
from semantic_kernel.functions import kernel_function

REQUIRED_COLUMNS = {
    "order_id",
    "order_date",
    "region",
    "category",
    "product",
    "quantity",
    "unit_price",
    "cost_price",
    "status",
}


class SalesCleaningPlugin:
    """Plugin providing data validation and cleaning functions for retail sales."""

    @kernel_function(
        name="validate_and_clean_sales",
        description=(
            "Loads a retail sales CSV file, validates required columns, removes "
            "cancelled or invalid rows, imputes missing non-critical fields, and "
            "returns cleaned records plus a cleaning summary as JSON."
        ),
    )
    def validate_and_clean_sales(
        self,
        csv_path: Annotated[str, "Path to the input retail sales CSV file."],
        output_csv_path: Annotated[
            str, "Optional path to save the intermediate cleaned CSV."
        ] = "",
    ) -> Annotated[str, "JSON string containing cleaned records and cleaning summary."]:
        """Validate, standardize, and clean raw retail sales CSV records."""
        if not csv_path or not isinstance(csv_path, str):
            raise ValueError("csv_path must be a non-empty string.")

        path = Path(csv_path)
        if not path.exists() or not path.is_file():
            raise FileNotFoundError(f"Input dataset not found: {csv_path}")

        df = pd.read_csv(path)
        if df.empty:
            raise ValueError(f"Input dataset is empty: {csv_path}")

        missing_cols = sorted(REQUIRED_COLUMNS - set(df.columns))
        if missing_cols:
            raise ValueError(
                f"Dataset is missing required columns: {', '.join(missing_cols)}"
            )

        initial_rows = len(df)

        # Standardize string columns
        for col in ("order_id", "region", "category", "product", "status"):
            df[col] = df[col].astype("string").str.strip()

        df["region"] = df["region"].fillna("Unknown").replace("", "Unknown").str.title()
        df["category"] = df["category"].fillna("Uncategorized").str.title()
        df["product"] = df["product"].fillna("Unknown Product")
        df["status"] = df["status"].fillna("Unknown").str.title()

        # Filter out non-completed orders (e.g., Cancelled)
        completed_mask = df["status"] == "Completed"
        cancelled_removed = int((~completed_mask).sum())
        df = df[completed_mask].copy()

        # Coerce numeric columns and drop rows with invalid/missing quantity or unit_price
        for num_col in ("quantity", "unit_price", "cost_price"):
            df[num_col] = pd.to_numeric(df[num_col], errors="coerce")

        valid_numeric_mask = (
            df["quantity"].notna()
            & (df["quantity"] > 0)
            & df["unit_price"].notna()
            & (df["unit_price"] > 0)
        )
        invalid_removed = int((~valid_numeric_mask).sum())
        df = df[valid_numeric_mask].copy()

        # Impute missing or negative cost_price with median category cost or 0.0
        imputed_costs = int((df["cost_price"].isna() | (df["cost_price"] < 0)).sum())
        if imputed_costs > 0:
            median_cost = df.loc[df["cost_price"] >= 0, "cost_price"].median()
            fallback_cost = 0.0 if pd.isna(median_cost) else float(round(median_cost, 2))
            df.loc[df["cost_price"].isna() | (df["cost_price"] < 0), "cost_price"] = (
                fallback_cost
            )

        df["quantity"] = df["quantity"].astype(int)
        df["unit_price"] = df["unit_price"].round(2)
        df["cost_price"] = df["cost_price"].round(2)

        if df.empty:
            raise ValueError("No valid completed sales records remain after cleaning.")

        if output_csv_path:
            out_path = Path(output_csv_path)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            df.to_csv(out_path, index=False)

        payload = {
            "cleaning_summary": {
                "source_file": str(path),
                "initial_rows": initial_rows,
                "cancelled_or_non_completed_removed": cancelled_removed,
                "invalid_numeric_rows_removed": invalid_removed,
                "imputed_cost_rows": imputed_costs,
                "final_valid_rows": len(df),
            },
            "records": df.to_dict(orient="records"),
        }
        return json.dumps(payload, indent=2)
