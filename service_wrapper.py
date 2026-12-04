"""Semantic Kernel Service Wrapper for orchestrating function chains."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from semantic_kernel import Kernel
from semantic_kernel.functions import KernelArguments

from plugins import (
    SalesAnalyticsPlugin,
    SalesCleaningPlugin,
    SalesReportingPlugin,
)


@dataclass(frozen=True)
class ChainStep:
    """Represents a single step in a sequential Semantic Kernel function chain."""

    plugin_name: str
    function_name: str
    input_arg_name: str | None = None
    static_args: dict[str, Any] | None = None


class SemanticKernelServiceWrapper:
    """Service wrapper that initializes Semantic Kernel, registers plugins,
    and executes individual functions or sequential function chains.
    """

    def __init__(self) -> None:
        self.kernel = Kernel()
        self._register_default_plugins()

    def _register_default_plugins(self) -> None:
        """Register all domain plugins on the Semantic Kernel instance."""
        self.kernel.add_plugin(SalesCleaningPlugin(), plugin_name="SalesCleaning")
        self.kernel.add_plugin(SalesAnalyticsPlugin(), plugin_name="SalesAnalytics")
        self.kernel.add_plugin(SalesReportingPlugin(), plugin_name="SalesReporting")

    def list_registered_functions(self) -> dict[str, list[str]]:
        """Return a mapping of registered plugin names to their function names."""
        catalog: dict[str, list[str]] = {}
        for plugin_name, plugin in self.kernel.plugins.items():
            catalog[plugin_name] = list(plugin.functions.keys())
        return catalog

    async def execute_function(
        self,
        plugin_name: str,
        function_name: str,
        **kwargs: Any,
    ) -> str:
        """Invoke a single registered Semantic Kernel function with validation."""
        if plugin_name not in self.kernel.plugins:
            raise KeyError(f"Plugin '{plugin_name}' is not registered.")

        plugin = self.kernel.plugins[plugin_name]
        if function_name not in plugin.functions:
            raise KeyError(
                f"Function '{function_name}' not found in plugin '{plugin_name}'."
            )

        arguments = KernelArguments(**kwargs)
        result = await self.kernel.invoke(
            plugin_name=plugin_name,
            function_name=function_name,
            arguments=arguments,
        )
        return str(result)

    async def execute_function_chain(
        self,
        steps: list[ChainStep],
        initial_args: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute a sequence of Semantic Kernel functions, passing each step's
        output as the next step's input.
        """
        if not steps:
            raise ValueError("Function chain must contain at least one ChainStep.")

        intermediate_results: list[dict[str, str]] = []
        previous_output: str | None = None

        for idx, step in enumerate(steps, start=1):
            call_args: dict[str, Any] = {}
            if idx == 1 and initial_args:
                call_args.update(initial_args)
            if step.static_args:
                call_args.update(step.static_args)
            if idx > 1 and step.input_arg_name:
                call_args[step.input_arg_name] = previous_output

            output = await self.execute_function(
                plugin_name=step.plugin_name,
                function_name=step.function_name,
                **call_args,
            )
            intermediate_results.append(
                {
                    "step": str(idx),
                    "plugin": step.plugin_name,
                    "function": step.function_name,
                    "output": output,
                }
            )
            previous_output = output

        return {
            "intermediate_results": intermediate_results,
            "final_output": previous_output or "",
        }

    async def run_sales_intelligence_pipeline(
        self,
        csv_path: str,
        output_dir: str = "outputs",
        report_title: str = "Retail Sales & Revenue Intelligence Report",
    ) -> dict[str, Any]:
        """Execute the 3-step Retail Sales Intelligence function chain:
        1. validate_and_clean_sales
        2. calculate_revenue_kpis
        3. generate_executive_report
        """
        out_path = Path(output_dir)
        out_path.mkdir(parents=True, exist_ok=True)
        stem = Path(csv_path).stem

        steps = [
            ChainStep(
                plugin_name="SalesCleaning",
                function_name="validate_and_clean_sales",
                static_args={
                    "csv_path": csv_path,
                    "output_csv_path": str(out_path / f"{stem}_cleaned.csv"),
                },
            ),
            ChainStep(
                plugin_name="SalesAnalytics",
                function_name="calculate_revenue_kpis",
                input_arg_name="cleaned_data_json",
                static_args={
                    "output_json_path": str(out_path / f"{stem}_kpis.json"),
                },
            ),
            ChainStep(
                plugin_name="SalesReporting",
                function_name="generate_executive_report",
                input_arg_name="kpi_data_json",
                static_args={
                    "report_title": report_title,
                    "output_report_path": str(out_path / f"{stem}_report.md"),
                },
            ),
        ]
        return await self.execute_function_chain(steps)
