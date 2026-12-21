import json

from weekpack.cli import main

FROM = ["--from", "2026-03-16", "--tz", "America/Santiago", "--me", "me@x.com"]


def run(capsys, *args):
    code = main(list(args))
    out = capsys.readouterr()
    return code, out.out, out.err


def test_free_text(capsys, ics):
    code, out, _ = run(capsys, "free", str(ics), *FROM)
    assert code == 0
    lines = out.splitlines()
    assert lines[0] == "Here's when I'm free (Santiago time):"
    assert lines[1] == "- Mon Mar 16: 9:00–9:30 or 13:00–18:00"
    assert "- Wed Mar 18: 9:00–18:00" in lines


def test_free_in_spanish_with_other_zone_and_12h(capsys, ics):
    _, out, _ = run(
        capsys, "free", str(ics), *FROM, "--lang", "es", "--also", "Europe/Madrid", "--12h", "--days", "1"
    )
    assert out.splitlines() == [
        "Estos son mis horarios libres (hora de Santiago):",
        "- lun 16 mar: 9am–9:30am (1pm–1:30pm Madrid) o 1pm–6pm (5pm–10pm Madrid)",
    ]


def test_no_free_time(capsys, ics):
    _, out, _ = run(capsys, "free", str(ics), *FROM, "--days", "1", "--min", "600")
    assert out == "I don't have a free slot of 600 minutes in those days.\n"


def test_week_brief(capsys, ics):
    code, out, _ = run(capsys, "week", str(ics), *FROM)
    assert code == 0
    assert out.startswith("# My week: Mon Mar 16 to Fri Mar 20 (America/Santiago)")
    assert "- Busiest day: Mon Mar 16 (3h15 in meetings)." in out
    assert "- ⚠ clash: Client call overlaps 1:1 with Ana at 14:30" in out
    assert "- ⚠ back to back: 3 meetings from 10:00 to 13:00" in out
    assert "- 11:00–12:00 All hands (1 person, declined)" in out
    assert "- all day: Team offsite" in out
    assert out.rstrip().endswith("Ask me before assuming what a meeting is about.")


def test_week_private_hides_titles(capsys, ics):
    _, out, _ = run(capsys, "week", str(ics), *FROM, "--private")
    assert "Budget" not in out and "Client call" not in out
    assert "- 10:00–11:00 busy (2 people)" in out


def test_week_json(capsys, ics):
    _, out, _ = run(capsys, "week", str(ics), *FROM, "--format", "json")
    data = json.loads(out)
    assert data[1]["clashes"] == [["Client call", "1:1 with Ana"]]
    assert data[0]["meeting_minutes"] == 195


def test_errors(capsys, tmp_path):
    assert main(["free", "missing.ics"]) == 2
    bad = tmp_path / "bad.ics"
    bad.write_text("not a calendar")
    assert main(["free", str(bad)]) == 2
