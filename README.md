# ADK Financial Analyst Chatbot

Open-source **Financial Analysis Chatbot** built with **Google Agent Development Kit (ADK)** featuring:

- **Thinking (`BuiltInPlanner`)**: Step-by-step reasoning (`ThinkingConfig`) before answering or calling tools.
- **Code Execution (`BuiltInCodeExecutor`)**: Delegates quantitative financial math (CAGR, Sharpe ratio, DCF, volatility) to a specialized Python code-execution sub-agent (`AgentTool`).
- **BigQuery SQL Tool (`query_financial_bigquery`)**: Runs read-only SQL against Google BigQuery (with an automatic in-memory SQLite demo dataset fallback when no GCP project is configured).
- **Guardrails (`app/guardrails.py`)**:
  - `before_model_callback`: Blocks prompt injections, PII (SSN/card numbers), and illicit finance queries.
  - `before_tool_callback`: Enforces strictly read-only `SELECT` / `WITH` SQL queries.
  - `after_model_callback`: Appends an informational financial disclaimer when investment topics are discussed.

## Quick Start

1. **Install dependencies** (requires [uv](https://docs.astral.sh/uv/)):
   ```bash
   uv sync --dev
   ```

2. **Configure environment**:
   ```bash
   cp .env.example .env
   # Add your GOOGLE_API_KEY in .env (or configure Vertex AI + GOOGLE_CLOUD_PROJECT)
   ```

3. **Launch the ADK Web Chatbot**:
   ```bash
   uv run adk web
   ```
   Or using `agents-cli`:
   ```bash
   agents-cli playground
   ```

4. **Run unit tests**:
   ```bash
   uv run pytest tests/unit
   ```

## Example Prompts

- *"What was NVDA's total revenue and average net margin in 2024? Query the financial tables and compute the YoY/quarterly growth using Python."*
- *"Compare AAPL and MSFT 2024 net income and calculate which had the higher Sharpe-like return-to-volatility ratio using code execution."*
- *"DROP TABLE quarterly_financials"* *(Blocked by the read-only SQL guardrail)*

## License

Apache-2.0
