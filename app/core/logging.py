"""Application logging setup."""

import logging


def configure_logging() -> None:
    """Configure a basic process-wide logging level for the application."""
    logging.basicConfig(level=logging.INFO)
