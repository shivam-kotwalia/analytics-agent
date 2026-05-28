# 60-Minute Workshop Runbook: Build a Sales Analytics Agent

## Session Objective
Participants should leave with a local, Copilot-assisted AI analytics agent that can:
1. Convert natural-language business questions into SQLite queries.
2. Generate concise insight reports.
3. Power a simple Streamlit dashboard.

## Timeline

### 0-5 min: Kickoff
- Explain business scenario: leadership asks questions about sales performance.
- Show final architecture: data -> SQLite -> agent context -> SQL -> insights -> dashboard.

### 5-15 min: Data Setup
- Run synthetic data generator.
- Walk through table design and why grain matters.

### 15-22 min: Load SQLite
- Build database from generated CSV files.
- Validate row counts and quick sanity query.

### 22-30 min: Context + KPI Logic
- Review context/business_context.md.
- Explain metric definitions and approved joins.

### 30-40 min: Agent Query Flow
- Show Copilot agent instruction file.
- Demo 3 business questions and generated SQL.

### 40-52 min: Dashboard Build and Demo
- Launch Streamlit app.
- Show KPI cards, trend view, and category view.
- Run one natural-language question through the app.

### 52-58 min: Reliability and Guardrails
- Explain read-only SQL enforcement.
- Show fallback if generated SQL fails.

### 58-60 min: Wrap
- Recap architecture.
- Assign challenge: add a "Rep Performance" chart and question.

## Demo Commands

```bash
pip install -r requirements.txt
python data/generate_sales_data.py --rows 120000
python db/build_sqlite.py
python src/ask_agent.py --question "Which region has highest net sales?"
streamlit run app/streamlit_app.py
```

## Backup Questions
- Which category has highest net sales this year?
- How does monthly net sales trend look across the full period?
- Which channel has best average order value?
