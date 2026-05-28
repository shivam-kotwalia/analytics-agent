from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class InsightReport:
    title: str
    trend: str
    anomaly: str
    segment_note: str
    next_question: str


def _fmt_number(value: float) -> str:
    if abs(value) >= 1_000_000:
        return f"{value / 1_000_000:.2f}M"
    if abs(value) >= 1_000:
        return f"{value / 1_000:.2f}K"
    return f"{value:.2f}"


def build_insight_report(df: pd.DataFrame, question: str) -> InsightReport:
    if df.empty:
        return InsightReport(
            title="No Data Returned",
            trend="The query returned no rows for the selected criteria.",
            anomaly="No anomaly can be computed without data.",
            segment_note="Try broadening date range or removing restrictive filters.",
            next_question="Which region had highest net sales in the last 90 days?",
        )

    numeric_cols = df.select_dtypes(include=["number"]).columns.tolist()
    key_metric = numeric_cols[0] if numeric_cols else None

    if key_metric:
        max_val = float(df[key_metric].max())
        min_val = float(df[key_metric].min())
        mean_val = float(df[key_metric].mean())
        trend = (
            f"Primary metric '{key_metric}' ranges from {_fmt_number(min_val)} to "
            f"{_fmt_number(max_val)} with average {_fmt_number(mean_val)}."
        )
        anomaly = f"Largest spike candidate is {_fmt_number(max_val)}, far from baseline {_fmt_number(mean_val)}."
    else:
        trend = "No numeric metric found; results are descriptive only."
        anomaly = "Unable to run anomaly scan due to missing numeric columns."

    if len(df.columns) > 1:
        segment_note = f"Result includes {len(df.columns)} fields; use first categorical column to segment this further."
    else:
        segment_note = "Single-column output detected; include dimensions (region/channel/category) for richer insight."

    return InsightReport(
        title=f"Business Insight: {question}",
        trend=trend,
        anomaly=anomaly,
        segment_note=segment_note,
        next_question="Can we compare this by region and channel for the same period?",
    )


def format_report_markdown(report: InsightReport) -> str:
    return "\n".join(
        [
            f"## {report.title}",
            "",
            f"- Trend: {report.trend}",
            f"- Anomaly: {report.anomaly}",
            f"- Segment Insight: {report.segment_note}",
            f"- Suggested Next Question: {report.next_question}",
        ]
    )
