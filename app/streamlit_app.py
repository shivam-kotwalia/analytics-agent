from __future__ import annotations

import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Ensure local imports work when launching via streamlit.
PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.append(str(SRC_DIR))

from ask_agent import generate_sql, is_read_only_sql, read_context  # noqa: E402
from report_builder import build_insight_report, format_report_markdown  # noqa: E402

DB_PATH = PROJECT_ROOT / "db" / "sales_demo.sqlite"
CONTEXT_PATH = PROJECT_ROOT / "context" / "business_context.md"


@st.cache_data
def run_sql(sql: str) -> pd.DataFrame:
    with sqlite3.connect(DB_PATH) as conn:
        return pd.read_sql_query(sql, conn)


def get_date_range() -> tuple[str, str]:
    """Get min and max dates from the database."""
    sql = "SELECT MIN(order_date) as min_date, MAX(order_date) as max_date FROM orders"
    df = run_sql(sql)
    min_date = df.iloc[0]['min_date']
    max_date = df.iloc[0]['max_date']
    return min_date, max_date


def kpi_cards(where_clause: str = "") -> None:
    """Display KPI metric cards with all major metrics."""
    sql = f"""
SELECT
    COUNT(DISTINCT order_id) AS total_orders,
    ROUND(SUM(quantity * unit_price * (1 - discount_pct)), 2) AS gross_sales,
    ROUND(SUM((quantity - returned_qty) * (unit_price * (1 - discount_pct))), 2) AS net_sales,
    ROUND(SUM((quantity - returned_qty) * unit_cost), 2) AS cogs,
    ROUND(SUM((quantity - returned_qty) * ((unit_price * (1 - discount_pct)) - unit_cost)), 2) AS gross_margin,
    ROUND(AVG((quantity - returned_qty) * (unit_price * (1 - discount_pct))), 2) AS avg_order_value,
    ROUND(100.0 * SUM(returned_qty) / NULLIF(SUM(quantity), 0), 2) AS return_rate_pct
FROM orders
{where_clause}
"""
    df = run_sql(sql)
    row = df.iloc[0]

    # Calculate margin percentage
    margin_pct = (row['gross_margin'] / row['gross_sales'] * 100) if row['gross_sales'] > 0 else 0

    # Row 1: volume & revenue
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric("Total Orders", f"{row['total_orders']:,.0f}")
    with col2:
        st.metric("Gross Sales", f"${row['gross_sales']:,.0f}")
    with col3:
        st.metric("Net Sales", f"${row['net_sales']:,.0f}")
    with col4:
        st.metric("COGS", f"${row['cogs']:,.0f}")

    # Row 2: profitability
    col5, col6, col7, _ = st.columns(4)
    with col5:
        st.metric("Gross Margin", f"${row['gross_margin']:,.0f}", delta=f"{margin_pct:.1f}% margin")
    with col6:
        st.metric("Avg Order Value", f"${row['avg_order_value']:,.2f}")
    with col7:
        st.metric("Return Rate", f"{row['return_rate_pct']:.2f}%")


def monthly_trend_chart(where_clause: str = "") -> None:
    """Display monthly trend for key metrics."""
    sql = f"""
SELECT 
    strftime('%Y-%m', order_date) AS month,
    ROUND(SUM(quantity * unit_price * (1 - discount_pct)), 2) AS gross_sales,
    ROUND(SUM((quantity - returned_qty) * (unit_price * (1 - discount_pct))), 2) AS net_sales,
    ROUND(SUM((quantity - returned_qty) * ((unit_price * (1 - discount_pct)) - unit_cost)), 2) AS gross_margin
FROM orders
{where_clause}
GROUP BY month
ORDER BY month
"""
    df = run_sql(sql)
    
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df['month'], y=df['gross_sales'], mode='lines+markers', name='Gross Sales', line=dict(color='#2E86AB', width=2)))
    fig.add_trace(go.Scatter(x=df['month'], y=df['net_sales'], mode='lines+markers', name='Net Sales', line=dict(color='#A23B72', width=2)))
    fig.add_trace(go.Scatter(x=df['month'], y=df['gross_margin'], mode='lines+markers', name='Gross Margin', line=dict(color='#F18F01', width=2)))
    
    fig.update_layout(
        title="Monthly Sales Trend",
        xaxis_title="Month",
        yaxis_title="Amount ($)",
        hovermode='x unified',
        height=450
    )
    st.plotly_chart(fig, use_container_width=True)


