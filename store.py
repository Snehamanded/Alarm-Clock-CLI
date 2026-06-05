"""JSON persistence for alarm data."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

ALARM_DIR: Path = Path.home() / ".alarm_clock"
ALARM_FILE: Path = ALARM_DIR / "alarms.json"


def ensure_store() -> None:
    """Create the alarm storage directory if it does not exist."""
    ALARM_DIR.mkdir(parents=True, exist_ok=True)
    if not ALARM_FILE.exists():
        ALARM_FILE.write_text("[]", encoding="utf-8")


def load_alarms() -> list[dict[str, Any]]:
    """Load all alarms from the JSON store."""
    ensure_store()
    try:
        data = json.loads(ALARM_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []
    if not isinstance(data, list):
        return []
    return data


def save_alarms(alarms: list[dict[str, Any]]) -> None:
    """Persist the full alarm list to disk."""
    ensure_store()
    ALARM_FILE.write_text(
        json.dumps(alarms, indent=2, default=str),
        encoding="utf-8",
    )


def add_alarm(alarm: dict[str, Any]) -> None:
    """Append a new alarm to the store."""
    alarms = load_alarms()
    alarms.append(alarm)
    save_alarms(alarms)


def get_alarm(alarm_id: str) -> dict[str, Any] | None:
    """Return a single alarm by ID, or None if not found."""
    for alarm in load_alarms():
        if alarm.get("id") == alarm_id or alarm.get("id", "").startswith(alarm_id):
            return alarm
    return None


def update_alarm(alarm_id: str, updates: dict[str, Any]) -> bool:
    """Apply updates to an alarm matched by full or partial ID."""
    alarms = load_alarms()
    updated = False
    for i, alarm in enumerate(alarms):
        if alarm.get("id") == alarm_id or alarm.get("id", "").startswith(alarm_id):
            alarms[i] = {**alarm, **updates}
            updated = True
            break
    if updated:
        save_alarms(alarms)
    return updated


def remove_alarm(alarm_id: str) -> bool:
    """Remove an alarm by full or partial ID."""
    alarms = load_alarms()
    new_alarms = [
        a
        for a in alarms
        if a.get("id") != alarm_id and not a.get("id", "").startswith(alarm_id)
    ]
    if len(new_alarms) == len(alarms):
        return False
    save_alarms(new_alarms)
    return True


def get_pending_alarms() -> list[dict[str, Any]]:
    """Return all alarms with status 'pending'."""
    return [a for a in load_alarms() if a.get("status") == "pending"]
