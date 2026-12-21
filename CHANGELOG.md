# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-21

### Added

- `weekpack free`: free slots in working hours, as text for an email or chat, in English or Spanish, with 12-hour clocks, a second time zone, a minimum slot length and a buffer around meetings.
- `weekpack week`: a week brief with hours in meetings, the busiest day, the longest free block, clashes and back-to-back runs, ending with a planning request for a chatbot; `--private` hides titles, places and calendar names; JSON output.
- `.ics` files and `https://` or `webcal://` calendar addresses, with repeating events, exceptions, time zones, declined, free, all-day and cancelled events, and duplicates across calendars counted once.
- Tolerance for real-world exports with trailing spaces and vendor time zone names, and a clear error for files that can't be read.
