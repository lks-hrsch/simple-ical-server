from __future__ import annotations

import uvicorn

from src.logging_config import build_logging_config, configure_logging


def main() -> None:
    configure_logging()
    uvicorn.run("src.main:app", reload=True, log_config=build_logging_config())


if __name__ == "__main__":
    main()
