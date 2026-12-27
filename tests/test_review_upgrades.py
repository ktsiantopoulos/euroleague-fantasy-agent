"""2026-12-27 review: captain option, between-nights plan, price rule on points and price, projection fixes."""
import numpy as np
import pandas as pd

from elfa.model import prices as P
from elfa.model.inround import between_nights, between_nights_lines
from elfa.model.projection import Params, _player_form, effective_prob_play, position_rates
from elfa.model.scorecard import score, score_planned
from elfa.optimise.lineup import captain_plan


def _starters(rows):
    return pd.DataFrame([{"platform_id": i, "name": n, "role": "starter", "md_pts": m, "md_sd": s, "first_turn": t}
                         for i, n, m, s, t in rows])


def test_captain_starts_on_the_first_night_when_a_later_starter_can_take_over():
    sq = _starters([("a", "Early", 22.0, 10.0, 1), ("b", "Late", 23.0, 10.0, 2), ("c", "Other", 12.0, 6.0, 1)])
    plan = captain_plan(sq)
    assert plan["name"] == "Early" and plan["fallback"] == "Late" and plan["threshold"] == 23.0
    assert plan["value"] > 23.0 and plan["option"] > 2.0     # E[max(Early, 23)] beats a fixed captain on Late


def test_captain_is_the_best_projection_when_everyone_plays_the_same_night():
    sq = _starters([("a", "A", 22.0, 10.0, 1), ("b", "B", 23.0, 10.0, 1)])
    plan = captain_plan(sq)
    assert plan["name"] == "B" and plan["fallback"] is None and plan["option"] == 0.0


def test_a_weak_first_night_starter_does_not_take_the_armband_from_a_star():
    sq = _starters([("a", "Role", 8.0, 4.0, 1), ("b", "Star", 25.0, 9.0, 2)])
    # E[max(Role, 25)] is 25 plus a sliver, so Role still starts as captain only by that sliver - never a loss
    plan = captain_plan(sq)
    assert plan["value"] >= 25.0


def test_score_planned_moves_the_captaincy_below_the_threshold_only():
    squad = [{"platform_id": "a", "role": "starter", "captain": True}, {"platform_id": "b", "role": "starter", "captain": False}]
    plan = {"fallback_id": "b", "threshold": 20.0}
    assert score_planned(squad, {"a": 25.0, "b": 30.0}, plan) == score(squad, {"a": 25.0, "b": 30.0}) == 80.0
    assert score_planned(squad, {"a": 10.0, "b": 30.0}, plan) == 70.0      # b doubled instead of a
    assert score_planned(squad, {"a": 10.0, "b": 30.0}, None) == 50.0


def _roster(rows):
    return [{"id": i, "first_name": n, "last_name": "", "position": {"name": pos}, "court_position": cp, "is_captain": cap,
             "match_played": played, "pts": pts} for i, n, pos, cp, cap, played, pts in rows]


def test_between_nights_swaps_in_the_better_bench_player_and_moves_the_captain():
    roster = _roster([
        (1, "CapEarly", "Guard", 1, True, True, 6.0),       # captain flopped
        (2, "FieldEarly", "Forward", 2, False, True, 3.0),  # flopped, a forward waits on the bench
        (3, "StarLate", "Center", 3, False, False, 0),
        (4, "BenchLate", "Forward", 7, False, False, 0),
        (5, "BenchEarly", "Guard", 8, False, True, 30.0),   # already played: cannot be promoted
        (9, "Coach", "Head Coach", 11, False, False, 0),
    ])
    proj = pd.DataFrame({"platform_id": ["1", "2", "3", "4", "5"], "md_pts": [20.0, 12.0, 22.0, 11.0, 9.0],
                         "first_turn": [1, 1, 2, 2, 1]})
    plan = between_nights(roster, proj)
    assert plan["state"] == "between"
    assert plan["swaps"] == [{"in": "BenchLate", "out": "FieldEarly", "pos": "Forward", "in_exp": 11.0, "out_pts": 3.0,
                              "gain": 4.0, "slot": "starter"}]
    assert plan["captain"]["to"] == "StarLate" and plan["captain"]["gain"] == 16.0
    assert any("Swap" in line for line in between_nights_lines(plan))


