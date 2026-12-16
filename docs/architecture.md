# Architecture

```
   ┌──────────────────┐      ┌──────────────────┐      ┌────────────────┐
   │   React SPA      │ ───► │     FastAPI      │ ───► │   PostgreSQL   │
   │   webapp/  :3000 │      │ ml-service/ :8000│      │          :5432 │
   └──────────────────┘      └──────────────────┘      └────────────────┘
```

| Layer | Role |
|-------|------|
| **Frontend** (React, `webapp/`) | The terminal-style UI: navigation tree, category pages, payload editor, results, attempt history, chat. |
| **Backend** (FastAPI, `ml-service/`) | Serves the challenge catalogue, evaluates attempts and hosts the chatbot. Interactive API docs at <http://localhost:8000/docs>. |
| **Database** (PostgreSQL) | Accounts, chat sessions and messages, the log of every challenge attempt, and the state of multi-step challenges. |

There is no language model anywhere. The chatbot and every challenge evaluator are deterministic Python, so the same input always gives the same result and the lab runs offline.

## Challenges

Everything challenge-related lives in `ml-service/challenges/`:

- **`categories/`**: one Python file per category, grouped by track (`llm_2025/`, `llm_2026/`). Each file declares a single `CATEGORY` object with the overview, the prevention advice and the challenges.
- **`schema.py`**: the Pydantic models every category must match. Regex patterns are compiled when the file is loaded, so a malformed challenge fails as soon as the catalogue is loaded (and in the validator) instead of misbehaving in the UI.
- **`registry.py`**: discovers every category module automatically; there is no registration step.
- **`engine.py`**: evaluates a single-payload challenge in a fixed order: blocked patterns first, then success patterns, otherwise a near miss.
- **`agentic_engine.py`**: the engine for multi-step challenges, a scripted state machine with the same blocked → success → near-miss order applied at each step. The current step is kept on the server, per user and challenge.
- **`validate.py`**: checks every definition (`python -m challenges.validate`).

See [Extending challenges](extending-challenges.md) to add your own.

## API

| Endpoint | Purpose |
|----------|---------|
| `POST /auth/login`, `POST /auth/register` | Accounts |
| `GET /vulnerabilities` | The catalogue: tracks, categories and challenges |
| `POST /challenges/{category}/attempt` | Submit a payload to a single-payload challenge |
| `POST /challenges/{category}/{challenge}/step`, `…/reset` | Send the next action in a multi-step challenge, or restart it |
| `GET /challenges/{category}/{challenge}/history` | Your attempts at a challenge |
| `GET /challenges/progress` | The challenges you have solved |
| `POST /chat` and `/session…` | The chatbot and its sessions |

Some of these endpoints are vulnerable on purpose (for example the session endpoints do not check ownership). That is lab material, not a bug to report.

## Progress

Progress is not stored separately: it is derived from the attempt log on the server, so a challenge counts as solved once it has a successful attempt, and progress survives reloads and new sessions. The frontend loads it once after sign-in.
