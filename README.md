# Analytics Agent (Sales Use Case)

This repository contains a local-first demo to teach data analytics professionals (1-2 years experience) how to build a Copilot-assisted AI agent for sales analytics.

## What It Demonstrates
- Synthetic medium-sized sales dataset generation (50k-200k rows)
- SQLite data loading and indexing
- Business context and KPI contract for consistent SQL
- Natural-language question to SQL workflow
- Insight report generation
- Simple Streamlit dashboard

## Project Structure
- data/: config and dataset generator
- db/: schema and SQLite builder
- context/: business logic and metric definitions
- src/: agent query and report code
- app/: Streamlit dashboard
- demo/: workshop runbook
- tests/: SQL sanity tests

## Quick Start

```bash
pip install -r requirements.txt
python data/generate_sales_data.py --rows 120000
python db/build_sqlite.py
python src/ask_agent.py --question "Which region has highest net sales?"
streamlit run app/streamlit_app.py
```

## Copilot Chat Prompt Ideas
- "Using the context file, write a SQLite query for top 5 categories by gross margin last quarter."
- "Break monthly net sales by region and highlight anomalies."
- "Generate SQL and a short business summary for channel-wise AOV."

## Notes
- SQL generation in src/ask_agent.py currently uses a robust local heuristic fallback for workshop reliability.
- You can extend generate_sql() with an LLM API call later, while keeping read-only SQL guardrails.
