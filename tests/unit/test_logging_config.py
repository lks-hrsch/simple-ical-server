import json
import logging

import structlog

from src.logging_config import configure_logging


def test_configure_logging_renders_structured_json_for_structlog_and_stdlib(capsys):
    configure_logging()

    structlog.get_logger("app").bind(component="test").info("hello", answer=42)
    logging.getLogger("uvicorn.error").info("server_ready")

    lines = [line for line in capsys.readouterr().out.splitlines() if line.strip()]
    assert len(lines) == 2

    app_event, server_event = [json.loads(line) for line in lines]
    assert app_event["event"] == "hello"
    assert app_event["component"] == "test"
    assert app_event["answer"] == 42
    assert app_event["logger"] == "app"
    assert app_event["level"] == "info"

    assert server_event["event"] == "server_ready"
    assert server_event["logger"] == "uvicorn.error"
    assert server_event["level"] == "info"
