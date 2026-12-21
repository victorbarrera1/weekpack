"""Read .ics calendars (files or URLs) and expand their events, repeats included, over a date range."""

from __future__ import annotations

import urllib.request
import warnings
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import icalendar
import recurring_ical_events


class CalendarError(Exception):
    """A source that could not be read as an iCalendar file."""


@dataclass
class Event:
    title: str
    start: datetime  # aware, in the display time zone
    end: datetime
    all_day: bool = False
    busy: bool = True
    attendees: int = 0
    organizer: str = ""
    location: str = ""
    calendar: str = ""
    declined: bool = False
    tentative: bool = False
    uid: str = ""
    extra: dict = field(default_factory=dict)

    @property
    def minutes(self) -> int:
        return int((self.end - self.start).total_seconds() // 60)


def _read(source: str) -> bytes:
    if source.startswith(("http://", "https://", "webcal://")):
        url = "https://" + source.split("://", 1)[1] if source.startswith("webcal://") else source
        request = urllib.request.Request(url, headers={"User-Agent": "weekpack"})
        with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - the user gives the URL
            return response.read()
    return Path(source).read_bytes()


def _as_datetime(value, tz: ZoneInfo) -> tuple[datetime, bool]:
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=tz)  # floating time: the calendar owner's local time
        return value.astimezone(tz), False
    return datetime.combine(value, time.min, tzinfo=tz), True


def _addresses(values) -> list:
    if values is None:
        return []
    return values if isinstance(values, list) else [values]


def _expand(cal, start: datetime, end: datetime) -> list:
    """Expand repeats; if one broken event spoils the calendar, expand the events one by one."""
    try:
        return list(recurring_ical_events.of(cal, skip_bad_series=True).between(start, end))
    except (ValueError, TypeError, KeyError):
        pass
    timezones = [c for c in cal.walk("VTIMEZONE")]
    found = []
    for event in cal.walk("VEVENT"):
        single = icalendar.Calendar()
        for tz in timezones:
            single.add_component(tz)
        single.add_component(event)
        try:
            found.extend(recurring_ical_events.of(single, skip_bad_series=True).between(start, end))
        except (ValueError, TypeError, KeyError):
            continue  # an event the calendar app itself could not have shown
    return found


def load(
    sources: list[str],
    start: date,
    end: date,
    tz: ZoneInfo,
    me: list[str] | None = None,
) -> list[Event]:
    """Every event that touches [start, end), sorted, in the time zone tz."""
    mine = {m.lower().removeprefix("mailto:") for m in (me or [])}
    events: list[Event] = []
    window_start = datetime.combine(start, time.min, tzinfo=tz)
    window_end = datetime.combine(end, time.min, tzinfo=tz)
    for source in sources:
        raw = _read(source).decode("utf-8", errors="replace")
        # some exporters leave spaces at the end of lines ("20030819T222017Z "), which breaks parsing
        raw = "\r\n".join(line.rstrip(" \t") for line in raw.splitlines())
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")  # vendor-prefixed TZIDs are guessed fine
                cal = icalendar.Calendar.from_ical(raw)
        except ValueError as error:
            raise CalendarError(f"{source}: not a readable calendar ({error})") from error
        name = str(cal.get("X-WR-CALNAME", "") or Path(source).stem)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            components = _expand(cal, window_start, window_end)
        for component in components:
            if str(component.get("STATUS", "")).upper() == "CANCELLED":
                continue
            dtstart = component.get("DTSTART")
            if dtstart is None:
                continue
            begin, all_day = _as_datetime(dtstart.dt, tz)
            dtend = component.get("DTEND")
            if dtend is not None:
                finish, _ = _as_datetime(dtend.dt, tz)
            elif component.get("DURATION") is not None:
                finish = begin + component.get("DURATION").dt
            else:
                finish = begin + (timedelta(days=1) if all_day else timedelta(0))
            attendees = _addresses(component.get("ATTENDEE"))
            declined = tentative = False
            for attendee in attendees:
                address = str(attendee).lower().removeprefix("mailto:")
                if address in mine:
                    status = str(attendee.params.get("PARTSTAT", "")).upper()
                    declined = status == "DECLINED"
                    tentative = status == "TENTATIVE"
            transparent = str(component.get("TRANSP", "OPAQUE")).upper() == "TRANSPARENT"
            outlook_free = str(component.get("X-MICROSOFT-CDO-BUSYSTATUS", "")).upper() in (
                "FREE",
                "WORKINGELSEWHERE",
            )
            events.append(
                Event(
                    title=str(component.get("SUMMARY", "") or "(no title)").strip(),
                    start=begin,
                    end=max(finish, begin),
                    all_day=all_day,
                    # all-day events count as busy only when not marked free (holidays, time off)
                    busy=not transparent and not declined and not (all_day and outlook_free),
                    attendees=len(attendees),
                    organizer=str(component.get("ORGANIZER", "") or "").lower().removeprefix("mailto:"),
                    location=str(component.get("LOCATION", "") or "").strip(),
                    calendar=name,
                    declined=declined,
                    tentative=tentative,
                    uid=str(component.get("UID", "")),
                )
            )
    events.sort(key=lambda e: (e.start, e.end, e.title))
    # the same meeting in two calendars counts once
    unique: dict[tuple, Event] = {}
    for event in events:
        unique.setdefault((event.uid or event.title, event.start, event.end), event)
    return list(unique.values())
