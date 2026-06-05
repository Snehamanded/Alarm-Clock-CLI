"""CLI entry point for the alarm clock application."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime, timedelta

import store
from alarm import Alarm, create_alarm, parse_time, run_alarm_loop


def build_parser() -> argparse.ArgumentParser:
    """Build the argparse parser with all subcommands."""
    parser = argparse.ArgumentParser(
        prog="alarm_clock",
        description="A simple CLI alarm clock.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    set_parser = subparsers.add_parser("set", help="Set an alarm and wait for it to fire")
    set_parser.add_argument("time", help="Alarm time in 24-hour HH:MM format, e.g. 07:30")
    set_parser.add_argument("label", nargs="?", default="Alarm", help="Optional alarm label")

    subparsers.add_parser("list", help="List all pending alarms")

    cancel_parser = subparsers.add_parser("cancel", help="Cancel a pending alarm by ID")
    cancel_parser.add_argument("alarm_id", help="Alarm ID (full or first 8 chars)")

    snooze_parser = subparsers.add_parser(
        "snooze", help="Snooze a pending alarm by ID"
    )
    snooze_parser.add_argument("alarm_id", help="Alarm ID (full or first 8 chars)")
    snooze_parser.add_argument(
        "minutes",
        nargs="?",
        type=int,
        default=5,
        help="Snooze duration in minutes (default: 5)",
    )

    return parser


def cmd_set(time_str: str, label: str) -> None:
    """Handle the 'set' subcommand."""
    try:
        alarm = create_alarm(time_str, label)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        print("Usage: python main.py set 07:30 [\"Wake up\"]", file=sys.stderr)
        sys.exit(1)

    now = datetime.now()
    hour, minute = parse_time(time_str)
    today_target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if today_target <= now:
        print(
            f"Note: {time_str} has already passed today — "
            f"scheduling for tomorrow."
        )

    run_alarm_loop(alarm)


def cmd_list() -> None:
    """Handle the 'list' subcommand."""
    pending = store.get_pending_alarms()
    if not pending:
        print("No pending alarms.")
        print(f"Set one with: python main.py set 07:30 \"Wake up\"")
        return

    print(f"{'ID':<10} {'FIRE AT':<22} {'LABEL'}")
    print("-" * 50)
    for alarm_data in pending:
        alarm = Alarm.from_dict(alarm_data)
        fire_str = alarm.fire_at.strftime("%Y-%m-%d %H:%M:%S")
        print(f"{alarm.id:<10} {fire_str:<22} {alarm.label}")


def cmd_cancel(alarm_id: str) -> None:
    """Handle the 'cancel' subcommand."""
    alarm_data = store.get_alarm(alarm_id)
    if alarm_data is None:
        print(f"Error: No alarm found with ID '{alarm_id}'.", file=sys.stderr)
        sys.exit(1)

    if alarm_data.get("status") != "pending":
        print(
            f"Error: Alarm '{alarm_id}' is not pending (status: {alarm_data.get('status')}).",
            file=sys.stderr,
        )
        sys.exit(1)

    store.update_alarm(alarm_id, {"status": "cancelled"})
    print(f"Alarm {alarm_data['id']} cancelled.")


def cmd_snooze(alarm_id: str, minutes: int) -> None:
    """Handle the 'snooze' subcommand."""
    if minutes < 1:
        print("Error: Snooze minutes must be at least 1.", file=sys.stderr)
        sys.exit(1)

    alarm_data = store.get_alarm(alarm_id)
    if alarm_data is None:
        print(f"Error: No alarm found with ID '{alarm_id}'.", file=sys.stderr)
        sys.exit(1)

    if alarm_data.get("status") != "pending":
        print(
            f"Error: Alarm '{alarm_id}' is not pending (status: {alarm_data.get('status')}).",
            file=sys.stderr,
        )
        sys.exit(1)

    alarm = Alarm.from_dict(alarm_data)
    new_fire_at = datetime.now() + timedelta(minutes=minutes)
    store.update_alarm(
        alarm_id,
        {
            "fire_at": new_fire_at.isoformat(),
            "status": "pending",
        },
    )
    print(f"Alarm {alarm.id} snoozed for {minutes} minute(s).")
    print(f"New fire time: {new_fire_at.strftime('%Y-%m-%d %H:%M:%S')}")


def main(argv: list[str] | None = None) -> None:
    """Parse arguments and dispatch to the appropriate subcommand."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "set":
        cmd_set(args.time, args.label)
    elif args.command == "list":
        cmd_list()
    elif args.command == "cancel":
        cmd_cancel(args.alarm_id)
    elif args.command == "snooze":
        cmd_snooze(args.alarm_id, args.minutes)


if __name__ == "__main__":
    main()