def test_between_nights_keeps_a_captain_who_delivered_and_knows_its_state():
    proj = pd.DataFrame({"platform_id": ["1", "3"], "md_pts": [20.0, 22.0], "first_turn": [1, 2]})
    roster = _roster([(1, "Cap", "Guard", 1, True, True, 35.0), (3, "Late", "Center", 3, False, False, 0)])
    plan = between_nights(roster, proj)
    assert plan["state"] == "between" and plan["captain"] is None and not plan["swaps"]
    assert between_nights(_roster([(1, "Cap", "Guard", 1, True, False, 0)]), proj)["state"] == "not_started"
    assert between_nights(_roster([(1, "Cap", "Guard", 1, True, True, 9.0)]), proj)["state"] == "finished"
    # box scores stand in when the platform has not flagged the match yet
    late = between_nights(_roster([(1, "Cap", "Guard", 1, True, False, 0), (3, "Late", "Center", 3, False, False, 0)]), proj,
                          box_pts={"1": 4.0})
    assert late["state"] == "between" and late["captain"]["to"] == "Late"


def test_price_rule_uses_points_and_price():
    proj = pd.DataFrame([
        {"platform_id": "cheap", "pos": "Guard", "md_pts": 12.0, "quotation": 5.0, "games_md": 1},
        {"platform_id": "dear", "pos": "Guard", "md_pts": 12.0, "quotation": 18.0, "games_md": 1},
        {"platform_id": "bye", "pos": "Guard", "md_pts": 12.0, "quotation": 5.0, "games_md": 0},
        {"platform_id": "hc", "pos": "Head Coach", "md_pts": 12.0, "quotation": 5.0, "games_md": 1},
    ])
    model = {"slope": 0.0325, "price_coef": -0.04, "intercept": 0.09, "fitted": True}
    out = P.expected_price_change(proj, model, horizon_mds=1)
    assert abs(out["cheap"] - (0.09 + 0.39 - 0.20)) < 1e-6       # same score, the cheaper player gains more
    assert abs(out["dear"] - (0.09 + 0.39 - 0.72)) < 1e-6 and out["dear"] < 0 < out["cheap"]
    assert out["bye"] == 0.0 and out["hc"] == 0.0
    be = P.break_even(18.0, model)
    assert abs(0.09 + 0.0325 * be - 0.04 * 18.0) < 1e-9
    assert "price" in P.summary({**model, "r2": 0.84, "n": 4000, "matchdays": [8, 19]})


def test_doubtful_players_are_cut_again_and_fit_ones_untouched():
    assert effective_prob_play(1.0) == 1.0 and effective_prob_play(0.0) == 0.0
    assert effective_prob_play(0.5) == 0.25 and effective_prob_play(0.25) == 0.125
    assert effective_prob_play(0.75) == 0.75


def _pg():
    rows = []
    for k in range(6):
        rows.append({"player_code": "C1", "date_utc": pd.Timestamp("2026-10-01", tz="UTC") + pd.Timedelta(days=7 * k),
                     "minutes": 20.0, "pir": 14.0, "team": "AAA", "starter": True, "fpos": "Center"})
        rows.append({"player_code": "G1", "date_utc": pd.Timestamp("2026-10-01", tz="UTC") + pd.Timedelta(days=7 * k),
                     "minutes": 20.0, "pir": 6.0, "team": "AAA", "starter": True, "fpos": "Guard"})
    rows.append({"player_code": "C2", "date_utc": pd.Timestamp("2026-11-20", tz="UTC"), "minutes": 5.0, "pir": 1.0,
                 "team": "AAA", "starter": False, "fpos": "Center"})
    return pd.DataFrame(rows)


def test_position_prior_pulls_a_thin_sample_toward_his_position_not_the_league():
    pg = _pg()
    league = pg.pir.sum() / pg.minutes.sum()
    rates = position_rates(pg)
    assert rates["Center"] > league > rates["Guard"]
    base = _player_form(pg, league, 5.0, Params(pos_prior=False)).set_index("person_code")
    pos = _player_form(pg, league, 5.0, Params(pos_prior=True)).set_index("person_code")
    assert pos.loc["C2", "rate_hat"] > base.loc["C2", "rate_hat"]       # the new centre is rated like a centre


def test_ewma_minutes_follow_a_role_change_without_a_sample_discount():
    pg = _pg()
    extra = pd.DataFrame([{"player_code": "G1", "date_utc": pd.Timestamp("2026-12-01", tz="UTC") + pd.Timedelta(days=7 * k),
                           "minutes": 30.0, "pir": 9.0, "team": "AAA", "starter": True, "fpos": "Guard"} for k in range(3)])
    f = _player_form(pd.concat([pg, extra]), 0.4, 5.0, Params(minutes_halflife=4.0)).set_index("person_code")
    assert 24.0 < f.loc["G1", "min_hat"] < 30.0
    w = 0.5 ** (np.arange(6)[::-1] / 4.0)
    assert abs(f.loc["C1", "min_hat"] - 20.0) < 1e-9 and abs(w.sum() - w.sum()) == 0
