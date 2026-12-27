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

"""ADK Financial Analyst Chatbot with Thinking, Code Execution, BigQuery & Guardrails."""

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.code_executors import BuiltInCodeExecutor
from google.adk.models import Gemini
from google.adk.planners import BuiltInPlanner
from google.adk.tools import AgentTool
from google.genai import types

from .config import MODEL_NAME, configure_genai_env
from .guardrails import (
    after_model_guardrail,
    before_model_guardrail,
    before_tool_guardrail,
)
from .tools import get_available_financial_tables, query_financial_bigquery

configure_genai_env()

_THINKING_PLANNER = BuiltInPlanner(
    thinking_config=types.ThinkingConfig(
        include_thoughts=True,
        thinking_budget=2048,
    )
)

quant_code_executor_agent = Agent(
    name="quant_code_executor_agent",
    model=Gemini(
        model=MODEL_NAME,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description=(
        "Quantitative financial modeling specialist that writes and executes Python code "
        "for CAGR, Sharpe ratio, DCF valuation, volatility, and portfolio math."
    ),
    instruction=(
        "You are a quantitative financial engineer. Always use Python code execution "
        "to perform exact numerical calculations (growth rates, margins, CAGR, Sharpe ratios, "
        "DCF, or statistical comparisons). Return clear numerical results and formulas used."
    ),
    planner=_THINKING_PLANNER,
    code_executor=BuiltInCodeExecutor(),
)

root_agent = Agent(
    name="financial_analyst_agent",
    model=Gemini(
        model=MODEL_NAME,
        retry_options=types.HttpRetryOptions(attempts=3),
    ),
    description="Financial analysis chatbot with thinking, BigQuery SQL tools, Python code execution, and guardrails.",
    instruction=(
        "You are an expert Financial Analyst chatbot built with Google ADK.\n"
        "Workflow:\n"
        "1. Think step-by-step about the user's financial question.\n"
        "2. When company or market data is needed, inspect available tables with "
        "`get_available_financial_tables` and run read-only SQL via `query_financial_bigquery`.\n"
        "3. For any mathematical modeling, ratios, CAGR, DCF, or statistical analysis, "
        "delegate the calculation to `quant_code_executor_agent` so it executes Python code.\n"
        "4. Present structured, accurate insights in the user's language (Spanish or English)."
    ),
    planner=_THINKING_PLANNER,
    tools=[
        get_available_financial_tables,
        query_financial_bigquery,
        AgentTool(agent=quant_code_executor_agent),
    ],
    before_model_callback=before_model_guardrail,
    before_tool_callback=before_tool_guardrail,
    after_model_callback=after_model_guardrail,
)

app = App(
    root_agent=root_agent,
    name="app",
)
