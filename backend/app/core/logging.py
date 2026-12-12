"""Structured application logging configured to avoid exposing secrets or raw PII."""

import logging
import sys


class RedactingFilter(logging.Filter):
    """Strip common secret/token keys if accidentally passed in log extra context."""

    SENSITIVE_KEYS = frozenset({"password", "token", "secret", "authorization", "jwt", "hmac"})

    def filter(self, record: logging.LogRecord) -> bool:
        for key in list(vars(record).keys()):
            if key.lower() in self.SENSITIVE_KEYS:
                setattr(record, key, "[REDACTED]")
        return True


def configure_logging(level: int = logging.INFO) -> logging.Logger:
    """Configure root application logger with structured formatting."""
    logger = logging.getLogger("datashield")
    if logger.handlers:
        return logger

    logger.setLevel(level)
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )
    handler.setFormatter(formatter)
    handler.addFilter(RedactingFilter())
    logger.addHandler(handler)
    logger.propagate = False
    return logger
