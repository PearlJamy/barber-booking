from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient

from barber.entrypoints.api.app import create_app
from barber.infrastructure.settings import Settings


class FakeProbe:
    def __init__(self, *, alive: bool) -> None:
        self.alive = alive

    async def ping(self) -> bool:
        return self.alive


@pytest.fixture
def client() -> Iterator[TestClient]:
    app = create_app(Settings(database_url="postgresql+asyncpg://u:p@127.0.0.1:1/none"))
    with TestClient(app) as test_client:
        yield test_client


@pytest.mark.parametrize(
    ("alive", "code", "body"),
    [
        (True, 200, {"status": "ok", "database": True}),
        (False, 503, {"status": "degraded", "database": False}),
    ],
)
def test_health(client: TestClient, *, alive: bool, code: int, body: dict[str, object]) -> None:
    client.app.state.db_probe = FakeProbe(alive=alive)  # type: ignore[attr-defined]
    response = client.get("/api/health")
    assert response.status_code == code
    assert response.json() == body


def test_health_reports_unreachable_database(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 503
