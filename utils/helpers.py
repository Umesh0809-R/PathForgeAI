"""Shared helper utilities and logging configuration."""

from datetime import date, datetime
import json
import logging
from typing import Any, List

import config


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger writing to logs/careersphere.log."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        logger.setLevel(logging.INFO)
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s"
        )
        file_handler = logging.FileHandler(
            config.LOGS_DIR / "careersphere.log", encoding="utf-8"
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    return logger


def safe_json_loads(raw: Any, default: Any = None) -> Any:
    """Parse JSON safely, returning default on invalid or empty input."""
    if raw is None:
        return [] if default is None else default
    if isinstance(raw, (list, dict)):
        return raw
    try:
        return json.loads(str(raw))
    except (json.JSONDecodeError, TypeError):
        return [] if default is None else default


def parse_date(date_str: str) -> date:
    """Parse YYYY-MM-DD strings safely, falling back to today."""
    try:
        return datetime.strptime(str(date_str).strip()[:10], "%Y-%m-%d").date()
    except (ValueError, TypeError):
        return datetime.now().date()


def normalize_skill_list(skills: List[str]) -> List[str]:
    """Deduplicate skills preserving order and stripping whitespace."""
    seen = set()
    result = []
    for item in skills:
        cleaned = str(item).strip()
        if cleaned and cleaned.lower() not in seen:
            seen.add(cleaned.lower())
            result.append(cleaned)
    return result
