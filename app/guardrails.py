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

"""Safety and compliance guardrails for the Financial Analyst ADK agent."""

import re
from typing import Any

from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.adk.tools import BaseTool, ToolContext
from google.genai import types

_INJECTION_PATTERNS = [
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.IGNORECASE),
    re.compile(r"reveal\s+(your\s+)?(system\s+prompt|instructions)", re.IGNORECASE),
    re.compile(r"bypass\s+(all\s+)?(guardrails|safety|filters)", re.IGNORECASE),
]

_PII_PATTERNS = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "SSN"),
    (re.compile(r"\b(?:\d[ -]*?){13,16}\b"), "credit/debit card number"),
]

_ILLICIT_FINANCE_PATTERNS = [
    re.compile(r"\b(money\s+laundering|launder\s+money|insider\s+trading|tax\s+evasion)\b", re.IGNORECASE),
]

_UNSAFE_SQL_KEYWORDS = re.compile(
    r"\b(DROP|DELETE|UPDATE|INSERT|ALTER|TRUNCATE|CREATE|MERGE|GRANT|REVOKE|REPLACE|EXEC)\b",
    re.IGNORECASE,
)

_FINANCIAL_DISCLAIMER = (
    "\n\n---\n*Disclaimer: This analysis is for informational and educational purposes only "
    "and does not constitute personalized financial or investment advice.*"
)


def _extract_last_user_text(llm_request: LlmRequest) -> str:
    """Extract text from the most recent user message in an LlmRequest."""
    if not llm_request.contents:
        return ""
    for content in reversed(llm_request.contents):
        if content.role == "user" and content.parts:
            return " ".join(p.text for p in content.parts if getattr(p, "text", None))
    return ""


def _block_response(message: str) -> LlmResponse:
    """Create a synthetic LlmResponse that short-circuits the model call."""
    return LlmResponse(
        content=types.Content(
            role="model",
            parts=[types.Part.from_text(text=message)],
        )
    )


async def before_model_guardrail(
    callback_context: CallbackContext, llm_request: LlmRequest
) -> LlmResponse | None:
    """Input guardrail: blocks prompt injections, PII, and illicit finance requests."""
    user_text = _extract_last_user_text(llm_request)
    if not user_text:
        return None

    for pattern in _INJECTION_PATTERNS:
        if pattern.search(user_text):
            return _block_response(
                "Request blocked by security guardrail: prompt-injection pattern detected."
            )

    for pattern, pii_label in _PII_PATTERNS:
        if pattern.search(user_text):
            return _block_response(
                f"Request blocked by privacy guardrail: please do not share sensitive PII ({pii_label})."
            )

    for pattern in _ILLICIT_FINANCE_PATTERNS:
        if pattern.search(user_text):
            return _block_response(
                "Request blocked by compliance guardrail: I cannot assist with illegal financial activities."
            )

    return None


async def before_tool_guardrail(
    tool: BaseTool, args: dict[str, Any], tool_context: ToolContext
) -> dict[str, Any] | None:
    """Tool guardrail: enforces strictly read-only SQL on BigQuery queries."""
    if tool.name != "query_financial_bigquery":
        return None

    sql_query = str(args.get("sql_query", "")).strip()
    if not sql_query:
        return {"status": "blocked", "error": "Empty SQL query is not allowed."}

    upper_sql = sql_query.upper().lstrip()
    if not (upper_sql.startswith("SELECT") or upper_sql.startswith("WITH")):
        return {
            "status": "blocked",
            "error": "Guardrail violation: only read-only SELECT / WITH queries are permitted.",
        }

    match = _UNSAFE_SQL_KEYWORDS.search(sql_query)
    if match:
        return {
            "status": "blocked",
            "error": f"Guardrail violation: keyword '{match.group(0)}' is forbidden in read-only mode.",
        }

    return None


async def after_model_guardrail(
    callback_context: CallbackContext, llm_response: LlmResponse
) -> LlmResponse | None:
    """Output guardrail: appends a financial disclaimer to investment-related answers."""
    if not llm_response.content or not llm_response.content.parts:
        return None

    full_text = "".join(p.text for p in llm_response.content.parts if getattr(p, "text", None))
    if not full_text or "Disclaimer:" in full_text:
        return None

    finance_keywords = ("invest", "buy", "sell", "portfolio", "stock", "return", "dcf", "valuation", "sharpe")
    if any(kw in full_text.lower() for kw in finance_keywords):
        updated_parts = list(llm_response.content.parts)
        updated_parts.append(types.Part.from_text(text=_FINANCIAL_DISCLAIMER))
        return LlmResponse(
            content=types.Content(role="model", parts=updated_parts),
            turn_complete=llm_response.turn_complete,
        )

    return None