def category_chart(where_clause: str = "") -> None:
    """Display net sales by product category."""
    sql = f"""
SELECT 
    p.category,
    ROUND(SUM((o.quantity - o.returned_qty) * (o.unit_price * (1 - o.discount_pct))), 2) AS net_sales,
    ROUND(SUM((o.quantity - o.returned_qty) * ((o.unit_price * (1 - o.discount_pct)) - o.unit_cost)), 2) AS gross_margin
FROM orders o
JOIN products p ON o.product_id = p.product_id
{where_clause}
GROUP BY p.category
ORDER BY net_sales DESC
"""
    df = run_sql(sql)
    
    fig = px.bar(
        df, 
        x='category', 
        y='net_sales', 
        title='Net Sales by Category',
        color='gross_margin',
        color_continuous_scale='Viridis',
        labels={'net_sales': 'Net Sales ($)', 'gross_margin': 'Gross Margin ($)'},
        height=450
    )
    st.plotly_chart(fig, use_container_width=True)


def region_chart(where_clause: str = "") -> None:
    """Display net sales by region."""
    sql = f"""
SELECT 
    c.region,
    COUNT(o.order_id) AS order_count,
    ROUND(SUM((o.quantity - o.returned_qty) * (o.unit_price * (1 - o.discount_pct))), 2) AS net_sales
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
{where_clause}
GROUP BY c.region
ORDER BY net_sales DESC
"""
    df = run_sql(sql)
    
    fig = px.bar(
        df,
        x='region',
        y='net_sales',
        title='Net Sales by Region',
        color='order_count',
        color_continuous_scale='Blues',
        labels={'net_sales': 'Net Sales ($)', 'order_count': 'Order Count'},
        height=450
    )
    st.plotly_chart(fig, use_container_width=True)


def channel_chart(where_clause: str = "") -> None:
    """Display net sales by sales channel."""
    sql = f"""
SELECT 
    channel,
    COUNT(order_id) AS order_count,
    ROUND(SUM((quantity - returned_qty) * (unit_price * (1 - discount_pct))), 2) AS net_sales,
    ROUND(100.0 * SUM(returned_qty) / NULLIF(SUM(quantity), 0), 2) AS return_rate_pct
FROM orders
{where_clause}
GROUP BY channel
ORDER BY net_sales DESC
"""
    df = run_sql(sql)
    
    fig = px.pie(
        df,
        names='channel',
        values='net_sales',
        title='Net Sales by Channel',
        height=450
    )
    st.plotly_chart(fig, use_container_width=True)


def return_rate_trend(where_clause: str = "") -> None:
    """Display return rate trend over time."""
    sql = f"""
SELECT 
    strftime('%Y-%m', order_date) AS month,
    ROUND(100.0 * SUM(returned_qty) / NULLIF(SUM(quantity), 0), 2) AS return_rate_pct
FROM orders
{where_clause}
GROUP BY month
ORDER BY month
"""
    df = run_sql(sql)
    
    fig = px.line(
        df,
        x='month',
        y='return_rate_pct',
        title='Return Rate Trend (%)',
        markers=True,
        labels={'return_rate_pct': 'Return Rate (%)', 'month': 'Month'},
        height=400
    )
    fig.update_traces(line=dict(color='#C1121F', width=2))
    st.plotly_chart(fig, use_container_width=True)


def segment_performance(where_clause: str = "") -> None:
    """Display performance by customer segment."""
    sql = f"""
SELECT 
    c.segment,
    COUNT(o.order_id) AS order_count,
    ROUND(SUM((o.quantity - o.returned_qty) * (o.unit_price * (1 - o.discount_pct))), 2) AS net_sales,
    ROUND(AVG((o.quantity - o.returned_qty) * (o.unit_price * (1 - o.discount_pct))), 2) AS avg_order_value,
    ROUND(100.0 * SUM(o.returned_qty) / NULLIF(SUM(o.quantity), 0), 2) AS return_rate_pct
FROM orders o
JOIN customers c ON o.customer_id = c.customer_id
{where_clause}
GROUP BY c.segment
ORDER BY net_sales DESC
"""
    df = run_sql(sql)
    
    st.subheader("Performance by Customer Segment")
    st.dataframe(df, use_container_width=True, hide_index=True)


