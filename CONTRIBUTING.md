# Contributing to weekpack

Thanks for helping! weekpack is small on purpose: Python 3.10+, two runtime dependencies (icalendar and recurring-ical-events), no accounts, and nothing that writes to a calendar.

## Setup

```bash
git clone https://github.com/victorbarrera1/weekpack && cd weekpack
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest
ruff check . && ruff format --check .
```

## Branches (git flow)

- `main` holds released versions only, each one tagged (`v0.1.0`, ...).
- `develop` is where the next version comes together.
- Work on `feature/<short-name>` branches created from `develop`, and open your PR against `develop`.
- Releases go through `release/<version>` and are merged into `main` and back into `develop`.
- Urgent fixes for a release go through `hotfix/<version>` from `main`.

## Commits

Small commits, one topic each, in the form `type(scope): description`, for example `fix(calendar): skip events with an end before their start`. Types: `feat`, `fix`, `docs`, `test`, `refactor`, `chore`.

## What makes a good PR

- A test for every behavior change, built with the helpers in `tests/conftest.py`.
- No new runtime dependencies. The network is only used to download a calendar address the user gives.
- Never write to a calendar: weekpack only reads.
- A calendar quirk from a real app comes with a test that reproduces it.
- Update `CHANGELOG.md` under **Unreleased**.

## Reporting a calendar that comes out wrong

Please include the `VEVENT` block (and its `VTIMEZONE` if there is one) with titles and addresses changed, the command you ran with `--tz`, what weekpack printed and what you expected.
