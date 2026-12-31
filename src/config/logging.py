"""Logging setup."""

import logging
import sys

from .settings import get_settings


def setup_logging() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper(), format=settings.log_format,
                        stream=sys.stdout)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)
