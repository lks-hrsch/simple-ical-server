# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Architecture at a Glance

- **Entry point**: `src/serve.py` (`python -m src.serve`) configures structlog, then starts uvicorn with a shared log config, which loads `src.main:app`.
- `src/main.py` creates the FastAPI `app` instance and includes `src/routes.py`.
- `src/routes.py` exposes `GET /`, `GET /{name}.ics`, `GET /healthz`, `GET /readyz`.
- **Request flow for `/{name}.ics`**: validate name → resolve path under `data_dir` → `csv_to_ical()` in `src/utils/ical.py` → CSV rows validated as `CSVEntry` (`src/models.py`) → `VEVENT` components with optional geocoded location + default 1-day-before alarm.
- **Geocoding**: `src/utils/location.py` calls Nominatim via geopy; results are memoised with `@lru_cache(maxsize=128)`. Toggled globally via `GEOCODE_ENABLED`.
- **Duration parsing**: `src/utils/time.py` handles `min`/`h`/`d` suffixes. The `d` suffix doubles as the all-day-event sentinel in `ical.py`.
- **Settings**: `src/settings.py` reads env + `.env` via pydantic-settings. `get_project_metadata()` reads `pyproject.toml` at import time to populate `prodid` and the Nominatim `User-Agent` — bumping the version in `pyproject.toml` flows through automatically.
- **Data**: CSV inputs live in `data/`; tests use fixtures under `tests/data/`.

## Commands

- Run the app: `uv run uvicorn src.main:app --reload`
- Run tests: `uv run pytest`
- Run focused tests: `uv run pytest tests/unit/test_server.py` or `uv run pytest tests/unit/test_location.py`
- Ruff check: `nix develop --command ruff check .`
- Ruff format check: `nix develop --command ruff format --check .`
- Ruff autofix / format: `nix develop --command ruff check --fix` and `nix develop --command ruff format`

## Toolchain Notes

- Prefer `nix develop` for local work. The shell sets `PYTHONPATH=.`, links `.venv` to a Nix-built virtualenv (created by `flake.nix` shellHook), and installs pre-commit hooks.
- If you do not use Nix, run `uv sync` first. The dev shell also sets `UV_NO_SYNC=1`.
- Do not `pip install` into `.venv`; modify `pyproject.toml` and run `uv lock`.

## Conventions That Matter

- **Path-traversal guard**: `src/routes.py` rejects names containing `/` or `\`, then re-validates via `resolve().relative_to(data_dir_resolved)`. Do not weaken either check.
- **Logging order**: `src/serve.py` calls `configure_logging()` *before* `uvicorn.run(...)` and passes `log_config=build_logging_config()`. This ordering ensures startup, access, and app logs share the same structlog format — preserve it.
- **Test isolation**: mock Nominatim instead of hitting the network (`GEOCODE_ENABLED=False` disables geocoding globally); call `get_coordinates.cache_clear()` before any assertion that depends on geocoding cache state.

## Test Notes

- Some tests patch `settings.data_dir`; prefer that pattern over changing global config.
- Cache-sensitive geocoding tests clear `get_coordinates.cache_clear()` before asserting behavior.
- If calendar output changes, update both server tests and iCal/location tests together.

## CI / Pre-commit

- GitHub Actions test workflow runs Ruff check, Ruff format check, and `pytest` on `main` and pull requests into `main`.
- Pre-commit hooks use the same Nix commands and also run `pytest` on every commit.
- Tag pushes matching `v*` build and publish a multi-arch Docker image.

## Releases

- `scripts/release.py` is the manual release helper.
- It only runs on `main`, expects a clean tree, and bumps `pyproject.toml` plus `uv.lock`.
- Use `python scripts/release.py --dry-run` first; the script does not run tests or lint before tagging.
- It infers the bump from commits since the latest `v*` tag: `feat:` or `feature:` means minor, `BREAKING CHANGE` or `!:` means major, otherwise patch.
- Pushes a `v*` tag trigger `.github/workflows/build.yml`, which publishes the GHCR image.

## Skills

- Agent skills under `.claude/skills/` and `.agents/skills/` are installed and managed via [skills.sh](https://www.skills.sh/). Do not hand-edit those directories.
- The installed skill set is tracked by `skills-lock.json` at the repo root.
