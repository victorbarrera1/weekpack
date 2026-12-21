"""Command line interface: weekpack free | week."""

from __future__ import annotations

import argparse
import os
import sys
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from weekpack import __version__, render
from weekpack.calendar import CalendarError, load
from weekpack.plan import build

WEEKDAYS = {"mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6}


def _tz(value: str | None) -> ZoneInfo:
    name = value or os.environ.get("WEEKPACK_TZ") or os.environ.get("TZ")
    if not name:
        try:
            local = datetime.now().astimezone().tzinfo
            key = getattr(local, "key", None)
            if key:
                return ZoneInfo(key)
            link = os.path.realpath("/etc/localtime")
            if "zoneinfo/" in link:
                return ZoneInfo(link.split("zoneinfo/", 1)[1])
        except (OSError, ZoneInfoNotFoundError):
            pass
        name = "UTC"
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError) as error:
        raise argparse.ArgumentTypeError(
            f"unknown time zone: {name} (use names like America/Santiago)"
        ) from error


def _hours(value: str) -> tuple[time, time]:
    try:
        a, b = value.split("-")
        parse = lambda t: time(int(t.split(":")[0]), int(t.split(":")[1]) if ":" in t else 0)  # noqa: E731
        start, end = parse(a), parse(b)
    except (ValueError, IndexError) as error:
        raise argparse.ArgumentTypeError(f"hours look like 9-18 or 8:30-17:30, not {value}") from error
    if end <= start:
        raise argparse.ArgumentTypeError("the end of the day must be after its start")
    return start, end


def _days(value: str) -> set[int]:
    try:
        if "-" in value:
            a, b = (WEEKDAYS[p.strip().lower()[:3]] for p in value.split("-"))
            return set(range(a, b + 1)) if a <= b else set(range(a, 7)) | set(range(0, b + 1))
        return {WEEKDAYS[p.strip().lower()[:3]] for p in value.split(",")}
    except KeyError as error:
        raise argparse.ArgumentTypeError(f"days look like mon-fri or mon,wed,fri, not {value}") from error


def _start(value: str | None, tz: ZoneInfo, whole_week: bool) -> date:
    today = datetime.now(tz).date()
    if value in (None, "today"):
        return today
    if value == "tomorrow":
        return today + timedelta(days=1)
    if value == "next-week":
        return today + timedelta(days=7 - today.weekday())
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise SystemExit(
            f"weekpack: --from takes YYYY-MM-DD, today, tomorrow or next-week, not {value}"
        ) from error


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="weekpack",
        description="Turn .ics calendars into availability text and a week brief for AI planning.",
    )
    parser.add_argument("--version", action="version", version=f"weekpack {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p, days):
        p.add_argument("calendars", nargs="+", help=".ics files or https:// (webcal://) calendar addresses")
        p.add_argument("--from", dest="start", help="first day: YYYY-MM-DD, today, tomorrow or next-week")
        p.add_argument("--days", type=int, default=days, help=f"how many days to cover (default {days})")
        p.add_argument("--tz", help="your time zone, like America/Santiago (default: this computer's)")
        p.add_argument(
            "--hours", type=_hours, default=(time(9), time(18)), help="working hours (default 9-18)"
        )
        p.add_argument(
            "--weekdays", type=_days, default={0, 1, 2, 3, 4}, help="working days (default mon-fri)"
        )
        p.add_argument(
            "--me", action="append", help="your address, to skip meetings you declined (repeatable)"
        )
        p.add_argument("--12h", dest="ampm", action="store_true", help="show 2pm instead of 14:00")

    p = sub.add_parser("free", help="your free slots, as text to paste in an email or chat")
    common(p, 5)
    p.add_argument("--min", dest="min_slot", type=int, default=30, help="shortest slot to offer, in minutes")
    p.add_argument("--buffer", type=int, default=0, help="minutes to keep free around meetings")
    p.add_argument("--lang", choices=["en", "es"], default="en")
    p.add_argument("--also", help="also show each slot in this time zone, e.g. Europe/Madrid")
    p.set_defaults(command="free")

    p = sub.add_parser("week", help="a week brief to paste into a chatbot and plan with it")
    common(p, 7)
    p.add_argument("--private", action="store_true", help="hide titles, places and calendar names")
    p.add_argument("--format", choices=["md", "json"], default="md")
    p.set_defaults(command="week")
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        tz = _tz(args.tz)
        also = _tz(args.also) if getattr(args, "also", None) else None
    except argparse.ArgumentTypeError as error:
        parser.error(str(error))
    start = _start(args.start, tz, args.command == "week")
    end = start + timedelta(days=args.days)
    try:
        events = load(args.calendars, start, end, tz, me=args.me)
    except FileNotFoundError as error:
        print(f"weekpack: {error.filename}: file not found", file=sys.stderr)
        return 2
    except CalendarError as error:
        print(f"weekpack: {error}", file=sys.stderr)
        return 2
    except OSError as error:
        print(f"weekpack: could not download the calendar: {error}", file=sys.stderr)
        return 2
    now = datetime.now(tz) if args.start in (None, "today") else None
    if args.command == "free":
        days = build(
            events, start, args.days, tz, args.hours, args.weekdays, args.buffer, args.min_slot, now=now
        )
        sys.stdout.write(render.free_text(days, tz, args.lang, args.ampm, also, args.min_slot))
    else:
        days = build(events, start, args.days, tz, args.hours, args.weekdays)
        if args.format == "json":
            sys.stdout.write(render.as_json(days, args.private))
        else:
            sys.stdout.write(render.brief(days, tz, args.private, args.ampm))
    return 0
