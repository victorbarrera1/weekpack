# weekpack

**Turn your calendar into availability you can paste in an email, and a week brief your AI assistant can plan with.** Reads the `.ics` export or the secret iCal address of Google Calendar, Outlook, Apple Calendar or Fastmail, handles repeating meetings and time zones, and can hide every meeting title before you share anything.

![python](https://img.shields.io/badge/python-3.10%2B-blue)
![license](https://img.shields.io/badge/license-MIT-green)

![weekpack printing free slots and a private week brief](docs/demo.gif)

```bash
pipx install git+https://github.com/victorbarrera1/weekpack
```

## Why

Two small jobs eat time every week. Someone asks "when are you free?" and you flip between your calendar and the email, typing slots by hand and converting time zones in your head. And when you ask a chatbot to help plan your week, it can't see your calendar, so you describe it badly or paste a screenshot.

weekpack does both from the calendar file you already have. Nothing is uploaded, no account is connected, and `--private` replaces every title, place and calendar name with "busy" so you can share the shape of your week without its contents.

## Usage

```bash
weekpack free work.ics                         # your free slots in the next 5 days
weekpack week work.ics --from next-week        # a brief of next week to paste into a chatbot
```

```
Here's when I'm free (Santiago time):
- Mon Jan 4: 9:00–9:30, 12:30–13:00 or 14:00–18:00
- Tue Jan 5: 9:00–9:30, 9:45–11:00, 12:15–13:00 or 14:00–18:00
- Thu Jan 7: 9:00–9:30 or 13:30–16:00
```

Spanish, 12-hour clocks and a second time zone for the person you write to:

```bash
weekpack free work.ics --lang es --12h --also Europe/Madrid
# - lun 4 ene: 9am–9:30am (1pm–1:30pm Madrid), 12:30pm–1pm (4:30pm–5pm Madrid) o 2pm–6pm (6pm–10pm Madrid)
```

The week brief opens with the totals (hours in meetings, busiest day, longest free block, clashes, back-to-back runs), lists each day, and ends with a short request for the assistant: what to move or decline, which blocks to protect for deep work, what to fix today.

## Where to get your calendar

| Calendar | How |
|---|---|
| Google Calendar | Settings → your calendar → *Secret address in iCal format* (use the `https://` address directly), or Export for a `.ics` file |
| Outlook / Microsoft 365 | Settings → Calendar → Shared calendars → *Publish a calendar* → ICS link |
| Apple Calendar | File → Export, or a shared calendar's `webcal://` address |
| Fastmail, Proton, Nextcloud | the calendar's ICS export or subscription link |

Pass several calendars at once (work and personal); a meeting that appears in both counts once. Secret calendar addresses work like passwords: keep them out of scripts you share.

## Options

| Option | What it does |
|---|---|
| `--from DATE` | First day: `YYYY-MM-DD`, `today` (default), `tomorrow` or `next-week` |
| `--days N` | How many days (5 for `free`, 7 for `week`) |
| `--tz America/Santiago` | Your time zone (default: this computer's) |
| `--hours 9-18` | Working hours, e.g. `8:30-17:30` |
| `--weekdays mon-fri` | Working days, e.g. `mon,wed,fri` or `sun-thu` |
| `--me you@example.com` | Your address, so meetings you declined leave the time free |
| `free --min 30` | Shortest slot to offer, in minutes |
| `free --buffer 10` | Minutes to keep free around meetings |
| `free --lang es`, `--12h`, `--also TZ` | Spanish, 2pm instead of 14:00, a second time zone |
| `week --private` | Hide titles, places and calendar names |
| `week --format json` | Days, events, free time and clashes for scripts |

## What counts as busy

- Timed events, unless you declined them (with `--me`) or they are marked *free* (`TRANSP:TRANSPARENT`).
- All-day events block the whole day unless they are marked *free*, so holidays and time off are respected while birthdays and reminders exported as free are not.
- Cancelled events and cancelled occurrences of a series are ignored; exceptions (`EXDATE`, moved occurrences) are applied.
- Today's slots start at the next quarter hour, not in the past.

## Limits

- weekpack reads calendars; it never creates or changes events.
- It sees only the calendars you give it, so it can't know about a meeting in a calendar you left out.
- A secret iCal address can lag a few minutes behind the calendar app.

## Tested with

- A generated calendar in the test suite with daily repeats, an excluded day, a meeting set in Madrid time, a declined meeting, a free one, an all-day event and a cancelled one; and the made-up `examples/week` calendar, which runs in CI.
- Real calendar exports published in open source projects: a Google Calendar export with 47 series of Portland user groups (5,780 occurrences, clashes included), an Exchange export of maintenance windows, a university course calendar, and an older calendar with vendor time zones and trailing spaces, which weekpack now tolerates. A deliberately broken test file is refused with a clear message.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Calendars that come out wrong are the most useful bug reports: the `VEVENT` block (with titles and addresses changed) and the output you expected.

## License

[MIT](LICENSE)
