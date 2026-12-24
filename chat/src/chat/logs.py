"""One JSON log line per request, on stderr, without any message text or credential."""

import json
import logging
import sys
from typing import IO

request_logger = logging.getLogger("chat.request")


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps({"event": "request", **getattr(record, "fields", {})})


def setup_logging(stream: IO[str] | None = None) -> logging.Handler:
    """Send the request lines to `stream` (stderr by default) as JSON; returns the handler."""
    handler = logging.StreamHandler(stream or sys.stderr)
    handler.setFormatter(JsonFormatter())
    request_logger.addHandler(handler)
    request_logger.setLevel(logging.INFO)
    request_logger.propagate = False
    return handler


def log_request(**fields) -> None:
    request_logger.info("request", extra={"fields": fields})
