"""Secure logging configuration with automated secret redaction."""

import logging
import re
import sys
from pathlib import Path
from typing import Optional


class SecretRedactingFormatter(logging.Formatter):
    """Strips API tokens, keys, and sensitive credential patterns from log output."""

    PATTERNS = [
        (
            re.compile(
                r'(?i)(apify_api_token|gemini_api_key|tavily_api_key|exa_api_key|'
                r'supabase_anon_key|api_token|api_key|token|secret|password)["\']?\s*[:=]\s*["\']?([a-zA-Z0-9_\-\.]{8,})["\']?'
            ),
            r"\1: [REDACTED]",
        ),
        (re.compile(r"tvly-[a-zA-Z0-9_\-]{12,}"), "[REDACTED_TAVILY_KEY]"),
        (re.compile(r"apify_api_[a-zA-Z0-9]{16,}"), "[REDACTED_APIFY_TOKEN]"),
        (re.compile(r"AIza[0-9A-Za-z\-_]{20,}"), "[REDACTED_GEMINI_KEY]"),
    ]

    def format(self, record: logging.LogRecord) -> str:
        msg = super().format(record)
        for pattern, replacement in self.PATTERNS:
            msg = pattern.sub(replacement, msg)
        return msg


def setup_logger(
    name: str = "researchdesk",
    log_dir: Optional[Path] = None,
    level: int = logging.INFO,
) -> logging.Logger:
    logger = logging.getLogger(name)
    logger.setLevel(level)

    if not logger.handlers:
        formatter = SecretRedactingFormatter(
            fmt="%(asctime)s [%(levelname)s] [%(name)s]: %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setLevel(level)
        console_handler.setFormatter(formatter)
        logger.addHandler(console_handler)

        if log_dir:
            log_dir.mkdir(parents=True, exist_ok=True)
            file_handler = logging.FileHandler(log_dir / "researchdesk.log", encoding="utf-8")
            file_handler.setLevel(level)
            file_handler.setFormatter(formatter)
            logger.addHandler(file_handler)

    return logger
