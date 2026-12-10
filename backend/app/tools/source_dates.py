"""Parse publisher-supplied dates without using retrieval time as publication time."""

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime


def publication_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        date = datetime.fromisoformat(value)
    except ValueError:
        try:
            date = parsedate_to_datetime(value)
        except (TypeError, ValueError, OverflowError):
            return None
    return date.replace(tzinfo=date.tzinfo or timezone.utc)
