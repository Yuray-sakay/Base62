import pytest
from fastapi.testclient import TestClient

import main


@pytest.fixture
def database(tmp_path, monkeypatch):
    """Each test gets its own database, never the application's saved links."""
    path = tmp_path / "urls.sqlite3"
    monkeypatch.setattr(main, "DATABASE", path)
    return path


@pytest.fixture
def client(database):
    # Enter the context to run FastAPI's database-initialization lifespan.
    with TestClient(main.app) as test_client:
        yield test_client
