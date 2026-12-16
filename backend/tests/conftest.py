import os
import tempfile

# Settings are read at import, so set them before the app loads.
os.environ.update(DATABASE_URL=f"sqlite:///{tempfile.mkdtemp()}/test.db", DOMAIN_LOOKUP="false", DEMO_MODE="true",
                  RATE_LIMIT_PER_MINUTE="100000", ENCRYPTION_KEY="MDEyMzQ1Njc4OTAxMjM0NTY3ODkwMTIzNDU2Nzg5MDE=")

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture
def trip(client):
    """A started journey to Thailand, as (traveller headers, family headers)."""
    reply = client.post("/api/journeys", json={
        "traveller_name": "Ravi", "family_name": "Sunita", "family_email": "sunita@example.com", "pin": "2468", "help_pin": "9753",
        "interval_minutes": 360, "legs": [{"place": "Bangkok", "country": "Thailand"}]})
    assert reply.status_code == 201
    tokens = reply.json()
    return {"X-Journey-Token": tokens["traveller_token"]}, {"X-Journey-Token": tokens["family_token"]}
