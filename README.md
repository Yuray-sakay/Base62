# Base62 – URL Shortener & Link Analytics

Run a personal URL shortener on localhost. Create short links, choose a custom slug, edit destinations and review click counts in the analytics dashboard.

## Run locally

Use Python 3.14.11 and uv. Run these commands in the repository root.

```bash
uv sync --locked
uv run --locked python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open [the app](http://127.0.0.1:8000/), [analytics](http://127.0.0.1:8000/analytics) or [interactive API docs](http://127.0.0.1:8000/docs). Stop a foreground server with Ctrl+C. Keep the service on loopback. The management endpoints are intended for local use.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| POST | `/shorten` | Create a short URL |
| GET | `/lookup/{code}` | Look up a destination without counting a click |
| GET | `/{code}` | Record a click and redirect |
| GET | `/analytics/links` | List stored links and counters |
| PATCH | `/analytics/links/{link_id}` | Edit a link |
| DELETE | `/analytics/links/{link_id}` | Remove a link |

Browser shortcuts can use `http://127.0.0.1:8000/%s` for redirects and `http://127.0.0.1:8000/lookup/%s` for lookups.

## Data and compatibility

SQLite stores links and counters in `urls.sqlite3` next to `main.py`. Back up this file with the server stopped or use the SQLite backup API. Keep the database and sidecar files out of Git.

Codes are case-sensitive. The web application uses digits, lowercase letters, then uppercase letters. The earlier CLI used a different order. Preserve existing stored codes. The [original codec and CLI](https://github.com/Yuray-sakay/Base62/tree/6aaf831) and the [Slovak development lesson](docs/Base62-VSCode-Codex-SK.html) are historical references.

## Tests

```bash
uv run --locked python -m pytest -q tests/
```

## License

[Apache License 2.0](LICENSE) · [NOTICE](NOTICE)
