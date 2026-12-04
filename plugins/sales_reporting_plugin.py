"""Semantic Kernel plugin for generating executive sales summary reports."""

import json
from pathlib import Path
from typing import Annotated

from semantic_kernel.functions import kernel_function


class SalesReportingPlugin:
    """Plugin that formats KPI JSON into a structured executive report."""

    @kernel_function(
        name="generate_executive_report",
        description=(
            "Takes KPI JSON from calculate_revenue_kpis and generates a structured "
            "executive summary report with recommendations."
        ),
    )
    def generate_executive_report(
        self,
        kpi_data_json: Annotated[
            str, "JSON string output from calculate_revenue_kpis."
        ],
        report_title: Annotated[
            str, "Title for the executive report."
        ] = "Retail Sales & Revenue Intelligence Report",
        output_report_path: Annotated[
            str, "Optional file path to save the generated Markdown report."
        ] = "",
    ) -> Annotated[str, "Formatted executive summary report."]:
        """Build a formatted Markdown executive report from computed sales KPIs."""
        if not kpi_data_json or not isinstance(kpi_data_json, str):
            raise ValueError("kpi_data_json must be a non-empty JSON string.")

        try:
            data = json.loads(kpi_data_json)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Invalid JSON input to generate_executive_report: {exc}") from exc

        overall = data.get("overall_kpis")
        if not overall:
            raise ValueError("KPI JSON is missing 'overall_kpis'.")

        cleaning = data.get("cleaning_summary", {})
        by_category = data.get("by_category", [])
        by_region = data.get("by_region", [])
        top_products = data.get("top_products", [])

        lines = [
            f"# {report_title}",
            "",
            "## 1. Data Quality & Cleaning Summary",
            f"- Source File: `{cleaning.get('source_file', 'N/A')}`",
            f"- Initial Rows: {cleaning.get('initial_rows', 'N/A')}",
            f"- Cancelled/Non-Completed Removed: {cleaning.get('cancelled_or_non_completed_removed', 0)}",
            f"- Invalid Numeric Rows Removed: {cleaning.get('invalid_numeric_rows_removed', 0)}",
            f"- Imputed Cost Rows: {cleaning.get('imputed_cost_rows', 0)}",
            f"- Final Valid Orders Analyzed: {cleaning.get('final_valid_rows', overall['total_orders'])}",
            "",
            "## 2. Overall Financial KPIs",
            f"- Total Orders: {overall['total_orders']}",
            f"- Total Units Sold: {overall['total_units_sold']}",
            f"- Total Revenue: ${overall['total_revenue']:,.2f}",
            f"- Total Cost: ${overall['total_cost']:,.2f}",
            f"- Total Profit: ${overall['total_profit']:,.2f}",
            f"- Overall Profit Margin: {overall['overall_margin_pct']:.2f}%",
            f"- Average Order Value (AOV): ${overall['average_order_value']:,.2f}",
            "",
            "## 3. Performance by Category",
        ]

        for row in by_category:
            lines.append(
                f"- **{row['category']}**: {row['orders']} orders, {row['units']} units | "
                f"Revenue: ${row['revenue']:,.2f} | Profit: ${row['profit']:,.2f} "
                f"({row['margin_pct']:.2f}% margin)"
            )

        lines.extend(["", "## 4. Performance by Region"])
        for row in by_region:
            lines.append(
                f"- **{row['region']}**: {row['orders']} orders, {row['units']} units | "
                f"Revenue: ${row['revenue']:,.2f} | Profit: ${row['profit']:,.2f} "
                f"({row['margin_pct']:.2f}% margin)"
            )

        lines.extend(["", "## 5. Top 3 Products by Revenue"])
        for idx, prod in enumerate(top_products, start=1):
            lines.append(
                f"{idx}. **{prod['product']}** — ${prod['revenue']:,.2f} revenue "
                f"(${prod['profit']:,.2f} profit, {prod['units']} units)"
            )

        # Dynamic recommendations based on actual data
        lines.extend(["", "## 6. Actionable Recommendations"])
        if by_category:
            top_cat = by_category[0]
            lines.append(
                f"- Prioritize inventory and marketing for **{top_cat['category']}**, "
                f"which leads revenue at ${top_cat['revenue']:,.2f}."
            )
            highest_margin_cat = max(by_category, key=lambda c: c["margin_pct"])
            if highest_margin_cat["category"] != top_cat["category"]:
                lines.append(
                    f"- Bundle or upsell **{highest_margin_cat['category']}** "
                    f"(highest margin at {highest_margin_cat['margin_pct']:.2f}%) to boost profitability."
                )
        if by_region:
            lowest_region = by_region[-1]
            lines.append(
                f"- Investigate regional demand in **{lowest_region['region']}** "
                f"(lowest revenue at ${lowest_region['revenue']:,.2f})."
            )

        report_text = "\n".join(lines) + "\n"

        if output_report_path:
            out_path = Path(output_report_path)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(report_text, encoding="utf-8")

        return report_text
