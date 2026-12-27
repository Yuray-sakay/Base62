# Base62 – URL Shortener & Link Analytics

Run a personal URL shortener on localhost. Create short links, choose a custom slug, edit destinations and review click counts in the analytics dashboard.

## Run locally

Use Python 3.14.11 and uv. Run these commands in the repository root.

```bash
uv sync --locked
uv run --locked python -m uvicorn main:app --host 127.0.0.1 --port 8000
```

Open [the app](http://127.0.0.1:8000/), [analytics](http://127.0.0.1:8000/analytics) or [interactive API docs](#interactive-api-documentation). Stop a foreground server with Ctrl+C. Keep the service on loopback. The management endpoints are intended for local use.

## Interactive API Documentation

Start the local server using the commands above, then open one of these links on the same computer.

| Interface | What you can do |
| --- | --- |
| [Swagger UI](http://127.0.0.1:8000/docs) | Send requests and inspect status codes and response bodies. |
| [ReDoc](http://127.0.0.1:8000/redoc) | Browse the API reference, parameters and response models. |
| [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) | Import the machine-readable API definition into a compatible client. |

### Try a read-only request

1. In Swagger UI, expand **GET /analytics/links**.
2. Select **Try it out**, then **Execute**.
3. Look for HTTP **200** and a JSON list of links. An empty database returns `[]`.

Swagger UI uses the running application's database. Keep the response private if it contains personal URLs. To inspect one destination without counting a click, use `GET /lookup/{code}`. A request to `GET /{code}` records a click and redirects. POST, PATCH and DELETE can change stored data.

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
