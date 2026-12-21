"""Free time, meeting load, clashes and focus blocks for each day of a range."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from weekpack.calendar import Event


@dataclass
class Day:
    day: date
    start: datetime  # workday start
    end: datetime  # workday end
    events: list[Event] = field(default_factory=list)  # everything that touches the day
    busy: list[tuple[datetime, datetime]] = field(default_factory=list)  # merged busy time inside the workday
    free: list[tuple[datetime, datetime]] = field(default_factory=list)
    clashes: list[tuple[Event, Event]] = field(default_factory=list)
    back_to_back: list[list[Event]] = field(default_factory=list)
    outside: list[Event] = field(default_factory=list)  # timed events outside working hours

    @property
    def meeting_minutes(self) -> int:
        return int(sum((b - a).total_seconds() for a, b in self.busy) // 60)

    @property
    def free_minutes(self) -> int:
        return int(sum((b - a).total_seconds() for a, b in self.free) // 60)

    def longest_free(self) -> int:
        return max((int((b - a).total_seconds() // 60) for a, b in self.free), default=0)

    @property
    def all_day(self) -> list[Event]:
        return [e for e in self.events if e.all_day]


def _merge(spans: list[tuple[datetime, datetime]]) -> list[tuple[datetime, datetime]]:
    merged: list[tuple[datetime, datetime]] = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], b))
        else:
            merged.append((a, b))
    return merged


def _round_up(moment: datetime, step: int) -> datetime:
    """10:07 -> 10:15 with step 15, so offered times look like times people pick."""
    moment = moment.replace(second=0, microsecond=0)
    late = moment.minute % step
    return moment if late == 0 else moment + timedelta(minutes=step - late)


def build(
    events: list[Event],
    start: date,
    days: int,
    tz: ZoneInfo,
    hours: tuple[time, time] = (time(9), time(18)),
    weekdays: set[int] | None = None,
    buffer: int = 0,
    min_slot: int = 30,
    gap: int = 5,
    now: datetime | None = None,
) -> list[Day]:
    """One Day per working day in the range. weekdays uses Monday = 0."""
    weekdays = {0, 1, 2, 3, 4} if weekdays is None else weekdays
    out: list[Day] = []
    for offset in range(days):
        day = start + timedelta(days=offset)
        if day.weekday() not in weekdays:
            continue
        begin = datetime.combine(day, hours[0], tzinfo=tz)
        finish = datetime.combine(day, hours[1], tzinfo=tz)
        day_start = datetime.combine(day, time.min, tzinfo=tz)
        touching = [e for e in events if e.start < day_start + timedelta(days=1) and e.end > day_start]
        current = Day(day, begin, finish, touching)
        timed = [e for e in touching if e.busy and not e.all_day]
        spans = [(begin, finish) for e in touching if e.busy and e.all_day]  # a holiday blocks the day
        for e in timed:
            a, b = (
                max(e.start - timedelta(minutes=buffer), begin),
                min(e.end + timedelta(minutes=buffer), finish),
            )
            if a < b:
                spans.append((a, b))
            if e.end <= begin or e.start >= finish:
                current.outside.append(e)
        current.busy = _merge(
            [(max(e.start, begin), min(e.end, finish)) for e in timed if e.start < finish and e.end > begin]
        )
        blocked = _merge(spans)
        cursor = begin if now is None or now < begin else max(begin, _round_up(now, 15))
        for a, b in blocked:
            if a > cursor:
                current.free.append((cursor, a))
            cursor = max(cursor, b)
        if cursor < finish:
            current.free.append((cursor, finish))
        current.free = [(a, b) for a, b in current.free if (b - a) >= timedelta(minutes=min_slot)]
        for i, first in enumerate(timed):
            for second in timed[i + 1 :]:
                if second.start >= first.end:
                    break
                current.clashes.append((first, second))
        chain: list[Event] = []
        for e in sorted(timed, key=lambda x: x.start):
            if chain and timedelta(0) <= e.start - chain[-1].end <= timedelta(minutes=gap):
                chain.append(e)
            else:
                if len(chain) >= 3:
                    current.back_to_back.append(chain)
                chain = [e]
        if len(chain) >= 3:
            current.back_to_back.append(chain)
        out.append(current)
    return out
