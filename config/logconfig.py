import os
from typing import Any

LOGFMT_FORMATTER: dict[str, Any] = {
    "()": "logfmter.Logfmter",
    "keys": ["ts", "level", "logger"],
    "mapping": {"ts": "asctime", "level": "levelname", "logger": "name"},
    # ISO 8601 with time zone; the default has none and a comma before the milliseconds.
    "datefmt": "%Y-%m-%dT%H:%M:%S%z",
}
TEXT_FORMATTER: dict[str, Any] = {
    "format": "%(asctime)s %(levelname)s %(name)s %(message)s",
}


def build_logging(debug: bool) -> dict[str, Any]:
    return {
        "version": 1,
        # A library's logger must keep logging; the root handler formats it.
        "disable_existing_loggers": False,
        "formatters": {"default": TEXT_FORMATTER if debug else LOGFMT_FORMATTER},
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "stream": "ext://sys.stdout",
                "formatter": "default",
            },
        },
        "root": {
            "handlers": ["console"],
            "level": os.environ.get("DJANGO_LOG_LEVEL", "INFO").upper(),
        },
        # Django and gunicorn attach own handlers (gunicorn also stops
        # propagation); without these entries their lines skip the root handler.
        "loggers": {
            # NOTSET: follow the root level (Django's default config sets INFO).
            "django": {"handlers": [], "propagate": True, "level": "NOTSET"},
            "gunicorn.error": {"handlers": [], "propagate": True},
            # gunicorn logs every request once logconfig_dict is set; nginx and
            # a reverse proxy already log requests.
            "gunicorn.access": {"handlers": [], "propagate": True, "level": "WARNING"},
            # A bad Host header (bots) is a 400, not an error worth a traceback.
            "django.security.DisallowedHost": {"level": "CRITICAL"},
        },
    }
