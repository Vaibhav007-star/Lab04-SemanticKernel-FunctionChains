# Lab 04: Building a Semantic Kernel Service Wrapper with Function Chains

**Student Name:** Vaibhav  
**Registration Number:** 24215227  
**Course:** B.Sc. Data Science – Third Year  
**Application Domain:** Automated Retail E-Commerce Sales & Revenue Intelligence Pipeline

---

## 1. Problem Statement & Objectives

Retail and e-commerce analytics teams regularly receive raw transaction exports (CSVs) containing cancelled orders, inconsistent text formatting, missing fields, and invalid numeric entries. Performing data cleaning, KPI aggregation, anomaly detection, and executive reporting manually is repetitive and error-prone.

This project builds a modular **Microsoft Semantic Kernel** service wrapper in Python that registers reusable native data-science functions as Semantic Kernel plugins and orchestrates them into automated sequential **function chains**.

### Objectives
- Initialize a Microsoft Semantic Kernel (`Kernel`) instance locally using Python (no paid API keys required).
- Develop reusable native Python functions decorated with `@kernel_function` and organize them into domain plugins.
- Build `SemanticKernelServiceWrapper` to manage plugin registration, input validation, error handling, individual execution, and sequential chaining.
- Transfer the structured JSON output of one function directly as the input to the next function in the chain.
- Validate the pipeline against clean datasets, messy/incomplete datasets, and invalid inputs.

---

## 2. Dataset Description

Two sample datasets are included in `data/`:

1. **`data/retail_sales.csv`** (20 rows, 9 columns): Primary retail transaction dataset covering four regions (`North`, `South`, `East`, `West`) and four categories (`Electronics`, `Home & Kitchen`, `Apparel`, `Office Supplies`), including 1 cancelled order (`ORD-1008`).
2. **`data/retail_sales_messy.csv`** (8 rows, 9 columns): Edge-case test dataset containing whitespace padding, inconsistent casing (`north`, `WEST`, `completed`), a cancelled order, a negative quantity (`-2`), missing `quantity`/`unit_price`, and a missing `region`.

### Schema
| Column | Type | Description |
| --- | --- | --- |
| `order_id` | string | Unique order identifier |
| `order_date` | string | Transaction date (`YYYY-MM-DD`) |
| `region` | string | Sales region (`North`, `South`, `East`, `West`) |
| `category` | string | Product category |
| `product` | string | Product name |
| `quantity` | integer | Units ordered (must be > 0) |
| `unit_price` | float | Selling price per unit (must be > 0) |
| `cost_price` | float | Unit cost price |
| `status` | string | Order status (`Completed`, `Cancelled`) |

---

## 3. Repository Structure

```text
Lab04-SemanticKernel-FunctionChains/
├── data/
│   ├── retail_sales.csv
│   └── retail_sales_messy.csv
├── outputs/
│   ├── retail_sales_cleaned.csv
│   ├── retail_sales_kpis.json
│   ├── retail_sales_report.md
│   ├── retail_sales_messy_cleaned.csv
│   ├── retail_sales_messy_kpis.json
│   └── retail_sales_messy_report.md
├── plugins/
│   ├── __init__.py
│   ├── sales_cleaning_plugin.py
│   ├── sales_analytics_plugin.py
│   └── sales_reporting_plugin.py
├── screenshots/
├── main.py
├── service_wrapper.py
├── requirements.txt
├── reflection.md
├── .gitignore
└── README.md
```

---

## 4. Installation & Execution Instructions

```powershell
# 1. Clone the repository
git clone https://github.com/Vaibhav007-star/Lab04-SemanticKernel-FunctionChains.git
cd Lab04-SemanticKernel-FunctionChains

# 2. Create and activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the complete workflow & experiments
python main.py
```

---

## 5. Individual Functions & Plugins

