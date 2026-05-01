# Prompt Review Service

A FastAPI + Agno service that reviews prompts using specialist AI agents across four dimensions: clarity, consistency, safety, and simplicity. Returns structured findings with actionable recommendations and a full markdown report.

## Features

- Four specialist review agents: clarity, consistency, safety, and simplicity.
- Orchestrator agent that aggregates all findings into a single report.
- Structured JSON response with per-finding recommendations.
- Serves a static web UI at `/`.
- Interactive API docs at `/docs` and `/redoc`.

## Project structure

```text
prompt-reviewer/
├── src/
│   ├── main.py
│   ├── agents.py
│   ├── schemas.py
│   ├── requirements.txt
│   ├── .env.example
│   └── static/
│       └── index.html
└── README.md
```

## Prerequisites

- Python 3.11+
- An OpenAI API key
- Git

## Setup

### 1. Clone the project

```bash
git clone <your-repo-url>
cd prompt-reviewer
```

### 2. Create a virtual environment

macOS/Linux:

```bash
python3 -m venv src/.venv
source src/.venv/bin/activate
```

Windows:

```powershell
python -m venv src/.venv
src\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```bash
pip install -r src/requirements.txt
```

### 4. Configure environment variables

Copy the example env file and fill in your values:

macOS/Linux:
```bash
cp src/.env.example src/.env
```

Windows:
```powershell
Copy-Item src\.env.example src\.env
```

Edit `src/.env` and set at minimum:

```dotenv
OPENAI_API_KEY=your_openai_api_key_here
DEFAULT_MODEL=gpt-4o
SMALL_MODEL=gpt-4o-mini
```

## Running the app

Run from the `src/` directory so imports resolve correctly:

```bash
cd src
uvicorn main:app --reload
```

Or from the project root:

```bash
uvicorn src.main:app --reload --app-dir src
```

The API will be available at `http://127.0.0.1:8000`.

## API docs

Once the server is running, open:

- Web UI: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- Health check: `http://127.0.0.1:8000/health`

## Example request

```bash
curl -X POST "http://127.0.0.1:8000/v1/prompt-review" \
  -H "Content-Type: application/json" \
  -d '{
    "prompt": "Review this prompt and improve it.",
    "domain": "prompt engineering",
    "strictness": "medium",
    "return_reasoning": false,
    "max_retries": 3
  }'
```

## Example response

```json
{
  "original_prompt": "Review this prompt and improve it.",
  "findings": [
    {
      "review_category": "Goal & Intent",
      "issue": "Vague objective",
      "extract_from_prompt": "Review this prompt and improve it.",
      "reason": "The prompt does not specify what 'improve' means or what criteria to use.",
      "recommendation": "State the improvement criteria explicitly, e.g. clarity, brevity, or safety."
    }
  ],
  "full_report": "## Goal & Intent: Vague objective\n- **Extract from Prompt**: Review this prompt...\n"
}
```

## Request schema

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `prompt` | string | required | The prompt to review |
| `domain` | string | null | Optional domain context (max 100 chars) |
| `strictness` | `low` \| `medium` \| `high` | `medium` | Review strictness level |
| `return_reasoning` | boolean | `false` | Include agent reasoning in response |
| `max_retries` | integer (1–10) | `3` | Max QA retry attempts per agent |

## Development notes

- All agents use Pydantic-validated structured outputs (`PromptReviewReport`).
- Findings from all four agents are merged before the response is returned.
- `truststore` is injected at startup for system certificate trust on Windows.
- Keep `.env` out of version control — only `.env.example` should be committed.

## Troubleshooting

### Virtual environment not activating (Windows)

If `Activate.ps1` is blocked by execution policy, run:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### Import errors when running uvicorn

Make sure you run from the `src/` directory or use `--app-dir src` so that `main.py`, `agents.py`, and `schemas.py` are found correctly.

### Missing API key

Confirm `OPENAI_API_KEY` is set in `src/.env` and the file is being loaded. The app calls `load_dotenv()` automatically on startup.

## Next steps

- Add batch review support.
- Add logging and audit trails.
- Add tests for safe, unsafe, and ambiguous prompts.
- Add Docker support for deployment.