# SQL Agent

A prototype natural-language SQL agent for PostgreSQL. It uses a LangGraph workflow and an OpenAI-backed language model to interpret a question, inspect database schema context, generate SQL, evaluate whether the query is read-only, execute it, and summarize the result.

## Workflow

The agent in `agents/sql_analyst.py` is organized into these steps:

1. Curate the user's question.
2. Read table and column information and sample rows from the `public` schema.
3. Generate a PostgreSQL query.
4. Ask a model-based judge whether the query is safe.
5. Execute queries judged safe and summarize their results.

Model selection is configured in `utils/llm_pick.py`. The `low`, `medium`, and `high` levels select the model used for each task. Confirm that the configured model IDs are available to your OpenAI API account.

## Requirements

- Python 3.10 or newer
- A PostgreSQL database
- An OpenAI API key

## Setup

Create and activate a virtual environment from the project directory:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

In Command Prompt, activate it with:

```cmd
.venv\Scripts\activate.bat
```

Install the project dependencies:

```shell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root:

```dotenv
OPENAI_API_KEY=your-openai-api-key
DATABASE_URL=postgresql://username:password@hostname:5432/database_name?sslmode=require
```

Keep `.env` private; do not commit API keys or database credentials.

## Load the sample data

The CSV files in `data/` describe the `users`, `vehicles`, `rides`, `ratings`, and `payments` tables. To load them into the database configured by `DATABASE_URL`, run:

```shell
python feed_db.py
```

**Warning:** `feed_db.py` drops and recreates these tables before loading the CSV data. Run it only against a disposable or specifically prepared database; it will replace existing tables with those names.

## Run the SQL agent

The agent module includes a sample question and can be run with:

```shell
python -m agents.sql_analyst
```

The workflow is a prototype. Review and test its generated SQL and safety-check behavior before using it with important data.

## Project layout

```text
agents/sql_analyst.py  LangGraph SQL-agent workflow
data/                  CSV seed data
feed_db.py             Creates and loads the sample PostgreSQL tables
main.py                Separate OpenRouter chat demo (not the SQL-agent entry point)
models/schema.py       Agent and SQL-judge state schemas
utils/database.py      PostgreSQL connection and schema-inspection helpers
utils/llm_pick.py      Model selection by requirement level
```

`main.py` is a separate example and currently expects `OPENROUTER_API_KEY`; it is not required for the SQL-agent workflow.

## Safety

The SQL safety check uses a language model and is not a security boundary. Use a dedicated PostgreSQL account with read-only permissions for the agent, restrict its access to only the required schemas and tables, and do not rely on the model judge alone to prevent database changes.
