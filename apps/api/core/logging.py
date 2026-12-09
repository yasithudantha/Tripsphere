import json
import logging
import re
from datetime import datetime, timezone
from core.middleware import current_correlation_id

SECRET_PATTERNS = [
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r'("(?:password|secret|token|api_key|authorization|cvv|pan)"\s*:\s*")[^"]*(")', re.IGNORECASE), r"\1[REDACTED]\2"),
    (re.compile(r"\b(?:\d[ -]*?){13,19}\b"), "[REDACTED_PAN]"),
]

class SecretRedactingFilter(logging.Filter):
    def filter(self, record):
        msg = record.getMessage()
        for pattern, replacement in SECRET_PATTERNS:
            msg = pattern.sub(replacement, msg)
        record.msg = msg
        record.args = ()
        return True

class JsonFormatter(logging.Formatter):
    def format(self, record):
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "correlation_id": current_correlation_id.get() or None,
            "message": record.getMessage(),
        }
        return json.dumps(payload)