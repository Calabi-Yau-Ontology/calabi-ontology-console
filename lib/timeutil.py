from __future__ import annotations

from datetime import datetime, timedelta, timezone


def now_rfc3339() -> str:
  return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def default_since_rfc3339(days_back: int = 30) -> str:
  dt = datetime.now(timezone.utc) - timedelta(days=days_back)
  return dt.replace(hour=0, minute=0, second=0, microsecond=0).isoformat().replace(
    "+00:00", "Z"
  )
