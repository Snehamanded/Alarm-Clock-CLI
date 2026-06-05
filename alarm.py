"""Alarm model and scheduling logic."""

from __future__ import annotations

import re
import sys
import time
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

import store
from audio import play_alarm_sound

TIME_PATTERN: re.Pattern[str] = re.compile(r"^(\d{1,2}):(\d{2})$")

BANNER: str = r"""
╔══════════════════════════════════════╗
║                                      ║
║            ⏰  ALARM  ⏰              ║
║                                      ║
╚══════════════════════════════════════╝
"""


@dataclass
class Alarm:
    """Represents a single scheduled alarm."""

    id: str
    label: str
    fire_at: datetime
    status: str = "pending"

    def to_dict(self) -> dict[str, Any]:
        """Serialize the alarm for JSON storage."""
        return {
            "id": self.id,
            "label": self.label,
            "fire_at": self.fire_at.isoformat(),
            "status": self.status,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Alarm:
        """Deserialize an alarm from JSON storage."""
        fire_at = data["fire_at"]
        if isinstance(fire_at, str):
            fire_at = datetime.fromisoformat(fire_at)
        return cls(
            id=data["id"],
            label=data.get("label", "Alarm"),
            fire_at=fire_at,
            status=data.get("status", "pending"),
        )


def generate_alarm_id() -> str:
    """Generate a short 8-character alarm ID."""
    return uuid.uuid4().hex[:8]


def parse_time(time_str: str) -> tuple[int, int]:
    """
    Parse an HH:MM time string into (hour, minute).

    Raises ValueError with a helpful message on invalid input.
    """
    match = TIME_PATTERN.match(time_str.strip())
    if not match:
        raise ValueError(
            f"Invalid time format: '{time_str}'. "
            "Use 24-hour HH:MM format, e.g. 07:30 or 23:00."
        )
    hour, minute = int(match.group(1)), int(match.group(2))
    if hour > 23 or minute > 59:
        raise ValueError(
            f"Invalid time: '{time_str}'. Hour must be 0–23 and minute 0–59."
        )
    return hour, minute


def compute_fire_datetime(hour: int, minute: int, now: datetime | None = None) -> datetime:
    """
    Compute the datetime an alarm should fire.

    If the time has already passed today, schedule for tomorrow.
    """
    if now is None:
        now = datetime.now()
    candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if candidate <= now:
        candidate += timedelta(days=1)
    return candidate


def create_alarm(time_str: str, label: str = "Alarm") -> Alarm:
    """Create a new alarm from a time string and optional label."""
    hour, minute = parse_time(time_str)
    fire_at = compute_fire_datetime(hour, minute)
    return Alarm(
        id=generate_alarm_id(),
        label=label,
        fire_at=fire_at,
        status="pending",
    )


def format_countdown(seconds: int) -> str:
    """Format remaining seconds as HH:MM:SS."""
    hours, remainder = divmod(max(seconds, 0), 3600)
    minutes, secs = divmod(remainder, 60)
    return f"{hours:02d}:{minutes:02d}:{secs:02d}"


def _clear_countdown_line() -> None:
    """Erase the live countdown line."""
    sys.stdout.write("\r" + " " * 60 + "\r")
    sys.stdout.flush()


def wait_until_fire(alarm: Alarm) -> str:
    """
    Block until the alarm fires, polling the store for external changes.

    Returns one of: 'fired', 'cancelled', 'snoozed'.
    """
    while True:
        remaining = alarm.fire_at - datetime.now()
        seconds_left = int(remaining.total_seconds())

        stored = store.get_alarm(alarm.id)
        if stored is None or stored.get("status") == "cancelled":
            _clear_countdown_line()
            return "cancelled"

        if stored:
            stored_fire_at = datetime.fromisoformat(stored["fire_at"])
            if stored_fire_at != alarm.fire_at:
                alarm.fire_at = stored_fire_at
                seconds_left = int((alarm.fire_at - datetime.now()).total_seconds())

        if seconds_left <= 0:
            _clear_countdown_line()
            return "fired"

        sys.stdout.write(f"\r⏰ Alarm fires in {format_countdown(seconds_left)}")
        sys.stdout.flush()
        time.sleep(1)


def show_fire_banner(label: str) -> None:
    """Print the ASCII alarm banner with the label."""
    print(BANNER)
    print(f"  >>> {label} <<<")
    print()


def handle_fire_prompt(alarm: Alarm) -> str:
    """
    Handle the post-fire snooze/dismiss prompt.

    Returns 'snooze', 'dismiss', or 'snooze_cli' (handled externally).
    """
    sys.stdout.write("\a")
    sys.stdout.flush()
    play_alarm_sound()

    while True:
        try:
            response = input("Snooze [5m] / dismiss? (s/d): ").strip().lower()
        except EOFError:
            return "dismiss"

        if response in ("d", "dismiss", ""):
            return "dismiss"
        if response in ("s", "snooze"):
            return "snooze"
        print("Please enter 's' for snooze or 'd' for dismiss.")


def snooze_alarm(alarm: Alarm, minutes: int = 5) -> Alarm:
    """Push an alarm forward by the given number of minutes."""
    alarm.fire_at = datetime.now() + timedelta(minutes=minutes)
    alarm.status = "pending"
    store.update_alarm(alarm.id, alarm.to_dict())
    return alarm


def run_alarm_loop(alarm: Alarm) -> None:
    """
    Run the foreground alarm loop: countdown, fire, prompt, optional snooze repeat.
    """
    print(f"Alarm set! ID: {alarm.id}")
    print(f"Label: {alarm.label}")
    print(f"Will fire at: {alarm.fire_at.strftime('%Y-%m-%d %H:%M:%S')}")
    print()

    store.add_alarm(alarm.to_dict())

    try:
        while True:
            result = wait_until_fire(alarm)
            if result == "cancelled":
                print("Alarm was cancelled.")
                return

            show_fire_banner(alarm.label)
            action = handle_fire_prompt(alarm)

            if action == "dismiss":
                store.update_alarm(alarm.id, {"status": "fired"})
                print("Alarm dismissed. Goodbye.")
                return

            alarm = snooze_alarm(alarm, minutes=5)
            print(f"Snoozed for 5 minutes. Next fire: {alarm.fire_at.strftime('%H:%M:%S')}")
            print()
    except KeyboardInterrupt:
        _clear_countdown_line()
        store.update_alarm(alarm.id, {"status": "cancelled"})
        print("\nAlarm cancelled. Goodbye.")
        sys.exit(0)
