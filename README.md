# PR Review Agentic Bot

Simple agentic utility that reviews GitHub Pull Requests using LangChain/LangGraph, runs Ruff lint checks on changed Python snippets, and posts a review back to the PR.

## What it does

- Exposes a FastAPI webhook endpoint for GitHub pull request events.
- Verifies GitHub webhook signatures (`X-Hub-Signature-256`) using `GITHUB_WEBHOOK_SECRET`.
- Triggers an LLM-based reviewer agent on `pull_request` events with actions:
	- `opened`
	- `synchronize`
- Fetches PR diffs and prior comments from GitHub.
- Runs Ruff on changed Python snippets.
- Posts a final markdown review comment back to the PR.

## Tech stack

- Python
- FastAPI + Uvicorn
- LangChain + LangGraph
- Groq (`langchain-groq`) for the LLM
- PyGithub for GitHub API access
- Ruff for lint checks

## Project layout

```text
.
|-- src/
|   |-- main.py                  # FastAPI webhook app
|   |-- agents/pr_reviewer.py    # Reviewer agent orchestration
|   |-- tools/github_tools.py    # GitHub fetch/post tools
|   |-- tools/linter_tools.py    # Ruff tool wrapper
|   `-- utils/config.py          # Environment-based settings
|-- project_guidelines.md        # Review rubric injected into agent prompt
|-- test_webhook.py              # Local webhook simulation script
`-- test_agent.py                # Direct agent run script
```

## Requirements

- Python `>=3.13.5` (as defined in `pyproject.toml`)
- A Groq API key
- A GitHub token with permission to read PRs and create review comments

## Installation

```bash
python -m venv .venv
source .venv/Scripts/activate   # Git Bash on Windows
pip install -r requirements.txt
```

Optional (editable install):

```bash
pip install -e .
```

## Configuration

Create a `.env` file in the project root.

```env
# Required
GROQ_API_KEY=your_groq_api_key

# Recommended for full workflow
GITHUB_TOKEN=your_github_token
GITHUB_WEBHOOK_SECRET=your_webhook_secret

# Optional overrides
GROQ_MODEL=qwen/qwen3-32b
MAX_FILES_TO_REVIEW=10
MAX_DIFF_LINES=500
API_HOST=0.0.0.0
API_PORT=8000
```

### Environment variable reference

- `GROQ_API_KEY` (required): API key used by `ChatGroq`.
- `GROQ_MODEL` (optional, default: `qwen/qwen3-32b`): LLM model name.
- `GITHUB_TOKEN` (optional but required for real PR reads/posts): GitHub API token.
- `GITHUB_WEBHOOK_SECRET` (optional but required for real webhook validation): shared secret used to validate signatures.
- `MAX_FILES_TO_REVIEW` (optional, default: `10`): max changed files included in context.
- `MAX_DIFF_LINES` (optional, default: `500`): max diff lines per file.
- `API_HOST` (optional, default: `0.0.0.0`): FastAPI host.
- `API_PORT` (optional, default: `8000`): FastAPI port.

## Run the server

```bash
uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

Webhook endpoint:

- `POST /webhook/github`

## GitHub webhook setup

Configure your repository webhook to:

- Payload URL: `http://<your-host>/webhook/github`
- Content type: `application/json`
- Secret: exactly the same value as `GITHUB_WEBHOOK_SECRET`
- Events: Pull requests

The app only enqueues reviews for:

- `pull_request.opened`
- `pull_request.synchronize`

Other events return an "ignored" response.

## Local test scripts

### 1) Webhook simulation

```bash
python test_webhook.py
```

This sends a signed test request to `/webhook/github` using your local secret.

### 2) Direct agent run

```bash
python test_agent.py
```

Before running, update the hardcoded values in `test_agent.py`:

- `test_repo`
- `test_pr_number`
- `test_commit_sha`

Use a safe test repository/PR.

## How the review flow works

1. GitHub sends a pull request webhook.
2. FastAPI verifies the HMAC signature.
3. Background task triggers `PRReviewerAgent.review_pr(...)`.
4. Agent prompt loads `project_guidelines.md`.
5. Agent calls tools in sequence:
	 - `get_pr_details`
	 - `get_pr_comments`
	 - `run_ruff_linter`
6. Agent generates markdown review text.
7. Bot posts a PR review comment through GitHub API.

## Troubleshooting

- `403 Invalid signature`
	- Ensure GitHub webhook secret matches `GITHUB_WEBHOOK_SECRET` exactly.
- `500` from webhook route
	- Check logs for missing env vars or GitHub/Groq API failures.
- Ruff command not found
	- Install dependencies in your active environment (`pip install -r requirements.txt`).

## Notes

- `project_guidelines.md` is treated as the authoritative review rubric and is injected directly into the agent system prompt.
- If the guidelines file is missing, the agent falls back to general Python best practices.
