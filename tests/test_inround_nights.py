"""In-round simulation on matchdays with three game nights (e.g. R21: 6, 7 and 8 Jan 2027)."""
import json

import pandas as pd
import pytest

from elfa.model.inround import simulate


def _squad(nights_by_player):
    """10 players (2 G / 2 F / 1 C starters + 6th man G + 4 bench) and a coach; `nights_by_player` gives each
    player's game nights in roster order."""
    pos = ["Guard", "Guard", "Forward", "Forward", "Center", "Guard", "Guard", "Forward", "Center", "Forward"]
    role = ["starter"] * 5 + ["sixth"] + ["bench"] * 4
    rows = []
    for i, (p, r, nights) in enumerate(zip(pos, role, nights_by_player)):
        fp = 20.0 - i
        rows.append({"platform_id": str(i), "name": f"P{i}", "pos": p, "role": r, "captain": i == 0, "md_pts": fp * len(nights),
                     "first_turn": min(nights), "games_json": json.dumps([{"turn": t, "fp": fp, "sd": 8.0} for t in nights])})
    rows.append({"platform_id": "c", "name": "Coach", "pos": "Head Coach", "role": "coach", "captain": False, "md_pts": 8.0,
                 "first_turn": 1, "games_json": json.dumps([{"turn": 1, "fp": 8.0, "sd": 12.0}])})
    return pd.DataFrame(rows)


@pytest.mark.parametrize("nights", [
    [[1], [1], [2], [2], [3], [3], [3], [2], [3], [1]],      # all three nights
    [[1], [1], [3], [3], [3], [1], [3], [3], [3], [1]],      # squad skips night 2 (crashed run 281 with IndexError)
    [[2], [2], [3], [3], [3], [2], [3], [3], [3], [2]],      # squad skips night 1
    [[3]] * 10,                                              # one night only, numbered 3
    [[1, 3], [2], [3], [1], [2], [3], [3], [2], [3], [1]],   # a player with two games in the matchday
])
def test_simulate_handles_three_night_matchdays(nights):
    plan = simulate(_squad(nights), n_sims=200)
    assert plan.managed_pts >= plan.static_pts - 1e-6        # managing between nights never loses on average
    assert plan.static_pts > 0


def test_later_bench_players_are_promoted_when_starters_play_first():
    # starters on night 1, a strong bench guard on night 3: promoting him must add points
    sq = _squad([[1], [1], [1], [1], [1], [1], [3], [3], [3], [3]])
    sq.loc[6, ["md_pts", "games_json"]] = [30.0, json.dumps([{"turn": 3, "fp": 30.0, "sd": 8.0}])]
    plan = simulate(sq, n_sims=300)
    assert plan.gain > 0
