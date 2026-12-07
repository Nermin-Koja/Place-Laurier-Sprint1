# Place Laurier: due-diligence EDA for Marché Nordique Capital

Sprint 1 · 420-977-VA · AI Development Project · Vanier College  
Student: **Nermin Koja**

This project presents an exploratory data analysis (EDA) of the Place Laurier marketplace export for the Investment Committee of Marché Nordique Capital (MNC). It answers the committee's 20 due-diligence questions using data from January 2024 to December 2025 (75,000 orders).

## What is in this repository

| Path | Content |
|---|---|
| `notebooks/eda_place_laurier.ipynb` | **Main deliverable**: data audit and cleaning log, order fact table, EDA, 20 answers (method, code, one chart, and answer for the board), SQL cross-check, and synthesis |
| `reports/executive_summary.pdf` | One-page executive summary for the Investment Committee (English, with key figures in English and French) |
| `reports/key_figures.json` | Key figures used in the executive summary, written by the notebook's last cell for traceability |
| `sql/eda_queries.sql` | Six PostgreSQL queries using schema `laurier_raw`, designed to reproduce key analysis results from cleaned data |
| `src/cleaning.py` | `clean_all()` for audit-driven cleaning and logging, and `build_fact()` for building a one-row-per-order fact table |
| `src/stats_utils.py` | Statistical utilities: Wilson confidence intervals, difference in proportions, relative risk, Cohen's d, Cliff's delta, Gini, and OLS with robust standard errors |
| `src/sql_utils.py` | `run_sql()`: uses Neon PostgreSQL when `DATABASE_URL` is configured; otherwise, it can use a local SQLite mirror of the CSV data |
| `src/run_audit.py` | Generates `data/cleaning_log_audit.csv` and `data/kpi_shift.csv` to compare raw and cleaned KPIs |
| `tools/` | Utilities for building the notebook from source cells, writing SQL, and generating the executive summary |

## Reproduce from a fresh clone

Python 3.10 or later is required. The raw CSV files must be present in `data/raw/`.

### 1. Create and activate the virtual environment

**Windows PowerShell:**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

**macOS / Linux:**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 3. Configure the database (optional)

The project can run using the local CSV files without a database connection.

To use Neon PostgreSQL instead, create a `.env` file manually in the project root and add your connection string:

```text
DATABASE_URL=your_neon_postgresql_connection_string
```

The Neon database should contain the `laurier_raw` schema and the required source tables. Use read-only database access for analysis.

### 4. Run the audit

```bash
python -m src.run_audit
```

The audit uses the local CSV files when no working `DATABASE_URL` is configured.

### 5. Execute the notebook

```bash
jupyter nbconvert --to notebook --execute notebooks/eda_place_laurier.ipynb --inplace
```

This executes the notebook from top to bottom and saves the outputs in the notebook.

### 6. Executive summary

The submitted one-page PDF is included at `reports/executive_summary.pdf`. The key figures used in the report are stored in `reports/key_figures.json`.

The PDF-generation utility is `tools/make_exec_summary.py`. Run it only when its source and output have been checked against the final submitted executive summary, since regenerating the PDF may overwrite the existing report.

The notebook can also be rebuilt from its source cells using:

```bash
python tools/build_notebook.py notebooks/eda_place_laurier.ipynb tools.cells_part1 tools.cells_part2 tools.cells_part3
```

## SQL notes

The six queries in `sql/eda_queries.sql` are PostgreSQL queries intended for Neon or another PostgreSQL database using the `laurier_raw` schema.

The local SQLite fallback in `src/sql_utils.py` is separate. PostgreSQL-specific syntax, including `EXTRACT(EPOCH FROM ...)`, may not be supported by SQLite without modification. Therefore, the PostgreSQL query file should be run against PostgreSQL.

## Personal data and Québec Law 25

The `customers` table contains personal information, including region, city, postal FSA, language, and signup date. It was used only to attach geographic information to orders.

All reported tables and charts are aggregated. No customer-level rows are displayed or included in the submitted reports. The `customer_id` field is not printed. The `data/processed/` directory is Git-ignored and unused in the submitted analysis. Raw CSV files remain in `data/raw/` and are not republished.

## Method notes

- Definitions follow Section 3 of the assignment brief: GMV is calculated on non-canceled orders; an order is on time when its delivery date is on or before its estimated delivery date; a repeat buyer has two or more non-canceled orders.
- Every comparison includes a statistical test and an effect-size measure, as appropriate (for example, Mann–Whitney with Cliff's delta, chi-square with Cramér's V, relative risk, and Spearman correlation).
- Board conclusions use business units such as dollars, days, and percentage points. P-values are reported in analytical outputs, not used as the main business conclusion.
- Cleaning decisions are documented in the cleaning log in Section 1 of the notebook. Sensitivity analysis and limitations are discussed in Section 5.4.
- Negative results and documented analytical dead ends are also reported in Section 5.4.

## AI assistance

Code and text were drafted with Claude (Anthropic) and reviewed by the student. Every AI-generated code cell is tagged `# [AI-assisted]`. The student reviewed the work and can explain each code block. The notebook builder uses the same source cells and fills the board conclusions using computed variables.

## Contribution table

| Part | Author |
|---|---|
| Audit, fact table, Questions 1–20, synthesis, executive summary, and README | Nermin Koja (individual work; AI-assisted as disclosed above) |

## Not done

The Streamlit dashboard and GCP deployment were not completed. They were optional stretch goals and are not part of the submitted core deliverables.