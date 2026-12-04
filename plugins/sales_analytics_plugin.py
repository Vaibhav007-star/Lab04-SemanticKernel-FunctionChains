"""Semantic Kernel plugin for computing revenue KPIs and detecting sales anomalies."""

import json
from pathlib import Path
from typing import Annotated

import pandas as pd
from semantic_kernel.functions import kernel_function


class SalesAnalyticsPlugin:
    """Plugin providing revenue aggregation, margin KPIs, and anomaly detection."""

    @kernel_function(
        name="calculate_revenue_kpis",
        description=(
            "Takes cleaned sales JSON from validate_and_clean_sales, computes "
            "revenue, cost, profit, and profit margin KPIs overall and by category/region."
        ),
    )
    def calculate_revenue_kpis(
        self,
        cleaned_data_json: Annotated[
            str, "JSON string output from validate_and_clean_sales."
        ],
        output_json_path: Annotated[
            str, "Optional path to save the intermediate KPI JSON."
        ] = "",
    ) -> Annotated[str, "JSON string containing computed sales and profit KPIs."]:
        """Compute financial KPIs, category/region breakdowns, and top products."""
        if not cleaned_data_json or not isinstance(cleaned_data_json, str):
            raise ValueError("cleaned_data_json must be a non-empty JSON string.")

        try:
            data = json.loads(cleaned_data_json)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON input to calculate_revenue_kpis: {exc}") from exc

        records = data.get("records")
        if not records or not isinstance(records, list):
            raise ValueError("Input JSON must contain a non-empty 'records' list.")

        df = pd.DataFrame(records)
        required = {"order_id", "region", "category", "product", "quantity", "unit_price", "cost_price"}
        missing = sorted(required - set(df.columns))
        if missing:
            raise ValueError(f"Records missing required fields: {', '.join(missing)}")

        df["revenue"] = (df["quantity"] * df["unit_price"]).round(2)
        df["total_cost"] = (df["quantity"] * df["cost_price"]).round(2)
        df["profit"] = (df["revenue"] - df["total_cost"]).round(2)
        df["margin_pct"] = ((df["profit"] / df["revenue"]) * 100).round(2)

        total_revenue = float(round(df["revenue"].sum(), 2))
        total_cost = float(round(df["total_cost"].sum(), 2))
        total_profit = float(round(df["profit"].sum(), 2))
        overall_margin = round((total_profit / total_revenue) * 100, 2) if total_revenue > 0 else 0.0

        by_category = (
            df.groupby("category", as_index=False)
            .agg(
                orders=("order_id", "count"),
                units=("quantity", "sum"),
                revenue=("revenue", "sum"),
                profit=("profit", "sum"),
            )
            .sort_values("revenue", ascending=False)
        )
        by_category["margin_pct"] = (
            (by_category["profit"] / by_category["revenue"]) * 100
        ).round(2)
        by_category["revenue"] = by_category["revenue"].round(2)
        by_category["profit"] = by_category["profit"].round(2)

        by_region = (
            df.groupby("region", as_index=False)
            .agg(
                orders=("order_id", "count"),
                units=("quantity", "sum"),
                revenue=("revenue", "sum"),
                profit=("profit", "sum"),
            )
            .sort_values("revenue", ascending=False)
        )
        by_region["margin_pct"] = (
            (by_region["profit"] / by_region["revenue"]) * 100
        ).round(2)
        by_region["revenue"] = by_region["revenue"].round(2)
        by_region["profit"] = by_region["profit"].round(2)

        top_products = (
            df.groupby("product", as_index=False)
            .agg(units=("quantity", "sum"), revenue=("revenue", "sum"), profit=("profit", "sum"))
            .sort_values("revenue", ascending=False)
            .head(3)
        )
        top_products["revenue"] = top_products["revenue"].round(2)
        top_products["profit"] = top_products["profit"].round(2)

        kpis = {
            "cleaning_summary": data.get("cleaning_summary", {}),
            "overall_kpis": {
                "total_orders": int(len(df)),
                "total_units_sold": int(df["quantity"].sum()),
                "total_revenue": total_revenue,
                "total_cost": total_cost,
                "total_profit": total_profit,
                "overall_margin_pct": overall_margin,
                "average_order_value": round(total_revenue / len(df), 2),
            },
            "by_category": by_category.to_dict(orient="records"),
            "by_region": by_region.to_dict(orient="records"),
            "top_products": top_products.to_dict(orient="records"),
        }

        result_json = json.dumps(kpis, indent=2)
        if output_json_path:
            out_path = Path(output_json_path)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(result_json, encoding="utf-8")

        return result_json

    @kernel_function(
        name="detect_sales_anomalies",
        description=(
            "Detects unusually high-revenue orders (IQR upper bound) and low-margin "
            "orders (< 35% profit margin) from cleaned sales JSON."
        ),
    )
    def detect_sales_anomalies(
        self,
        cleaned_data_json: Annotated[
            str, "JSON string output from validate_and_clean_sales."
        ],
    ) -> Annotated[str, "JSON string listing detected high-value and low-margin anomalies."]:
        """Flag statistical revenue outliers and low-margin transactions."""
        if not cleaned_data_json or not isinstance(cleaned_data_json, str):
            raise ValueError("cleaned_data_json must be a non-empty JSON string.")

        data = json.loads(cleaned_data_json)
        records = data.get("records", [])
        if not records:
            raise ValueError("Input JSON must contain a non-empty 'records' list.")

        df = pd.DataFrame(records)
        df["revenue"] = (df["quantity"] * df["unit_price"]).round(2)
        df["profit"] = (df["revenue"] - df["quantity"] * df["cost_price"]).round(2)
        df["margin_pct"] = ((df["profit"] / df["revenue"]) * 100).round(2)

        q1 = df["revenue"].quantile(0.25)
        q3 = df["revenue"].quantile(0.75)
        upper_bound = round(float(q3 + 1.5 * (q3 - q1)), 2)

        high_outliers = df[df["revenue"] > upper_bound][
            ["order_id", "product", "region", "revenue", "margin_pct"]
        ].to_dict(orient="records")

        low_margin = df[df["margin_pct"] < 35.0][
            ["order_id", "product", "category", "revenue", "margin_pct"]
        ].to_dict(orient="records")

        return json.dumps(
            {
                "iqr_revenue_upper_bound": upper_bound,
                "high_revenue_outliers": high_outliers,
                "low_margin_orders_under_35pct": low_margin,
            },
            indent=2,
        )
