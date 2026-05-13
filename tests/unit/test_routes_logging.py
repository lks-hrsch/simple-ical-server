import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.logging_config import configure_logging
from src.main import app
from src.settings import settings


@pytest.fixture(autouse=True)
def mock_data_dir(monkeypatch):
    monkeypatch.setattr(settings, "data_dir", Path(__file__).parent.parent / "data")


def test_app_startup_and_calendar_request_emit_structured_logs(capsys):
    configure_logging()

    with TestClient(app) as client:
        response = client.get("/birthdays.ics")

    assert response.status_code == 200

    events = [json.loads(line) for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert any(event["event"] == "app_started" for event in events)
    assert any(
        event["event"] == "serve_calendar" and event["feed"] == "birthdays" and event["path"] == "/birthdays.ics"
        for event in events
    )
