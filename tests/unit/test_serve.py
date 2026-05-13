from src import serve


def test_main_passes_shared_log_config_to_uvicorn(monkeypatch):
    calls = {}

    def fake_run(app, **kwargs):
        calls["app"] = app
        calls["kwargs"] = kwargs

    monkeypatch.setattr(serve.uvicorn, "run", fake_run)

    serve.main()

    assert calls["app"] == "src.main:app"
    assert calls["kwargs"]["reload"] is True
    log_config = calls["kwargs"]["log_config"]
    assert log_config["root"]["handlers"] == ["default"]
    assert log_config["formatters"]["structured"]["processors"]
    assert log_config["loggers"]["uvicorn.error"]["propagate"] is False
