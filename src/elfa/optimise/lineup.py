"""ILP lineup and trade optimiser (PuLP / CBC).

Decision per player: in squad (x), starter (s), sixth man (m), bench (b), captain (c).
Scoring weights verified on the platform: starters, 6th man, coach x1; bench x0.5; captain x2.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

import pandas as pd
import pulp

POS_QUOTA = {"Guard": 4, "Forward": 4, "Center": 2, "Head Coach": 1}
MAX_SAME_CLUB = 6
BENCH_FACTOR = 0.5
FUTURE_FACTOR = 0.75        # average multiplier of a squad player in future matchdays
CAPTAIN_SD_TILT = 0.4       # prefer high-ceiling captains
# Captain option (2026-12-27 review). Between game nights the captaincy can move to a starter who has not played
# yet, never back to one who has. A captain who plays on an earlier night therefore carries an option: keep him
# if he scored well, otherwise hand the armband to the best later-night starter. Replay MD 8-19 on the frozen
# recommendations: +26.8 points over 12 matchdays, never below the static captain.
MIN_PROMOTABLE_BENCH = 2    # bench players whose first game is after night 1 (swap options)
MIN_FIRST_NIGHT_FIELD = 3   # field players who play on night 1 (information before the swap window)
SOFT_CLUB_CAP = 3           # top-100 managers hold at most 2-3 per club; each player above this costs ...
CLUB_CAP_PENALTY = 3.0      # ... this many expected points in the objective
BENCH_OPTION_WEIGHT = 1.0   # weight of the promotion option (0.5 = my conservative sim; elite promote ~35% of field slots)
BENCH_PRICE_FLOOR = 6.0     # top-100 bench averages 7.4 credits; each credit below this costs ...
BENCH_FLOOR_PENALTY = 0.5   # ... this many expected points. Replay MD 8-13 (frozen projections, actual points):
                            # 1.0 -> 1010.0, 0.0 -> 1009.0, 0.5 -> 1022.9 (never worse than 1.0 on any matchday)
# Trade discipline (decision layer). MD 8-9 review: the agent's trade-ins scored 14 below projection and the
# players it sold 32 above; across the replay grid the predicted trade gain overshot the realised one by ~6
# points per trade (optimiser's curse). Replay (elfa.model.trade_backtest, MD 8-9 only): the availability gate
# was the one consistent gain; hurdle and sd penalty showed no reliable signal yet, so the hurdle is kept
# small and the sd penalty off until more matchdays are scored.
TRADE_HURDLE = 2.0          # expected points a new player must beat the one he replaces by (per trade)
STANDARD_TRADES = 4         # normal per-matchday allowance; some matchdays add extra trades (4 + 7 = 11)
EXTRA_TRADE_HURDLE = 0.0    # hurdle on those extra-trade matchdays (user decision 2026-11-21: no hurdle)
TRADE_SD_PENALTY = 0.0      # extra discount per point of matchday sd for an incoming player (off; see above)
MIN_GAMES_TRADE_IN = 3      # never buy a player with fewer season games (Edwin Jackson: 1 g, 0 pts twice) ...
MIN_GAMES_ROLE = 2          # ... unless he has at least this many games AND an established role:
ROLE_MINUTES = 20.0         # projected minutes >= this (recent starter minutes). MD 14: Kenan Kamenjas, 2 g as a
                            # 30-min starter (19, 25) was blocked by the plain games gate; projected 15.4 at 6.2 cr.
MIN_PROB_PLAY_TRADE_IN = 0.7  # never buy a player the platform rates below this chance to play
# Market term ("ride the market"). The frontier of the MD 11 market buys ~0.95 expected points per credit per
# matchday, and a credit of budget growth is re-spent every remaining round, so it is worth several points
# over the season: 0.95 x sum(0.9^k, k=1..27) ~ 8. Price moves are small (0.03 credits per point over the
# season average), so the term is unproven as a weekly lever: the primary recommendation ignores it (MU_PRICE)
# and a second "market variant" squad is built at MU_PRICE_MARKET, frozen pre-lock and scored by the scorecard
# alongside the recommendation, so the data decides whether to turn it up or off.
MU_PRICE = 0.0              # primary recommendation: expected points per credit of expected price change (0 = points only)
MU_PRICE_MARKET = 8.0       # challenger variant: season-long value of a credit
# Challenger variant (2026-12-27 review). With the price rule refitted on points and price (elfa.model.prices), a
# sequential replay of MD 8-19 scored: recommendation settings 2,096 pts / 126.1 credits; market term at 8 with a
# hurdle of 4: 2,175 pts / 131.0 credits; hurdle 4 alone 2,089 / 124.6; the old (pts - avg) market term 1,919 / 120.9.
# Twelve matchdays cannot separate 2,175 from 2,096, so the challenger runs as the shadow squad on the scorecard
# and is promoted only if it keeps winning.
VARIANT_TRADE_HURDLE = 4.0


def _pos_part(mu: float, sd: float) -> float:
    """E[max(X,0)] for X ~ N(mu, sd)."""
    if sd <= 0:
        return max(mu, 0.0)
    z = mu / sd
    return sd * math.exp(-0.5 * z * z) / math.sqrt(2 * math.pi) + mu * 0.5 * (1 + math.erf(z / math.sqrt(2)))


def bench_value(df: pd.DataFrame) -> dict[str, float]:
    """Expected contribution of each player if he sits on the bench: 50% of his points plus the
    option of being promoted after night 1 in place of a same-position field player who has played.
    The reference field player is the average of the top-3 first-night players at that position."""
    out = {}
    first = df[(df.first_turn == 1) & (df.pos != "Head Coach")]
    ref = {p_: first[first.pos == p_].nlargest(3, "md_pts")[["md_pts", "md_sd"]] for p_ in ("Guard", "Forward", "Center")}
    for r in df.itertuples():
        base = BENCH_FACTOR * r.md_pts
        prem = 0.0
        if r.pos != "Head Coach" and r.first_turn >= 2 and len(ref.get(r.pos, [])):
            prem = BENCH_OPTION_WEIGHT * 0.5 * float(sum(_pos_part(r.md_pts - f.md_pts, f.md_sd) for f in ref[r.pos].itertuples()) / len(ref[r.pos]))
        out[r.platform_id] = base + prem
    return out


_GAMES_RE = re.compile(r"over (\d+) g\b")


def games_played(df: pd.DataFrame) -> dict[str, int]:
    """Season games behind each projection (``n_games``; parsed from ``why`` for older projection files)."""
    if "n_games" in df:
        return {i: int(n) if pd.notna(n) else 0 for i, n in zip(df.platform_id, df.n_games)}
    if "why" not in df:
        return {}   # no sample-size information at all: the games gate does not apply
    out = {}
    for i, w in zip(df.platform_id, df.why):
        m_ = _GAMES_RE.search(str(w))
        out[i] = int(m_.group(1)) if m_ else 0
    return out


def buyable(n_games: int, prob_play: float, min_hat: float, min_games: int = MIN_GAMES_TRADE_IN,
            min_prob: float = MIN_PROB_PLAY_TRADE_IN) -> bool:
    """Availability gate for an incoming player: likely to play, and either enough season games or a small
    sample with an established role (>= MIN_GAMES_ROLE games and >= ROLE_MINUTES projected minutes)."""
    if prob_play < min_prob:
        return False
    if n_games >= min_games:
        return True
    return min_games > 1 and n_games >= MIN_GAMES_ROLE and min_hat >= ROLE_MINUTES


def gate_reason(n_games: int, prob_play: float, min_hat: float) -> str:
    """Why `buyable` said no (for the report)."""
    if prob_play < MIN_PROB_PLAY_TRADE_IN:
        return f"{prob_play:.0%} to play"
    return f"{n_games} game(s), {min_hat:.0f} min projected"


def hurdle_for(max_trades: int) -> float:
    """Trade hurdle for a matchday: TRADE_HURDLE normally, EXTRA_TRADE_HURDLE when the platform grants more
    than STANDARD_TRADES (extra-trade matchdays, e.g. 11 changes)."""
    return EXTRA_TRADE_HURDLE if int(max_trades) > STANDARD_TRADES else TRADE_HURDLE


def trade_in_cost(md_sd: float, hurdle: float, sd_penalty: float) -> float:
    return hurdle + sd_penalty * max(float(md_sd or 0.0), 0.0)


def captain_plan(squad: pd.DataFrame) -> dict | None:
    """Starting captain that maximises expected captain points when the armband can move between nights.

    For a starter i on night t with a best later-night starter F (by expected points):
        value(i) = E[max(score_i, E[F])] = E[F] + E[(score_i - E[F])+]
    and value(i) = E[score_i] when nobody plays later. Returns the pick with the fallback and the score below
    which to move, or None when the squad has no starters. One night only -> the highest expectation, no fallback."""
    st = squad[squad.role == "starter"]
    if st.empty:
        return None
    turn = st.first_turn if "first_turn" in st else pd.Series(1, index=st.index)
    best = None
    for r in st.itertuples():
        t = int(turn.loc[r.Index])
        later = st[(turn > t) & (turn < 99)]
        if t >= 99:
            continue
        if len(later):
            fb = later.sort_values("md_pts", ascending=False).iloc[0]
            value = float(fb.md_pts) + _pos_part(float(r.md_pts) - float(fb.md_pts), float(r.md_sd))
            cand = {"platform_id": r.platform_id, "name": r.name, "turn": t, "value": value, "expected": float(r.md_pts),
                    "fallback_id": fb.platform_id, "fallback": fb["name"], "threshold": round(float(fb.md_pts), 1)}
        else:
            cand = {"platform_id": r.platform_id, "name": r.name, "turn": t, "value": float(r.md_pts), "expected": float(r.md_pts),
                    "fallback_id": None, "fallback": None, "threshold": None}
        if best is None or cand["value"] > best["value"] + 1e-9:
            best = cand
    if best is not None:
        best["value"] = round(best["value"], 2)
        best["option"] = round(best["value"] - max(float(v) for v in st.md_pts), 2)
    return best


@dataclass
class Solution:
    squad: pd.DataFrame
    trades_out: list[str]
    trades_in: list[str]
    captain: str
    coach: str
    expected_md_pts: float
    cost: float
    budget: float
    status: str
    trade_penalty: float = 0.0   # objective discount charged for the incoming players (not in expected_md_pts)
    price_gain: float = 0.0      # expected budget change (credits) over the horizon if this squad is held
    price_value: float = 0.0     # that gain as valued in the objective (mu_price x credits; not in expected_md_pts)
    captain_fallback: str | None = None      # starter to hand the captaincy to after the captain's night ...
    captain_threshold: float | None = None   # ... if the captain scored below this
    captain_option: float = 0.0              # expected points the option adds over the best static captain


def optimise(
    proj: pd.DataFrame,
    budget: float,
    prev_ids: set[str],
    max_trades: int = 4,
    mu_price: float | None = None,
    exp_price_change: dict[str, float] | None = None,
    lock_squad: bool = False,
    keep_ids: set[str] | None = None,
    balance: bool = True,
    future_factor: float | None = None,
    trade_hurdle: float | None = None,
    trade_sd_penalty: float | None = None,
    min_games_in: int | None = None,
    min_prob_play_in: float | None = None,
    premium_price: float | None = None,
    premium_per_pos: int = 0,
    premium_total: int = 0,
) -> Solution:
    """`future_factor` weights the points expected beyond this matchday (default FUTURE_FACTOR; 0 = this
    matchday only). The coach counts as one of the `max_trades` like any player.

    Market: every squad player adds `mu_price x exp_price_change[id]` (expected credits over the horizon, see
    elfa.model.prices) to the objective, so rising players are favoured and falling ones sold; default MU_PRICE.

    Trade discipline: every player not in `prev_ids` costs `trade_hurdle + trade_sd_penalty * md_sd` in the
    objective, and players below `min_games_in` season games or `min_prob_play_in` are not buyable
    (coaches are exempt from the games/availability gate). `keep_ids` overrides the gate.

    Structure (optional): with `premium_price` set, require at least `premium_per_pos` players priced at or above
    it in each of Guard/Forward/Center and/or `premium_total` such players overall (the top-100 study's
    "stars" structure; off by default)."""
    exp_price_change = exp_price_change or {}
    mu_price = MU_PRICE if mu_price is None else float(mu_price)
    ff = FUTURE_FACTOR if future_factor is None else float(future_factor)
    df = proj.copy()
    df = df[df.quotation > 0].reset_index(drop=True)
    ids = list(df.platform_id)
    pos = dict(zip(df.platform_id, df.pos))
    club = dict(zip(df.platform_id, df.team))
    q = dict(zip(df.platform_id, df.quotation))
    md = dict(zip(df.platform_id, df.md_pts))
    sd = dict(zip(df.platform_id, df.md_sd))
    if "first_turn" not in df:
        df["first_turn"] = 1
    hurdle = TRADE_HURDLE if trade_hurdle is None else float(trade_hurdle)
    sd_pen = TRADE_SD_PENALTY if trade_sd_penalty is None else float(trade_sd_penalty)
    min_g = MIN_GAMES_TRADE_IN if min_games_in is None else int(min_games_in)
    min_pp = MIN_PROB_PLAY_TRADE_IN if min_prob_play_in is None else float(min_prob_play_in)
    n_g = games_played(df)
    pplay = dict(zip(df.platform_id, df.prob_play)) if "prob_play" in df else {}
    mhat = dict(zip(df.platform_id, df.min_hat)) if "min_hat" in df else {}
    new_ids = [i for i in ids if i not in prev_ids]
    tcost = {i: trade_in_cost(sd.get(i, 0.0), hurdle, sd_pen) for i in new_ids}
    bval = bench_value(df)
    ft = dict(zip(df.platform_id, df.first_turn))
    fut = {i: max(h - m_, 0.0) for i, h, m_ in zip(df.platform_id, df.horizon_pts, df.md_pts)}
    players = [i for i in ids if pos[i] != "Head Coach"]
    coaches = [i for i in ids if pos[i] == "Head Coach"]

    prob = pulp.LpProblem("elfa", pulp.LpMaximize)
    def _bin(prefix: str, keys: list[str]) -> dict[str, pulp.LpVariable]:
        return {k: pulp.LpVariable(f"{prefix}_{k}", cat="Binary") for k in keys}

    x, s, m, b, c = _bin("x", ids), _bin("s", players), _bin("m", players), _bin("b", players), _bin("c", players)

    clubs = sorted(set(club.values()))
    over = {cl: pulp.LpVariable(f"over_{k}", lowBound=0) for k, cl in enumerate(clubs)}
    prob += (
        pulp.lpSum((s[i] + m[i]) * md[i] + b[i] * bval[i] + c[i] * (md[i] + CAPTAIN_SD_TILT * sd[i]) for i in players)
        + pulp.lpSum(x[i] * md[i] for i in coaches)
        + pulp.lpSum(x[i] * ff * fut[i] for i in ids)
        + mu_price * pulp.lpSum(x[i] * exp_price_change.get(i, 0.0) for i in ids)
        - CLUB_CAP_PENALTY * pulp.lpSum(over[cl] for cl in clubs)
        - BENCH_FLOOR_PENALTY * pulp.lpSum(b[i] * max(BENCH_PRICE_FLOOR - q[i], 0.0) for i in players)
        - pulp.lpSum(x[i] * tcost[i] for i in new_ids)
    )
    for cl in clubs:
        prob += over[cl] >= pulp.lpSum(x[i] for i in ids if club[i] == cl) - SOFT_CLUB_CAP

    for p_, n in POS_QUOTA.items():
        prob += pulp.lpSum(x[i] for i in ids if pos[i] == p_) == n
    for i in players:
        prob += s[i] + m[i] + b[i] == x[i]
        prob += c[i] <= s[i]
    prob += pulp.lpSum(s[i] for i in players) == 5
    prob += pulp.lpSum(m[i] for i in players) == 1
    prob += pulp.lpSum(b[i] for i in players) == 4
    prob += pulp.lpSum(c[i] for i in players) == 1
    # starting five must be a legal formation (2-2-1, 1-2-2, 2-1-2, 1-3-1, 3-1-1): 1-3 of each position
    for p_ in ("Guard", "Forward", "Center"):
        prob += pulp.lpSum(s[i] for i in players if pos[i] == p_) >= 1
        prob += pulp.lpSum(s[i] for i in players if pos[i] == p_) <= 3
    # house rule: never a center as sixth man
    for i in players:
        if pos[i] == "Center":
            prob += m[i] == 0
    # balance across game nights (only meaningful when the matchday has more than one night)
    multi_night = any(v >= 2 for v in ft.values() if v < 99)
    if multi_night and balance:
        prob += pulp.lpSum(b[i] for i in players if 2 <= ft[i] < 99) >= MIN_PROMOTABLE_BENCH
        prob += pulp.lpSum(s[i] + m[i] for i in players if ft[i] == 1) >= MIN_FIRST_NIGHT_FIELD
    for cl in set(club.values()):
        prob += pulp.lpSum(x[i] for i in ids if club[i] == cl) <= MAX_SAME_CLUB
    prob += pulp.lpSum(x[i] * q[i] for i in ids) <= budget
    if premium_price is not None:
        prem = [i for i in players if q[i] >= premium_price]
        if premium_per_pos:
            for p_ in ("Guard", "Forward", "Center"):
                prob += pulp.lpSum(x[i] for i in prem if pos[i] == p_) >= premium_per_pos
        if premium_total:
            prob += pulp.lpSum(x[i] for i in prem) >= premium_total
    # trades: new players <= 4, or 3 if the coach also changes
    new_players = pulp.lpSum(x[i] for i in players if i not in prev_ids)
    new_coach = pulp.lpSum(x[i] for i in coaches if i not in prev_ids)
    if lock_squad:
        for i in ids:
            prob += x[i] == (1 if i in prev_ids else 0)
    else:
        prob += new_players + new_coach <= max_trades
        for i in (keep_ids or set()):
            if i in x:
                prob += x[i] == 1
        # availability gate for incoming players
        for i in new_ids:
            if pos[i] == "Head Coach" or i in (keep_ids or set()):
                continue
            if not buyable(n_g.get(i, min_g), float(pplay.get(i, 1.0)), float(mhat.get(i, 0.0) or 0.0), min_g, min_pp):
                prob += x[i] == 0
    prob.solve(pulp.PULP_CBC_CMD(msg=False, timeLimit=60))
    status = pulp.LpStatus[prob.status]
    if status != "Optimal" and balance:
        return optimise(proj, budget, prev_ids, max_trades, mu_price, exp_price_change, lock_squad, keep_ids, balance=False,
                        future_factor=ff, trade_hurdle=hurdle, trade_sd_penalty=sd_pen, min_games_in=min_g,
                        min_prob_play_in=min_pp, premium_price=premium_price, premium_per_pos=premium_per_pos,
                        premium_total=premium_total)

    chosen = [i for i in ids if x[i].value() and x[i].value() > 0.5]
    role = {}
    for i in players:
        if s[i].value() and s[i].value() > 0.5:
            role[i] = "starter"
        elif m[i].value() and m[i].value() > 0.5:
            role[i] = "sixth"
        elif b[i].value() and b[i].value() > 0.5:
            role[i] = "bench"
    for i in coaches:
        role[i] = "coach"
    cap = next((i for i in players if c[i].value() and c[i].value() > 0.5), None)
    squad = df[df.platform_id.isin(chosen)].copy()
    squad["role"] = squad.platform_id.map(role)
    squad["captain"] = squad.platform_id == cap
    plan = captain_plan(squad)
    if plan is not None:
        cap = plan["platform_id"]
        squad["captain"] = squad.platform_id == cap
    order = {"starter": 0, "sixth": 1, "bench": 2, "coach": 3}
    squad = squad.sort_values(["role", "md_pts"], key=lambda col: col.map(order) if col.name == "role" else -col).reset_index(drop=True)
    mult = squad.role.map({"starter": 1, "sixth": 1, "bench": BENCH_FACTOR, "coach": 1}) + squad.captain.astype(int)
    expected = float((squad.md_pts * mult).sum())
    status = status + ("" if balance else " (night-balance relaxed)")
    names = dict(zip(df.platform_id, df.name))
    return Solution(
        squad=squad,
        trades_out=[names.get(i, i) for i in prev_ids if i not in chosen and i in names],
        trades_in=[names[i] for i in chosen if i not in prev_ids],
        captain=names.get(cap, "?"),
        coach=next((names[i] for i in chosen if pos[i] == "Head Coach"), "?"),
        expected_md_pts=round(expected, 1),
        cost=round(float(squad.quotation.sum()), 1),
        budget=budget,
        status=status,
        trade_penalty=round(sum(tcost[i] for i in chosen if i in tcost), 1),
        price_gain=round(sum(exp_price_change.get(i, 0.0) for i in chosen), 2),
        price_value=round(mu_price * sum(exp_price_change.get(i, 0.0) for i in chosen), 1),
        captain_fallback=plan["fallback"] if plan else None,
        captain_threshold=plan["threshold"] if plan else None,
        captain_option=plan["option"] if plan else 0.0,
    )


def rule_costs(proj: pd.DataFrame, budget: float, prev_ids: set[str], max_trades: int, base: Solution,
               trade_hurdle: float | None = None, exp_price_change: dict[str, float] | None = None) -> list[dict]:
    """What each house rule costs this matchday: re-solve with that one rule off and report the change in
    expected points and the players it swaps. A rule that hides a better squad shows up here every run,
    instead of silently (MD 14: the games gate hid Kamenjas)."""
    import sys

    M = sys.modules[__name__]

    def _solve(**kw):
        return optimise(proj, budget, prev_ids, max_trades, mu_price=0.0, exp_price_change=exp_price_change,
                        trade_hurdle=trade_hurdle if "trade_hurdle" not in kw else kw.pop("trade_hurdle"), **kw)

    def _patched(name, value, **kw):
        old = getattr(M, name)
        setattr(M, name, value)
        try:
            return _solve(**kw)
        finally:
            setattr(M, name, old)

    tests = [
        ("availability gate (games / chance to play)", lambda: _solve(min_games_in=1, min_prob_play_in=0.0)),
        ("trade hurdle", lambda: _solve(trade_hurdle=0.0)),
        ("club cap penalty (>3 per club)", lambda: _patched("CLUB_CAP_PENALTY", 0.0)),
        ("bench price floor penalty", lambda: _patched("BENCH_FLOOR_PENALTY", 0.0)),
        ("night balance", lambda: _solve(balance=False)),
        ("3-matchday horizon (this matchday only)", lambda: _solve(future_factor=0.0)),
    ]
    b_ids = set(base.squad.platform_id)
    names = dict(zip(proj.platform_id, proj.name))
    out = []
    for label, fn in tests:
        try:
            alt = fn()
        except (ValueError, KeyError, RuntimeError, pulp.PulpError) as e:  # a rule check must never break the recommendation
            out.append({"rule": label, "d_pts": None, "out": [], "in": [], "error": str(e)})
            continue
        a_ids = set(alt.squad.platform_id)
        out.append({"rule": label, "d_pts": round(alt.expected_md_pts - base.expected_md_pts, 1),
                    "out": sorted(names.get(i, i) for i in b_ids - a_ids), "in": sorted(names.get(i, i) for i in a_ids - b_ids)})
    return out
