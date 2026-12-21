"""Build examples/week/work.ics: a made-up, busy work week to try weekpack on.

Usage: python examples/week/make_ics.py
"""

from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from icalendar import Calendar, Event, vCalAddress

HERE = Path(__file__).resolve().parent
TZ = ZoneInfo("America/Santiago")
MONDAY = date(2027, 1, 4)


def at(day: int, hour: int, minute: int = 0, tz: ZoneInfo = TZ) -> datetime:
    d = MONDAY + timedelta(days=day)
    return datetime(d.year, d.month, d.day, hour, minute, tzinfo=tz)


def add(cal, title, start, end, people=0, me=None, **extra):
    event = Event()
    event.add("summary", title)
    event.add("dtstart", start)
    event.add("dtend", end)
    event.add("uid", f"{title}-{start:%Y%m%d%H%M}@example.com")
    if me:
        attendee = vCalAddress("mailto:sam@northwind.dev")
        attendee.params["PARTSTAT"] = me
        event.add("attendee", attendee, encode=0)
    for i in range(people):
        event.add("attendee", vCalAddress(f"mailto:person{i}@example.com"), encode=0)
    for key, value in extra.items():
        event.add(key, value)
    cal.add_component(event)
    return event


def main() -> None:
    cal = Calendar()
    cal.add("prodid", "-//weekpack example//")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", "Work")
    standup = add(
        cal,
        "Standup",
        at(0, 9, 30),
        at(0, 9, 45),
        6,
        rrule={"freq": "daily", "byday": ["MO", "TU", "WE", "TH", "FR"]},
    )
    standup.add("exdate", at(4, 9, 30))
    add(cal, "Roadmap review", at(0, 10), at(0, 11, 30), 8)
    add(cal, "Pricing workshop", at(0, 11, 30), at(0, 12, 30), 5)
    add(cal, "Lunch with Ana", at(0, 13), at(0, 14), 1)
    add(cal, "Client call: Acme", at(1, 11), at(1, 12), 4)
    add(cal, "Hiring: frontend interview", at(1, 11, 30), at(1, 12, 15), 2)
    add(
        cal,
        "Sync with Madrid team",
        at(1, 17, tz=ZoneInfo("Europe/Madrid")),
        at(1, 18, tz=ZoneInfo("Europe/Madrid")),
        5,
    )
    add(cal, "1:1 with Ben", at(2, 15), at(2, 15, 30), 1)
    add(cal, "All hands", at(2, 16), at(2, 17), 40, me="DECLINED")
    add(cal, "Board prep", at(3, 9, 45), at(3, 10, 45), 3)
    add(cal, "Board meeting", at(3, 10, 45), at(3, 12, 45), 7)
    add(cal, "Board follow-ups", at(3, 12, 45), at(3, 13, 30), 3)
    add(cal, "Demo day", at(3, 16), at(3, 18), 20)
    add(cal, "Company holiday", MONDAY + timedelta(days=4), MONDAY + timedelta(days=5))
    (HERE / "work.ics").write_bytes(cal.to_ical())
    print(f"wrote {HERE / 'work.ics'}")


if __name__ == "__main__":
    main()
