"""Availability text for emails, a week brief for chatbots, and JSON."""

from __future__ import annotations

import json
from datetime import datetime
from zoneinfo import ZoneInfo

from weekpack.plan import Day

DAYS = {
    "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
    "es": ["lun", "mar", "mié", "jue", "vie", "sáb", "dom"],
}
MONTHS = {
    "en": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
    "es": ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sept", "oct", "nov", "dic"],
}
TEXT = {
    "en": {
        "intro": "Here's when I'm free ({tz} time):",
        "none": "I don't have a free slot of {min} minutes in those days.",
        "and": "or",
        "after": "from",
        "until": "until",
    },
    "es": {
        "intro": "Estos son mis horarios libres (hora de {tz}):",
        "none": "No tengo un espacio libre de {min} minutos en esos días.",
        "and": "o",
        "after": "desde las",
        "until": "hasta las",
    },
}


def clock(moment: datetime, ampm: bool = False) -> str:
    if ampm:
        hour = moment.hour % 12 or 12
        suffix = "am" if moment.hour < 12 else "pm"
        return f"{hour}{suffix}" if moment.minute == 0 else f"{hour}:{moment.minute:02d}{suffix}"
    return f"{moment.hour}:{moment.minute:02d}"


def day_label(day, lang: str) -> str:
    if lang == "es":
        return f"{DAYS['es'][day.weekday()]} {day.day} {MONTHS['es'][day.month - 1]}"
    return f"{DAYS['en'][day.weekday()]} {MONTHS['en'][day.month - 1]} {day.day}"


def _place(tz: ZoneInfo) -> str:
    return tz.key.split("/")[-1].replace("_", " ")


def free_text(
    days: list[Day],
    tz: ZoneInfo,
    lang: str = "en",
    ampm: bool = False,
    also: ZoneInfo | None = None,
    min_slot: int = 30,
) -> str:
    words = TEXT[lang]
    lines = [words["intro"].format(tz=_place(tz))]
    found = False
    for day in days:
        if not day.free:
            continue
        found = True
        parts = []
        for a, b in day.free:
            text = f"{clock(a, ampm)}–{clock(b, ampm)}"
            if also is not None:
                x, y = a.astimezone(also), b.astimezone(also)
                text += f" ({clock(x, ampm)}–{clock(y, ampm)} {_place(also)})"
            parts.append(text)
        joined = ", ".join(parts[:-1]) + f" {words['and']} {parts[-1]}" if len(parts) > 1 else parts[0]
        lines.append(f"- {day_label(day.day, lang)}: {joined}")
    if not found:
        return words["none"].format(min=min_slot) + "\n"
    return "\n".join(lines) + "\n"


def hours(minutes: int) -> str:
    h, m = divmod(minutes, 60)
    return f"{h}h{m:02d}" if m else f"{h}h"


BRIEF_ASK = """Help me plan this week from the calendar above. Tell me:
1. Which day is the most overloaded and what I could move or decline.
2. Where my best blocks for deep work are, and what to protect.
3. Any clash or back-to-back run I should fix today.
Ask me before assuming what a meeting is about."""


def brief(days: list[Day], tz: ZoneInfo, private: bool = False, ampm: bool = False) -> str:
    if not days:
        return "No working days in this range.\n"
    first, last = days[0].day, days[-1].day
    total_busy = sum(d.meeting_minutes for d in days)
    total_free = sum(d.free_minutes for d in days)
    worst = max(days, key=lambda d: d.meeting_minutes)
    best = max(days, key=lambda d: d.longest_free())
    lines = [
        f"# My week: {day_label(first, 'en')} to {day_label(last, 'en')} ({tz.key})",
        "",
        f"- Meetings: {hours(total_busy)} across {sum(1 for d in days for e in d.events if e.busy and not e.all_day)} events; "
        f"free in working hours: {hours(total_free)}.",
        f"- Busiest day: {day_label(worst.day, 'en')} ({hours(worst.meeting_minutes)} in meetings).",
        f"- Longest free block: {day_label(best.day, 'en')}, {hours(best.longest_free())}.",
    ]
    clashes = sum(len(d.clashes) for d in days)
    if clashes:
        lines.append(f"- Clashes: {clashes} {'pair' if clashes == 1 else 'pairs'} of overlapping meetings.")
    runs = sum(len(d.back_to_back) for d in days)
    if runs:
        lines.append(f"- Back-to-back runs of 3 or more meetings: {runs}.")
    for day in days:
        lines += [
            "",
            f"## {day_label(day.day, 'en')}: {hours(day.meeting_minutes)} meetings, longest free {hours(day.longest_free())}",
        ]
        for event in day.all_day:
            mark = "" if event.busy else " (shown as free)"
            lines.append(f"- all day: {'busy' if private else event.title}{mark}")
        for event in [e for e in day.events if not e.all_day]:
            title = "busy" if private else event.title
            notes = []
            if event.attendees:
                notes.append(f"{event.attendees} {'person' if event.attendees == 1 else 'people'}")
            if event.declined:
                notes.append("declined")
            elif event.tentative:
                notes.append("tentative")
            elif not event.busy:
                notes.append("shown as free")
            if not private and event.location and len(event.location) <= 40:
                notes.append(event.location)
            extra = f" ({', '.join(notes)})" if notes else ""
            lines.append(f"- {clock(event.start, ampm)}–{clock(event.end, ampm)} {title}{extra}")
        for a, b in day.clashes:
            names = ("one meeting", "another") if private else (a.title, b.title)
            lines.append(f"- ⚠ clash: {names[0]} overlaps {names[1]} at {clock(b.start, ampm)}")
        for run in day.back_to_back:
            lines.append(
                f"- ⚠ back to back: {len(run)} meetings from {clock(run[0].start, ampm)} to {clock(run[-1].end, ampm)}"
            )
        if day.free:
            slots = ", ".join(f"{clock(a, ampm)}–{clock(b, ampm)}" for a, b in day.free)
            lines.append(f"- free: {slots}")
    lines += ["", BRIEF_ASK]
    return "\n".join(lines) + "\n"


def as_json(days: list[Day], private: bool = False) -> str:
    data = []
    for day in days:
        data.append(
            {
                "date": day.day.isoformat(),
                "meeting_minutes": day.meeting_minutes,
                "free": [[a.isoformat(), b.isoformat()] for a, b in day.free],
                "events": [
                    {
                        "title": "busy" if private else e.title,
                        "start": e.start.isoformat(),
                        "end": e.end.isoformat(),
                        "all_day": e.all_day,
                        "busy": e.busy,
                        "attendees": e.attendees,
                        "declined": e.declined,
                        "calendar": "" if private else e.calendar,
                    }
                    for e in day.events
                ],
                "clashes": [
                    ["busy" if private else a.title, "busy" if private else b.title] for a, b in day.clashes
                ],
                "back_to_back": [len(run) for run in day.back_to_back],
            }
        )
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
