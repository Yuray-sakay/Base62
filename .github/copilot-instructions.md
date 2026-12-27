# Base62 development

- Python 3.14.11 with uv. Use `uv sync --locked` and `uv run --locked python -m pytest -q tests/`.
- FastAPI routes and SQLite lifecycle live in main.py. Browser assets live in static/. Preserve the analytics dashboard, custom slugs and theme switching.
- Keep the exact case-sensitive alphabet 0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ. Preserve stored codes, redirects and click totals. A lookup must never increment the counter.
- Use isolated temporary databases for tests. Never stage SQLite databases, secrets, personal links, virtual environments or local configuration.
- Add focused regression tests for changed behavior. Run the full suite and distinguish checks actually run from outstanding checks. Update README and API examples with behavior changes.
- This is a learning project. Prefer small readable changes and explain tradeoffs. The owner normally uses VS Code Source Control. Do not stage, commit, switch branches, push or merge without explicit authorization.
