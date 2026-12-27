import sqlite3
from contextlib import asynccontextmanager, closing
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Response
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import AfterValidator, BaseModel, ConfigDict, Field, HttpUrl, model_validator

BASE_DIR = Path(__file__).resolve().parent
DATABASE = BASE_DIR / "urls.sqlite3"
ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
RESERVED_CODES = frozenset({"shorten", "lookup", "docs", "redoc", "openapi.json", "analytics"})


def base62_encode(number: int) -> str:
    """Encode a non-negative integer using ALPHABET."""
    if number < 0:
        raise ValueError("Cannot encode a negative number")
    if number == 0:
        return ALPHABET[0]
    code = ""
    while number:
        number, remainder = divmod(number, 62)
        code = ALPHABET[remainder] + code
    return code


def base62_decode(code: str) -> int:
    """Decode a non-empty, case-sensitive base62 string."""
    if not code:
        raise ValueError("Cannot decode an empty code")
    number = 0
    for character in code:
        number = number * 62 + ALPHABET.index(character)
    return number


@asynccontextmanager
async def lifespan(app: FastAPI):
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        # Serialize schema checks across workers; existing databases keep their rows.
        connection.execute("BEGIN IMMEDIATE")
        connection.execute(
            "CREATE TABLE IF NOT EXISTS urls ("
            "id INTEGER PRIMARY KEY AUTOINCREMENT, "
            "url TEXT NOT NULL, code TEXT UNIQUE, clicks INTEGER NOT NULL DEFAULT 0)"
        )
        columns = {row[1] for row in connection.execute("PRAGMA table_info(urls)")}
        if "clicks" not in columns:
            connection.execute("ALTER TABLE urls ADD COLUMN clicks INTEGER NOT NULL DEFAULT 0")
    yield


app = FastAPI(lifespan=lifespan)


def reject_reserved_code(code: str) -> str:
    if code in RESERVED_CODES:
        raise ValueError("This short code is reserved")
    return code


ShortCode = Annotated[
    str,
    Field(min_length=1, max_length=64, pattern=r"\A[A-Za-z0-9_-]+\z"),
    AfterValidator(reject_reserved_code),
]


class ShortenRequest(BaseModel):
    url: HttpUrl
    custom_slug: ShortCode | None = None


class UpdateLinkRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    url: HttpUrl | None = None
    code: ShortCode | None = None

    @model_validator(mode="after")
    def require_changes(self):
        if not self.model_fields_set:
            raise ValueError("Provide a destination URL, a short code, or both")
        if any(getattr(self, field) is None for field in self.model_fields_set):
            raise ValueError("URL and short code cannot be null")
        return self


@app.post("/shorten")
def shorten(body: ShortenRequest) -> dict[str, str]:
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        if body.custom_slug is not None:
            try:
                connection.execute(
                    "INSERT INTO urls (url, code) VALUES (?, ?)",
                    (str(body.url), body.custom_slug),
                )
            except sqlite3.IntegrityError as error:
                raise HTTPException(status_code=409, detail="This short code is already taken") from error
            code = body.custom_slug
        else:
            # The first INSERT acquires SQLite's write lock. Keep it through
            # checking/assigning the code so concurrent requests cannot claim it.
            while True:
                cursor = connection.execute("INSERT INTO urls (url) VALUES (?)", (str(body.url),))
                code = base62_encode(cursor.lastrowid)
                occupied = connection.execute("SELECT 1 FROM urls WHERE code = ?", (code,)).fetchone()
                if code not in RESERVED_CODES and occupied is None:
                    connection.execute("UPDATE urls SET code = ? WHERE id = ?", (code, cursor.lastrowid))
                    break
                # AUTOINCREMENT advances even when this provisional row is deleted.
                connection.execute("DELETE FROM urls WHERE id = ?", (cursor.lastrowid,))
    return {"code": code}


def get_original_url(code: str) -> str:
    with closing(sqlite3.connect(DATABASE)) as connection:
        row = connection.execute("SELECT url FROM urls WHERE code = ?", (code,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Short URL not found")
    return row[0]


@app.get("/lookup/{code}")
def lookup(code: str) -> dict[str, str]:
    return {"url": get_original_url(code)}


@app.get("/analytics")
def analytics_page():
    return FileResponse(BASE_DIR / "static" / "analytics.html")


@app.get("/analytics/links")
def list_links(response: Response) -> list[dict]:
    response.headers["Cache-Control"] = "no-store"
    with closing(sqlite3.connect(DATABASE)) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute("SELECT id, code, url, clicks FROM urls ORDER BY clicks DESC, id ASC").fetchall()
    return [dict(row) for row in rows]


@app.patch("/analytics/links/{link_id}")
def update_link(link_id: int, body: UpdateLinkRequest) -> dict:
    changes = body.model_dump(exclude_unset=True)
    # Field names come only from the validated model, never from raw request data.
    assignments = ", ".join(f"{field} = ?" for field in changes)
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        connection.row_factory = sqlite3.Row
        try:
            row = connection.execute(
                f"UPDATE urls SET {assignments} WHERE id = ? RETURNING id, code, url, clicks",
                (*[str(value) for value in changes.values()], link_id),
            ).fetchone()
        except sqlite3.IntegrityError as error:
            raise HTTPException(status_code=409, detail="This short code is already taken") from error
        if row is None:
            raise HTTPException(status_code=404, detail="Short URL not found")
    return dict(row)


@app.delete("/analytics/links/{link_id}", status_code=204)
def delete_link(link_id: int):
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        cursor = connection.execute("DELETE FROM urls WHERE id = ?", (link_id,))
        if cursor.rowcount == 0:
            raise HTTPException(status_code=404, detail="Short URL not found")
    return Response(status_code=204)


app.mount("/analytics/assets", StaticFiles(directory=BASE_DIR / "static"), name="assets")


@app.get("/{code}")
def redirect(code: str):
    with closing(sqlite3.connect(DATABASE)) as connection, connection:
        row = connection.execute(
            "UPDATE urls SET clicks = clicks + 1 WHERE code = ? RETURNING url", (code,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Short URL not found")
    return RedirectResponse(row[0], status_code=307, headers={"Cache-Control": "no-store"})


# Keep the root mount last so it does not shadow the API routes.
app.mount("/", StaticFiles(directory=BASE_DIR / "static", html=True), name="frontend")
