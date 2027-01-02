"""Third-party injury reports: parsing, matching and the most-cautious merge."""
import datetime as dt

import pytest

from elfa.ingest import injuries as inj

MARKET = [{"id": 1, "first_name": "Collin", "last_name": "Malcolm", "probability_of_playing": 0.0},
          {"id": 2, "first_name": "Shane", "last_name": "Larkin", "probability_of_playing": 1.0},
          {"id": 3, "first_name": "Isaia", "last_name": "Cordinier", "probability_of_playing": 1.0}]


def test_basketnews_keeps_this_round_and_ignores_coach_decisions():
    page = ("<table><tr><td>P</td><td>Player</td><td>Status</td><td>Round</td><td>Comments</td></tr>"
            "<tr><td>G</td><td>Shane Larkin</td><td>Uncertain</td><td>Round 21</td><td>injury management</td></tr>"
            "<tr><td>C</td><td>Nicola Akele</td><td>Uncertain</td><td>Round 21</td><td>coach's decision</td></tr>"
            "<tr><td>G</td><td>Isaia Cordinier</td><td>Ready</td><td>Round 21</td><td></td></tr></table>")
    assert inj.parse_basketnews(page, 21) == [("Shane Larkin", "uncertain")]
    with pytest.raises(ValueError):
        inj.parse_basketnews(page, 22)


def test_sphere_rejects_old_pages_and_players_due_back():
    page = ('{"dateModified":"2027-01-02T10:00:00+00:00"}<table><tr><th>Player</th><th>Status</th><th>Expected return</th></tr>'
            "<tr><td>Shane Larkin</td><td>Out</td><td>Unconfirmed</td></tr><tr><td>Jordan Loyd</td><td>Out</td><td>Round 21</td></tr></table>")
    now = dt.datetime(2027, 1, 3, tzinfo=dt.UTC)
    assert inj.parse_basketballsphere(page, 21, now) == [("Shane Larkin", "out")]
    with pytest.raises(ValueError):
        inj.parse_basketballsphere(page, 21, now + dt.timedelta(days=30))


def test_official_summary_assigns_names_to_the_following_status():
    page = ("<h4>Efes</h4><p>Isaia Cordinier is available, Collin Malcolm is a game-time decision, and "
            "<a>Shane Larkin</a> is ruled out for the game.</p><ul><li><p>Isaia Cordinier has been out since May.</p></li></ul>")
    names = {inj.norm(f"{m['first_name']} {m['last_name']}"): f"{m['first_name']} {m['last_name']}" for m in MARKET}
    assert inj.parse_official(page, names) == [("Collin Malcolm", "uncertain"), ("Shane Larkin", "out")]


def test_most_cautious_wins_and_never_raises_the_platform_value(tmp_path, monkeypatch):
    df = inj.combine({"a": [("Shane Larkin", "uncertain"), ("C. Malcolm", "uncertain")], "b": [("Shane Larkin", "out")]}, MARKET)
    assert df.set_index("platform_id").prob.to_dict() == {"2": 0.0, "1": 0.6}
    monkeypatch.setattr(inj, "OUTPUT", tmp_path / "injuries.csv")
    df.assign(matchday=21).to_csv(inj.OUTPUT, index=False)
    got = {m["id"]: m["probability_of_playing"] for m in inj.apply(MARKET, 21)}
    assert got == {1: 0.0, 2: 0.0, 3: 1.0}
    assert inj.apply(MARKET, 22) == MARKET
