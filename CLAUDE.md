# CLAUDE.md

- **Stack**: Python 3.11+, FastAPI, Uvicorn, SQLite, httpx, pytest.
- **Rules**:
  - Function-based views only (Django, though not used here, keep this rule for consistency).
  - No comments in code.
  - No em dashes.
  - All identifiers must be templated placeholders if example content is needed.
  - One commit per task.
- **Scope**: Strictly follow the requirements provided in the webhook service prompt.
- **Persistence**: SQLite for rolling cooldown and deduplication.
