"""Main application demonstrating Semantic Kernel plugins, service wrapper,
individual function execution, sequential function chains, and error handling.
"""

import asyncio
import json

from service_wrapper import SemanticKernelServiceWrapper


def print_banner(title: str) -> None:
    """Print a formatted section banner."""
    print("\n" + "=" * 72)
    print(title)
    print("=" * 72)


async def main() -> None:
    wrapper = SemanticKernelServiceWrapper()

    print_banner("1. REGISTERED SEMANTIC KERNEL PLUGINS & FUNCTIONS")
    for plugin_name, funcs in wrapper.list_registered_functions().items():
        print(f"  - {plugin_name}: {', '.join(funcs)}")

    # ------------------------------------------------------------------
    # Experiment 1: Individual Function Execution
    # ------------------------------------------------------------------
    print_banner("2. INDIVIDUAL FUNCTION EXECUTION (CLEANING + ANOMALIES)")
    cleaned_json = await wrapper.execute_function(
        plugin_name="SalesCleaning",
        function_name="validate_and_clean_sales",
        csv_path="data/retail_sales.csv",
    )
    cleaned_payload = json.loads(cleaned_json)
    print("Cleaning Summary:", json.dumps(cleaned_payload["cleaning_summary"], indent=2))

    anomalies_json = await wrapper.execute_function(
        plugin_name="SalesAnalytics",
        function_name="detect_sales_anomalies",
        cleaned_data_json=cleaned_json,
    )
    print("Anomaly Detection Output:\n", anomalies_json)

    # ------------------------------------------------------------------
    # Experiment 2: Complete 3-Step Function Chain on Clean Dataset
    # ------------------------------------------------------------------
    print_banner("3. FULL 3-STEP FUNCTION CHAIN (data/retail_sales.csv)")
    chain_result = await wrapper.run_sales_intelligence_pipeline(
        csv_path="data/retail_sales.csv",
        output_dir="outputs",
        report_title="Retail Sales & Revenue Intelligence Report (Primary Dataset)",
    )

    for step_info in chain_result["intermediate_results"]:
        print(
            f"  [Step {step_info['step']}] {step_info['plugin']}.{step_info['function']} "
            f"-> output length: {len(step_info['output'])} chars"
        )

    step2_kpis = json.loads(chain_result["intermediate_results"][1]["output"])
    print("\nIntermediate Step 2 Overall KPIs:")
    print(json.dumps(step2_kpis["overall_kpis"], indent=2))

    print("\nFinal Step 3 Executive Report:\n")
    print(chain_result["final_output"])

    # ------------------------------------------------------------------
    # Experiment 3: Function Chain on Messy Dataset (Missing/Invalid Data)
    # ------------------------------------------------------------------
    print_banner("4. FUNCTION CHAIN ON MESSY DATASET (data/retail_sales_messy.csv)")
    messy_result = await wrapper.run_sales_intelligence_pipeline(
        csv_path="data/retail_sales_messy.csv",
        output_dir="outputs",
        report_title="Retail Sales Intelligence Report (Messy Dataset Recovery)",
    )
    messy_step1 = json.loads(messy_result["intermediate_results"][0]["output"])
    print("Messy Dataset Cleaning Summary:")
    print(json.dumps(messy_step1["cleaning_summary"], indent=2))
    print("\nMessy Dataset Final Report:\n")
    print(messy_result["final_output"])

    # ------------------------------------------------------------------
    # Experiment 4: Input Validation & Error Handling Tests
    # ------------------------------------------------------------------
    print_banner("5. ERROR HANDLING & VALIDATION TESTS")
    error_cases = [
        (
            "Missing CSV file",
            wrapper.execute_function(
                "SalesCleaning",
                "validate_and_clean_sales",
                csv_path="data/non_existent.csv",
            ),
        ),
        (
            "Malformed JSON to calculate_revenue_kpis",
            wrapper.execute_function(
                "SalesAnalytics",
                "calculate_revenue_kpis",
                cleaned_data_json="{invalid-json",
            ),
        ),
        (
            "Unknown plugin invocation",
            wrapper.execute_function("UnknownPlugin", "some_func"),
        ),
    ]

    for label, coro in error_cases:
        try:
            await coro
        except Exception as exc:
            print(f"  [PASS] {label} -> {type(exc).__name__}: {exc}")


if __name__ == "__main__":
    asyncio.run(main())
