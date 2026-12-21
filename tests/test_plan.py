from datetime import datetime, time, timedelta

from weekpack.calendar import load
from weekpack.plan import build

from .conftest import MONDAY, SCL


def days(ics, **kw):
    events = load([str(ics)], MONDAY, MONDAY + timedelta(days=7), SCL, me=["me@x.com"])
    return build(events, MONDAY, 7, SCL, **kw)


def hm(moment):
    return moment.strftime("%H:%M")


def test_only_working_days(ics):
    assert [d.day.weekday() for d in days(ics)] == [0, 1, 2, 3, 4]


def test_free_slots_monday(ics):
    monday = days(ics)[0]
    # 9:45-10:00 is shorter than 30 minutes, so it is not offered
    assert [(hm(a), hm(b)) for a, b in monday.free] == [("09:00", "09:30"), ("13:00", "18:00")]
    assert monday.meeting_minutes == 15 + 180


def test_back_to_back_and_clash(ics):
    monday, tuesday = days(ics)[:2]
    assert [len(run) for run in monday.back_to_back] == [3]
    assert [(a.title, b.title) for a, b in tuesday.clashes] == [("Client call", "1:1 with Ana")]
    assert tuesday.meeting_minutes == 15 + 30 + 90  # overlap counted once


def test_declined_and_free_events_leave_time_free(ics):
    wednesday = days(ics)[2]
    assert [(hm(a), hm(b)) for a, b in wednesday.free] == [("09:00", "18:00")]


def test_all_day_event_blocks_the_day(ics):
    thursday = days(ics)[3]
    assert [e.title for e in thursday.all_day] == ["Team offsite"]
    assert thursday.free == [] and thursday.meeting_minutes == 15  # only the standup counts as a meeting


def test_min_slot_buffer_and_hours(ics):
    monday = days(ics, hours=(time(8), time(12)), min_slot=45, buffer=10)[0]
    assert [(hm(a), hm(b)) for a, b in monday.free] == [("08:00", "09:20")]


def test_now_rounds_up_and_skips_the_past(ics):
    now = datetime(MONDAY.year, MONDAY.month, MONDAY.day, 14, 7, tzinfo=SCL)
    monday = build(load([str(ics)], MONDAY, MONDAY + timedelta(days=1), SCL), MONDAY, 1, SCL, now=now)[0]
    assert [(hm(a), hm(b)) for a, b in monday.free] == [("14:15", "18:00")]


def test_weekend_days_on_request(ics):
    assert [d.day.weekday() for d in days(ics, weekdays={5, 6})] == [5, 6]
