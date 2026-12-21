"""A small calendar written on the fly, with the tricky parts real calendars have."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
from icalendar import Calendar, Event, vCalAddress

SCL = ZoneInfo("America/Santiago")
MAD = ZoneInfo("Europe/Madrid")
MONDAY = date(2026, 3, 16)  # a Monday, after Chile's DST change (UTC-3)


def event(title, start, end, **extra):
    e = Event()
    e.add("summary", title)
    e.add("dtstart", start)
    e.add("dtend", end)
    e.add("uid", f"{title}-{start.isoformat()}@test")
    for key, value in extra.items():
        if key == "attendees":
            for address, status in value:
                a = vCalAddress(f"mailto:{address}")
                a.params["PARTSTAT"] = status
                e.add("attendee", a, encode=0)
        else:
            e.add(key, value)
    return e


def at(day_offset, hour, minute=0, tz=SCL):
    d = MONDAY + timedelta(days=day_offset)
    return datetime(d.year, d.month, d.day, hour, minute, tzinfo=tz)


def calendar() -> Calendar:
    cal = Calendar()
    cal.add("prodid", "-//weekpack tests//")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", "Work")
    # daily standup 9:30-9:45 on weekdays, skipped on Wednesday
    standup = event(
        "Standup",
        at(0, 9, 30),
        at(0, 9, 45),
        rrule={"freq": "weekly", "byday": ["MO", "TU", "WE", "TH", "FR"]},
    )
    standup.add("exdate", at(2, 9, 30))
    cal.add_component(standup)
    # Monday: three meetings back to back, 10-11, 11-12, 12-13
    for i, name in enumerate(["Design review", "Budget", "Hiring sync"]):
        cal.add_component(
            event(
                name,
                at(0, 10 + i),
                at(0, 11 + i),
                attendees=[("me@x.com", "ACCEPTED"), ("a@x.com", "ACCEPTED")],
            )
        )
    # Tuesday: two meetings that overlap
    cal.add_component(event("Client call", at(1, 14), at(1, 15)))
    cal.add_component(event("1:1 with Ana", at(1, 14, 30), at(1, 15, 30)))
    # Tuesday: a meeting set in Madrid time, 17:00 Madrid = 13:00 Santiago
    cal.add_component(event("Madrid sync", at(1, 17, tz=MAD), at(1, 17, 30, tz=MAD)))
    # Wednesday: one I declined and one shown as free
    cal.add_component(event("All hands", at(2, 11), at(2, 12), attendees=[("me@x.com", "DECLINED")]))
    cal.add_component(event("Focus (optional)", at(2, 15), at(2, 16), transp="TRANSPARENT"))
    # Thursday: all-day holiday
    cal.add_component(event("Team offsite", MONDAY + timedelta(days=3), MONDAY + timedelta(days=4)))
    # Friday: cancelled
    cancelled = event("Retro", at(4, 16), at(4, 17))
    cancelled.add("status", "CANCELLED")
    cal.add_component(cancelled)
    return cal


@pytest.fixture
def ics(tmp_path):
    path = tmp_path / "work.ics"
    path.write_bytes(calendar().to_ical())
    return path
