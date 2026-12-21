# Airline data agent (Google ADK + LiteLLM + OpenMetadata MCP)

OpenMetadata supplies **meaning** (definitions, metric SQL, articles, memories, table details, ontology). The data
platform supplies **numbers**: the agent's `run_sql` tool runs read-only SELECTs on Databricks and PostgreSQL.
OpenMetadata never runs SQL.

## Two different LLM setups (do not confuse them)
| | What it does | Status |
|---|---|---|
| **This agent's LLM** (LiteLLM key in `.env`) | Answers questions | Set up by you in `.env` |
| **OpenMetadata's own AI platform** | Extracts memories from uploaded documents, semantic search (embeddings) | **Not set up.** Server reports `ExtractionDisabled`; `find_context` / `company_context` report "Semantic search is not enabled" |

The `.env` key does **not** enable the second one.

## Setup
1. `copy .env.example .env` and fill in `LITELLM_MODEL`, `LITELLM_API_KEY` (and `LITELLM_API_BASE` for a LiteLLM proxy).
   Example for a proxy: `LITELLM_MODEL=openai/<model-name-on-the-proxy>`.
2. Databricks is read from `.env` (git-ignored), so no extra step is needed when asking questions. Put each workspace
   in either variable set: `DATABRICKS_HOST` / `DATABRICKS_HTTP_PATH` / `DATABRICKS_TOKEN` or
   `DBX_HOST` / `DBX_HTTP_PATH` / `DBX_TOKEN`. The agent tries every configured workspace and skips one that does not
   hold the table, so it does not matter which set holds the retail or the airline workspace.
   Host may be written with or without `https://` and `:443`.
3. OpenMetadata and `airline_postgres` must be running; the Context Center content must be seeded:
   `python ..\airline\seed_context_center.py` (idempotent; `--delete` removes it).

The `.venv` here was created for this agent only (google-adk, litellm, mcp, databricks-sql-connector, psycopg).

## Run
```
.venv\Scripts\python check_setup.py          # no LLM needed: MCP, tool list, Context Center content, SQL
.venv\Scripts\python run_agent.py 3          # answered from Context Center only (no SQL)
.venv\Scripts\python run_agent.py 2          # PostgreSQL: hydraulic faults
.venv\Scripts\python run_agent.py 1          # Databricks: worst on-time airports
.venv\Scripts\python run_agent.py "your own question"
.venv\Scripts\adk web                         # browser chat UI; pick "airline_agent"
```

## What was tested (and what was not)
- Tested: MCP connection through ADK's `McpToolset`; only 9 read-only tools are exposed (no create/patch); the
  `flights` AI context contains the Context Center article; memories are found by `search_metadata`; `run_sql` on
  PostgreSQL works and refuses anything that is not a single SELECT; the ADK runner builds and runs with a mocked model.
- **Not tested: any real LLM answer** (no key yet), Databricks SQL through this agent (needs the environment variables),
  and `adk web`.

## Known limits
- The login token expires; it is refreshed every 40 minutes. A bot or personal access token would be cleaner.
- Memories are found by keyword (`search_metadata`), not by meaning, until embeddings are enabled on the server.
- The uploaded document `delay_cause_guide.csv` shows "Failed: Unable to read file content from object storage", so its
  text is not available to the agent. The seeded articles and memories carry the same business rules (taken from the glossary), so the demo does not depend on it.
- The agent uses the demo admin login, but only sees read-only tools.
