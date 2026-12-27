# Copyright 2026 ernes258
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""BigQuery and local demo SQL tools for financial analysis."""

import os
import sqlite3
from typing import Any

from google.adk.tools import ToolContext

_DEMO_QUARTERLY_ROWS = [
    ("AAPL", "Apple Inc.", 2024, "Q1", 119.58, 33.92, 0.2837, 2.18),
    ("AAPL", "Apple Inc.", 2024, "Q2", 90.75, 23.64, 0.2605, 1.53),
    ("AAPL", "Apple Inc.", 2024, "Q3", 85.78, 21.45, 0.2501, 1.40),
    ("AAPL", "Apple Inc.", 2024, "Q4", 94.93, 14.74, 0.1553, 0.97),
    ("MSFT", "Microsoft Corp.", 2024, "Q1", 61.86, 21.94, 0.3547, 2.94),
    ("MSFT", "Microsoft Corp.", 2024, "Q2", 64.73, 22.04, 0.3405, 2.95),
    ("MSFT", "Microsoft Corp.", 2024, "Q3", 65.59, 24.67, 0.3761, 3.30),
    ("MSFT", "Microsoft Corp.", 2024, "Q4", 69.63, 24.11, 0.3463, 3.23),
    ("GOOGL", "Alphabet Inc.", 2024, "Q1", 80.54, 23.66, 0.2938, 1.89),
    ("GOOGL", "Alphabet Inc.", 2024, "Q2", 84.74, 23.62, 0.2787, 1.89),
    ("GOOGL", "Alphabet Inc.", 2024, "Q3", 88.27, 26.30, 0.2979, 2.12),
    ("GOOGL", "Alphabet Inc.", 2024, "Q4", 96.47, 26.54, 0.2751, 2.15),
    ("NVDA", "NVIDIA Corp.", 2024, "Q1", 26.04, 14.88, 0.5714, 0.60),
    ("NVDA", "NVIDIA Corp.", 2024, "Q2", 30.04, 16.60, 0.5526, 0.67),
    ("NVDA", "NVIDIA Corp.", 2024, "Q3", 35.08, 19.31, 0.5505, 0.78),
    ("NVDA", "NVIDIA Corp.", 2024, "Q4", 39.33, 22.09, 0.5617, 0.89),
]

_DEMO_STOCK_ROWS = [
    ("AAPL", "2024-Q1", 171.48, 18.2),
    ("AAPL", "2024-Q4", 250.42, 21.5),
    ("MSFT", "2024-Q1", 420.72, 19.8),
    ("MSFT", "2024-Q4", 421.50, 20.1),
    ("GOOGL", "2024-Q1", 150.93, 23.4),
    ("GOOGL", "2024-Q4", 189.30, 24.9),
    ("NVDA", "2024-Q1", 90.36, 44.5),
    ("NVDA", "2024-Q4", 134.29, 48.2),
]


def _get_demo_connection() -> sqlite3.Connection:
    """Create an in-memory SQLite database mimicking BigQuery financial tables."""
    conn = sqlite3.connect(":memory:")
    conn.execute(
        """
        CREATE TABLE quarterly_financials (
            ticker TEXT,
            company_name TEXT,
            fiscal_year INTEGER,
            quarter TEXT,
            revenue_usd_billions REAL,
            net_income_usd_billions REAL,
            net_margin REAL,
            eps_usd REAL
        )
        """
    )
    conn.executemany(
        "INSERT INTO quarterly_financials VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        _DEMO_QUARTERLY_ROWS,
    )
    conn.execute(
        """
        CREATE TABLE stock_metrics (
            ticker TEXT,
            period TEXT,
            close_price_usd REAL,
            annualized_volatility_pct REAL
        )
        """
    )
    conn.executemany(
        "INSERT INTO stock_metrics VALUES (?, ?, ?, ?)",
        _DEMO_STOCK_ROWS,
    )
    conn.commit()
    return conn


def _should_use_real_bigquery() -> bool:
    """Return True when real BigQuery execution is enabled and configured."""
    demo_env = os.getenv("BIGQUERY_DEMO_MODE", "auto").lower()
    if demo_env == "true":
        return False
    if demo_env == "false":
        return True
    return bool(os.getenv("GOOGLE_CLOUD_PROJECT"))


def get_available_financial_tables() -> dict[str, Any]:
    """List available financial tables and their schemas for SQL querying.

    Returns:
        Dictionary describing the active mode (BigQuery or local demo SQL) and table schemas.
    """
    use_bq = _should_use_real_bigquery()
    return {
        "status": "success",
        "backend": "google-cloud-bigquery" if use_bq else "local-demo-sqlite",
        "tables": {
            "quarterly_financials": {
                "columns": [
                    "ticker (TEXT: AAPL, MSFT, GOOGL, NVDA)",
                    "company_name (TEXT)",
                    "fiscal_year (INTEGER)",
                    "quarter (TEXT: Q1-Q4)",
                    "revenue_usd_billions (REAL)",
                    "net_income_usd_billions (REAL)",
                    "net_margin (REAL)",
                    "eps_usd (REAL)",
                ]
            },
            "stock_metrics": {
                "columns": [
                    "ticker (TEXT)",
                    "period (TEXT)",
                    "close_price_usd (REAL)",
                    "annualized_volatility_pct (REAL)",
                ]
            },
        },
        "public_bigquery_example": "bigquery-public-data.sec_quarterly_financials.quick_summary",
    }


def query_financial_bigquery(sql_query: str, tool_context: ToolContext) -> dict[str, Any]:
    """Execute a read-only SQL query against BigQuery (or local demo tables if unconfigured).

    Args:
        sql_query: A read-only SELECT or WITH SQL query.

    Returns:
        Dictionary with query status, backend used, columns, and up to 50 result rows.
    """
    if _should_use_real_bigquery():
        try:
            from google.cloud import bigquery

            client = bigquery.Client(project=os.getenv("GOOGLE_CLOUD_PROJECT"))
            job_config = bigquery.QueryJobConfig(maximum_bytes_billed=100_000_000)
            query_job = client.query(sql_query, job_config=job_config)
            rows = [dict(row) for row in query_job.result(max_results=50)]
            tool_context.state["last_sql_backend"] = "bigquery"
            return {
                "status": "success",
                "backend": "google-cloud-bigquery",
                "row_count": len(rows),
                "rows": rows,
            }
        except Exception as exc:
            return {
                "status": "error",
                "backend": "google-cloud-bigquery",
                "error": str(exc),
            }

    try:
        conn = _get_demo_connection()
        cursor = conn.execute(sql_query)
        columns = [desc[0] for desc in cursor.description] if cursor.description else []
        raw_rows = cursor.fetchmany(50)
        rows = [dict(zip(columns, row, strict=False)) for row in raw_rows]
        conn.close()
        tool_context.state["last_sql_backend"] = "local-demo-sqlite"
        return {
            "status": "success",
            "backend": "local-demo-sqlite",
            "row_count": len(rows),
            "rows": rows,
        }
    except Exception as exc:
        return {
            "status": "error",
            "backend": "local-demo-sqlite",
            "error": str(exc),
        }