def nl_query_section() -> None:
    """Natural language query section."""
    st.subheader("💬 Ask a Business Question")
    question = st.text_input(
        "Example: What is the top selling product by region?",
        placeholder="Which region had the highest net sales in 2024?",
    )

    if st.button("🔍 Run Agent Query", use_container_width=False):
        if question:
            context = read_context(str(CONTEXT_PATH))
            sql = generate_sql(question, context)

            st.markdown("#### Generated SQL")
            st.code(sql, language="sql")

            if not is_read_only_sql(sql):
                st.error("❌ Generated SQL is not read-only. Aborting for safety.")
                return

            try:
                df = run_sql(sql)
                st.markdown("#### Result")
                st.dataframe(df, use_container_width=True)

                if len(df) > 0:
                    report = build_insight_report(df, question)
                    st.markdown("#### 📊 Insight Summary")
                    st.markdown(format_report_markdown(report))
            except Exception as exc:  # noqa: BLE001
                st.error(f"❌ Query execution failed: {exc}")
        else:
            st.warning("Please enter a business question.")


def main() -> None:
    st.set_page_config(page_title="Sales Analytics Dashboard", layout="wide", initial_sidebar_state="expanded")
    
    st.title("📊 Sales Analytics Dashboard")
    st.caption("Comprehensive business metrics and trends with AI-powered insights")

    if not DB_PATH.exists():
        st.error(
            "Database not found. Run data generation and SQLite build first:\n"
            "python data/generate_sales_data.py && python db/build_sqlite.py"
        )
        return

    # Sidebar filters
    st.sidebar.header("Filters")
    
    min_date, max_date = get_date_range()
    date_range = st.sidebar.date_input(
        "Date Range",
        value=(datetime.strptime(min_date, '%Y-%m-%d'), datetime.strptime(max_date, '%Y-%m-%d')),
        min_value=datetime.strptime(min_date, '%Y-%m-%d'),
        max_value=datetime.strptime(max_date, '%Y-%m-%d')
    )
    
    # Get unique values for other filters
    regions_df = run_sql("SELECT DISTINCT region FROM customers ORDER BY region")
    regions = st.sidebar.multiselect("Region", regions_df['region'].tolist(), default=regions_df['region'].tolist())
    
    segments_df = run_sql("SELECT DISTINCT segment FROM customers ORDER BY segment")
    segments = st.sidebar.multiselect("Customer Segment", segments_df['segment'].tolist(), default=segments_df['segment'].tolist())
    
    channels_df = run_sql("SELECT DISTINCT channel FROM orders ORDER BY channel")
    channels = st.sidebar.multiselect("Channel", channels_df['channel'].tolist(), default=channels_df['channel'].tolist())
    
    # Build WHERE clause based on filters
    # Use subqueries for customer attributes to avoid alias issues across queries
    where_parts = []
    if date_range:
        start_date = date_range[0].strftime('%Y-%m-%d')
        end_date = date_range[1].strftime('%Y-%m-%d')
        where_parts.append(f"order_date BETWEEN '{start_date}' AND '{end_date}'")

    customer_subquery_parts = []
    if regions:
        region_list = "', '".join(regions)
        customer_subquery_parts.append(f"region IN ('{region_list}')")

    if segments:
        segment_list = "', '".join(segments)
        customer_subquery_parts.append(f"segment IN ('{segment_list}')")

    if customer_subquery_parts:
        subquery_filter = " AND ".join(customer_subquery_parts)
        where_parts.append(
            f"customer_id IN (SELECT customer_id FROM customers WHERE {subquery_filter})"
        )

    if channels:
        channel_list = "', '".join(channels)
        where_parts.append(f"channel IN ('{channel_list}')")

    where_clause = ("WHERE " + " AND ".join(where_parts)) if where_parts else ""
    # For queries that alias orders as "o", qualify customer_id to avoid ambiguity
    where_clause_o = where_clause.replace("customer_id IN (", "o.customer_id IN (")

    # Main dashboard
    st.markdown("### Key Metrics")
    kpi_cards(where_clause)
    
    st.divider()
    
    st.markdown("### Trends & Performance")
    col1, col2 = st.columns(2)
    with col1:
        monthly_trend_chart(where_clause)
    with col2:
        return_rate_trend(where_clause)
    
    st.divider()
    
    st.markdown("### Sales Breakdown")
    col1, col2 = st.columns(2)
    with col1:
        category_chart(where_clause_o)
    with col2:
        region_chart(where_clause_o)
    
    st.divider()
    
    col1, col2 = st.columns(2)
    with col1:
        channel_chart(where_clause)
    with col2:
        segment_performance(where_clause_o)
    
    st.divider()
    nl_query_section()


if __name__ == "__main__":
    main()