| Plugin | Function | Purpose |
| --- | --- | --- |
| `SalesCleaning` | `validate_and_clean_sales` | Validates CSV schema, strips/title-cases text, removes cancelled orders and invalid numeric rows, imputes missing costs, and outputs cleaned JSON + CSV. |
| `SalesAnalytics` | `calculate_revenue_kpis` | Consumes cleaned JSON, calculates revenue, cost, profit, and margin %, aggregates by category and region, and identifies top 3 products. |
| `SalesAnalytics` | `detect_sales_anomalies` | Consumes cleaned JSON and flags statistical high-revenue outliers (IQR upper bound) and low-margin orders (< 35%). |
| `SalesReporting` | `generate_executive_report` | Consumes KPI JSON and formats a structured Markdown executive report with data-driven recommendations. |

---

## 6. Function Chain Architecture

```mermaid
flowchart LR
    A["Raw CSV (data/retail_sales.csv)"] --> B["Step 1: SalesCleaning.validate_and_clean_sales"]
    B -->|"Cleaned JSON + CSV"| C["Step 2: SalesAnalytics.calculate_revenue_kpis"]
    C -->|"KPI JSON"| D["Step 3: SalesReporting.generate_executive_report"]
    D --> E["Executive Report (outputs/*_report.md)"]
```

### Service Wrapper Functionality (`service_wrapper.py`)
- **`SemanticKernelServiceWrapper`**: Initializes `semantic_kernel.Kernel()`, registers all three plugins, and exposes:
  - `list_registered_functions()`: Inspects registered plugins and functions.
  - `execute_function(plugin_name, function_name, **kwargs)`: Validates plugin/function names and invokes a single function via `KernelArguments`.
  - `execute_function_chain(steps, initial_args)`: Sequentially executes `ChainStep` objects, automatically routing each step's string output into the next step's `input_arg_name`, while recording all intermediate outputs.
  - `run_sales_intelligence_pipeline(csv_path, output_dir, report_title)`: Runs the end-to-end 3-step retail analytics chain.

---

## 7. Sample Inputs & Outputs

### Sample Input (`data/retail_sales.csv`, first 3 rows)
```csv
order_id,order_date,region,category,product,quantity,unit_price,cost_price,status
ORD-1001,2026-10-01,North,Electronics,Wireless Headphones,4,79.99,42.00,Completed
ORD-1002,2026-10-01,South,Home & Kitchen,Espresso Maker,2,149.50,85.00,Completed
```

### Sample Intermediate Output (Step 2 Overall KPIs)
```json
{
  "total_orders": 19,
  "total_units_sold": 97,
  "total_revenue": 6069.21,
  "total_cost": 3040.0,
  "total_profit": 3029.21,
  "overall_margin_pct": 49.91,
  "average_order_value": 319.43
}
```

### Sample Final Output (`outputs/retail_sales_report.md` excerpt)
- **Total Revenue:** `$6,069.21` | **Total Profit:** `$3,029.21` (`49.91%` margin)
- **Top Category:** `Electronics` (`$2,971.77` revenue, `46.60%` margin)
- **Top Product:** `4K Monitor` (`$698.00` revenue)

---

## 8. Testing Results & Learning Outcomes

| Test Case | Input / Scenario | Observed Result |
| --- | --- | --- |
| Individual execution | `validate_and_clean_sales` + `detect_sales_anomalies` | Passed: 19/20 valid rows retained; 2 IQR outliers (`ORD-1009`, `ORD-1015`) detected. |
| Full 3-step chain (clean) | `data/retail_sales.csv` | Passed: Saved cleaned CSV, KPI JSON, and Markdown report to `outputs/`. |
| Full 3-step chain (messy) | `data/retail_sales_messy.csv` | Passed: Removed 1 cancelled + 3 invalid numeric rows, standardized casing, retained 4 valid rows (`$640.79` revenue). |
| Missing file error | `data/non_existent.csv` | Passed: Raised `KernelInvokeException` wrapping `FileNotFoundError`. |
| Malformed JSON error | `"{invalid-json"` | Passed: Raised `KernelInvokeException` wrapping `ValueError`. |
| Unregistered plugin | `"UnknownPlugin"` | Passed: Raised `KeyError`. |

### Learning Outcomes
- Learned how to register native Python functions as Semantic Kernel plugins using `@kernel_function` and `Annotated` parameter metadata.
- Built a reusable `SemanticKernelServiceWrapper` that decouples workflow orchestration from business logic.
- Observed how deterministic JSON contracts between chained functions enable reliable, automated end-to-end data science pipelines.
