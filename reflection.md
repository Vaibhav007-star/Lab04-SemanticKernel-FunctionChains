# Learning Reflection – Lab 04: Semantic Kernel Service Wrapper & Function Chains

**Student Name:** Vaibhav  
**Registration Number:** 24215227

---

### 1. Why did you select this particular application?
I selected an **Automated Retail E-Commerce Sales & Revenue Intelligence Pipeline** because retail transaction datasets naturally require multi-stage processing: raw CSV validation/cleaning, financial KPI aggregation, anomaly detection, and executive reporting. It mirrors real-world data science workflows where analysts must turn messy operational exports into reliable business summaries without manual repetition.

### 2. What is the role of Semantic Kernel in your application?
Microsoft Semantic Kernel (`semantic_kernel.Kernel`) acts as the central orchestration runtime and plugin registry. Instead of calling standalone Python scripts ad hoc, each analytical capability is decorated with `@kernel_function` and registered under a named plugin (`SalesCleaning`, `SalesAnalytics`, `SalesReporting`). Semantic Kernel standardizes function metadata, parameter binding via `KernelArguments`, and asynchronous invocation (`kernel.invoke`).

### 3. What functions did you develop, and how are they connected?
I developed four reusable `@kernel_function` methods across three plugins:
1. `SalesCleaning.validate_and_clean_sales`: Loads and validates CSV files, removes cancelled/invalid rows, standardizes text, and outputs cleaned JSON.
2. `SalesAnalytics.calculate_revenue_kpis`: Consumes the cleaned JSON from Step 1, computes revenue, profit, margin %, category/region breakdowns, and top products, returning KPI JSON.
3. `SalesReporting.generate_executive_report`: Consumes the KPI JSON from Step 2 and formats an executive Markdown report with recommendations.
4. `SalesAnalytics.detect_sales_anomalies`: An additional reusable function that consumes cleaned JSON to flag IQR revenue outliers and low-margin orders.

### 4. How does the service wrapper manage function execution?
`SemanticKernelServiceWrapper` initializes the `Kernel`, registers the plugins, and exposes `execute_function()` for single-step calls and `execute_function_chain()` for sequential workflows. Each step is modeled as a `ChainStep` dataclass specifying the plugin, function, and target `input_arg_name`. The wrapper validates plugin/function existence, passes `KernelArguments`, captures intermediate outputs, and feeds each step's output into the next step's input.

### 5. How does function chaining improve data processing and automation?
Function chaining eliminates manual copy-pasting and intermediate script glue code. By defining clear JSON contracts between steps, a single call to `run_sales_intelligence_pipeline()` executes cleaning, KPI calculation, and reporting reproducibly on any compatible dataset, while still preserving intermediate artifacts (`*_cleaned.csv`, `*_kpis.json`) for auditing.

### 6. What challenges did you encounter, and how did you resolve them?
- **Handling messy real-world data**: In `retail_sales_messy.csv`, inconsistent casing, whitespace, negative quantities, and missing values caused numeric errors until I added `pd.to_numeric(..., errors="coerce")`, explicit positivity masks, and text normalization.
- **Exception wrapping in Semantic Kernel**: When a `@kernel_function` raises `FileNotFoundError` or `ValueError`, Semantic Kernel wraps it in `KernelInvokeException`. I tested these paths explicitly in `main.py` to verify clear diagnostics.

### 7. How would you extend your application to solve a more complex data science problem?
I would extend the pipeline in three ways:
1. Add a **FastAPI** layer (building on Lab 3) to expose `/run-pipeline` as an HTTP endpoint accepting uploaded CSV files.
2. Integrate a local **Ollama** LLM chat-completion service with Semantic Kernel to generate natural-language executive commentary on top of the deterministic Pandas KPIs.
3. Add a **time-series forecasting plugin** (e.g., weekly revenue trend and demand forecasting) as a fourth step in the chain.
