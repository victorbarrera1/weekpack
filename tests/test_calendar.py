from datetime import timedelta

import pytest

from weekpack.calendar import CalendarError, load

from .conftest import MONDAY, SCL


def events(ics, **kw):
    return load([str(ics)], MONDAY, MONDAY + timedelta(days=5), SCL, **kw)


def test_repeats_and_exceptions(ics):
    standups = [e for e in events(ics) if e.title == "Standup"]
    assert [e.start.weekday() for e in standups] == [0, 1, 3, 4]  # Wednesday removed


def test_time_zones_are_converted(ics):
    madrid = next(e for e in events(ics) if e.title == "Madrid sync")
    assert (madrid.start.hour, madrid.start.minute) == (13, 0)


def test_declined_free_and_cancelled(ics):
    found = {e.title: e for e in events(ics, me=["me@x.com"])}
    assert found["All hands"].declined and not found["All hands"].busy
    assert not found["Focus (optional)"].busy
    assert "Retro" not in found
    assert found["Team offsite"].all_day and found["Team offsite"].busy  # not marked free


def test_declined_needs_me(ics):
    found = {e.title: e for e in events(ics)}
    assert found["All hands"].busy  # without --me nobody knows it was declined


def test_attendees_and_calendar_name(ics):
    budget = next(e for e in events(ics) if e.title == "Budget")
    assert budget.attendees == 2 and budget.calendar == "Work" and budget.minutes == 60


def test_bad_file(tmp_path):
    path = tmp_path / "bad.ics"
    path.write_text(
        "BEGIN:VCALENDAR\nBEGIN:VEVENT\nDTSTART:20260101T100000Z\nFREEBUSY:20260101T100000Z/20250101T100000Z\nEND:VEVENT\nEND:VCALENDAR\n"
    )
    with pytest.raises(CalendarError):
        load([str(path)], MONDAY, MONDAY + timedelta(days=1), SCL)


def test_trailing_spaces_are_tolerated(tmp_path):
    text = (
        "BEGIN:VCALENDAR\r\nVERSION:2.0\r\nBEGIN:VEVENT\r\nUID:x \r\nDTSTAMP:20260316T120000Z \r\n"
        "DTSTART:20260316T150000Z\r\nDTEND:20260316T160000Z\r\nSUMMARY:Call \r\nEND:VEVENT\r\nEND:VCALENDAR\r\n"
    )
    path = tmp_path / "spaces.ics"
    path.write_text(text)
    assert [e.title for e in load([str(path)], MONDAY, MONDAY + timedelta(days=1), SCL)] == ["Call"]
