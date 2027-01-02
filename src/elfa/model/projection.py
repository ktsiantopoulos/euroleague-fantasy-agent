"""Per-player projection for the current matchday and a rolling horizon.

projected game PIR = minutes_hat x rate_hat x home factor x pace factor + DvP matchup term
projected fantasy  = p_play x PIR x (1 + WIN_BONUS x p_win)       (platform scoring)
Coaches: expected margin-bucket points.

All parameters live in `Params` so the backtest can grid-search them.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from elfa.model.teams import Game, coach_ev, margin_mu, win_prob

WIN_BONUS = 0.10
# Players the platform lists at <= 50% to play scored about half of what `prob_play x PIR` projected
# (MD 8-19, 128 player-matchdays: projected 2.9, actual 1.6), so their chance to play is cut again by this factor.
DOUBTFUL_MAX_PROB = 0.5
DOUBTFUL_HAIRCUT = 0.5


def effective_prob_play(prob_play: float) -> float:
    """Chance to play used in the projection: the platform's value, halved again at or below DOUBTFUL_MAX_PROB."""
    return prob_play * DOUBTFUL_HAIRCUT if 0.0 < prob_play <= DOUBTFUL_MAX_PROB else prob_play


@dataclass
class Params:
    w_minutes: tuple[float, float, float] = (0.2, 0.3, 0.5)   # last, mean3, mean5 (grid, R4-7)
    rate_prior_minutes: float = 40.0                           # shrinkage toward league PIR/min
    lam_recent: float = 0.6                                    # weight of last-5 rate vs season rate
    eta_home: float = 0.04
    gamma_dvp: float = 1.0                                     # grid, R4-7
    sd_prior_games: float = 4.0
    horizon_weights: tuple[float, ...] = (1.0, 0.6, 0.3)
    dnp_recent_penalty: float = 0.5                            # multiply minutes if last game was a DNP
    minutes_sample_prior: float = 0.5                          # n/(n+0.5): 1 game -> 0.67, 7 games -> 0.93
    sd_scale: float = 1.0                                      # calibration: multiplies every sd (fit so 80% intervals hold 80%)
    minutes_halflife: float = 0.0                              # > 0: minutes = exponentially weighted mean of all games (half-life in games)
                                                               # instead of w_minutes; DNP penalty and sample prior then do not apply
    pos_prior: bool = False                                    # shrink PIR/min toward the player's position mean, not the league mean
    bias: dict = field(default_factory=dict)                   # "pos|minutes band" -> multiplier on projected points (shrunk, guarded)
    tier_bias: dict = field(default_factory=dict)              # season-start price band (cheap/mid/premium) -> multiplier, all minutes (shrunk, guarded)
    flags: dict = field(default_factory=dict)

    @classmethod
    def load(cls, path: Path | None = None) -> Params:
        """Current tuned parameters (data/processed/params.json), falling back to the defaults."""
        from elfa.config import PROCESSED

        path = path or PROCESSED / "params.json"
        if path.exists():
            d = json.loads(path.read_text(encoding="utf-8"))
            d.pop("adopted_at", None); d.pop("note", None)
            d = {k: (tuple(v) if isinstance(v, list) else v) for k, v in d.items() if k in cls.__dataclass_fields__}
            return cls(**d)
        return cls()

    def save(self, note: str, path: Path | None = None) -> None:
        from elfa.config import PROCESSED

        path = path or PROCESSED / "params.json"
        d = asdict(self); d["note"] = note
        path.write_text(json.dumps(d, indent=1), encoding="utf-8")


MINUTE_BANDS = [(0, 10, "<10"), (10, 15, "10-15"), (15, 20, "15-20"), (20, 30, "20-30"), (30, 99, "30+")]


def availability_flag(is_injured, prob_play: float) -> str | None:
    """Report flag for a player the platform lists as injured or below 100% to play (None when fit)."""
    if prob_play <= 0.0:
        return "OUT (injured)" if is_injured else "OUT (0% to play)"
    if is_injured:
        return f"injured, {prob_play:.0%} to play"
    if prob_play < 1.0:
        return f"doubtful, {prob_play:.0%} to play"
    return None


PRICE_TIERS = [(0, 6.0, "<=6"), (6.0, 9.0, "6-9"), (9.0, 13.0, "9-13"), (13.0, 99, "13+")]


def price_tier(price0) -> str | None:
    """Tier of the platform's season-start price (a pre-season talent prior that results cannot leak into)."""
    try:
        x = float(price0)
    except (TypeError, ValueError):
        return None
    if not np.isfinite(x) or x <= 0:
        return None
    for lo, hi, lab in PRICE_TIERS:
        if lo < x <= hi:
            return lab
    return "13+"


PRICE_BANDS = {"<=6": "cheap", "6-9": "mid", "9-13": "mid", "13+": "premium"}


def price_band(price0) -> str | None:
    """Layer segment: cheap (<=6) / mid / premium (13+) by season-start price. Coarser than the tiers on purpose:
    in rolling one-step-ahead tests (R7-R10) position x tier factors flipped sign between fits and lost every round."""
    tier = price_tier(price0)
    return PRICE_BANDS.get(tier) if tier else None


def tier_factor(p: "Params", pos: str | None, price0) -> float:
    """Learned season-start price-band correction (1.0 when none adopted or the season-start price is unknown).
    `pos` is accepted so a position split can be reintroduced without touching the call sites."""
    band = price_band(price0)
    return float((p.tier_bias or {}).get(band, 1.0)) if band else 1.0


_BASE_PRICES: dict | None = None


def base_prices() -> dict[str, float]:
    """platform_id -> season-start price (data/prices/price_base.csv), cached."""
    global _BASE_PRICES
    if _BASE_PRICES is None:
        from elfa.config import ROOT

        fp = ROOT / "data" / "prices" / "price_base.csv"
        try:
            pb = pd.read_csv(fp, dtype={"player_id": str})
            _BASE_PRICES = dict(zip(pb.player_id, pd.to_numeric(pb.price_base, errors="coerce")))
        except (OSError, ValueError, KeyError):
            _BASE_PRICES = {}
    return _BASE_PRICES


def minutes_band(min_hat: float) -> str:
    for lo, hi, lab in MINUTE_BANDS:
        if lo <= min_hat < hi:
            return lab
    return "30+"


def bias_factor(p: "Params", pos: str | None, min_hat: float) -> float:
    """Learned segment correction (1.0 when no bias has been adopted for that segment)."""
    return float((p.bias or {}).get(f"{pos}|{minutes_band(min_hat)}", 1.0))


def position_rates(pg: pd.DataFrame) -> dict[str, float]:
    """PIR per minute by fantasy position over the played games in `pg` (empty when `pg` carries no positions)."""
    if "fpos" not in pg:
        return {}
    pl = pg[pg.minutes > 0]
    g = pl.groupby("fpos").agg(pir=("pir", "sum"), minutes=("minutes", "sum"))
    return {k: float(r.pir / r.minutes) for k, r in g.iterrows() if r.minutes > 0}


def _player_form(pg: pd.DataFrame, league_rate: float, league_sd: float, p: Params) -> pd.DataFrame:
    """One row per person code with minutes_hat, rate_hat, sd, n_games, last_minutes."""
    rows = []
    pos_rate = position_rates(pg) if p.pos_prior else {}
    has_pos = "fpos" in pg
    for code, g in pg.sort_values("date_utc").groupby("player_code"):
        mins = g.minutes.to_numpy()
        pirs = g.pir.to_numpy()
        n = len(mins)
        last, m3, m5 = mins[-1], mins[-3:].mean(), mins[-5:].mean()
        if p.minutes_halflife > 0:
            w = 0.5 ** (np.arange(n)[::-1] / p.minutes_halflife)
            min_hat = float((w * mins).sum() / w.sum())
        else:
            w1, w3, w5 = p.w_minutes
            min_hat = w1 * last + w3 * m3 + w5 * m5
            if last == 0 and n >= 2:
                min_hat *= p.dnp_recent_penalty
            min_hat *= n / (n + p.minutes_sample_prior)   # small samples: discount toward 0
        prior = pos_rate.get(g.fpos.iloc[-1], league_rate) if (pos_rate and has_pos) else league_rate
        tot_min, tot_pir = mins.sum(), pirs.sum()
        rate_season = (tot_pir + p.rate_prior_minutes * prior) / (tot_min + p.rate_prior_minutes)
        m5s, p5s = mins[-5:].sum(), pirs[-5:].sum()
        rate_recent = (p5s + p.rate_prior_minutes * prior) / (m5s + p.rate_prior_minutes)
        rate_hat = p.lam_recent * rate_recent + (1 - p.lam_recent) * rate_season
        sd = pirs.std(ddof=0) if n > 1 else league_sd
        sd = (n * sd + p.sd_prior_games * league_sd) / (n + p.sd_prior_games)
        rows.append((code, min_hat, rate_hat, sd, n, last, g.team.iloc[-1], float(g.starter.iloc[-1])))
    return pd.DataFrame(rows, columns=["person_code", "min_hat", "rate_hat", "sd", "n_games", "last_min", "team_off", "last_starter"])


def project(
    market: list[dict],
    roster_ids: set[str],
    pg: pd.DataFrame,
    player_map: pd.DataFrame,
    team_map: pd.DataFrame,
    dvp: pd.DataFrame,
    ratings: pd.DataFrame,
    horizon: list[list[Game]],
    odds: dict | None = None,
    p: Params | None = None,
    turns: dict[str, int] | None = None,
) -> pd.DataFrame:
    p = p or Params.load()
    odds = odds or {}
    turns = turns or {}
    played = pg[pg.played]
    league_rate = played.pir.sum() / played.minutes.sum()
    league_sd = played.pir.std()
    pos_minutes = played.groupby(["game_code", "team", "fpos"]).minutes.sum().groupby("fpos").mean().to_dict()
    form = _player_form(pg, league_rate, league_sd, p).set_index("person_code")
    t2o = dict(zip(team_map.platform_abbr, team_map.official_code))
    p2o = dict(zip(player_map.platform_id.astype(str), player_map.person_code))
    dvp_idx = dvp.set_index(["team", "fpos"]).piroe_shrunk.to_dict()
    r = ratings.set_index("team")
    league_pace = r.pace.mean()

    def game_context(team: str, g: Game) -> tuple[float, float, bool, str]:
        home = g.home == team
        opp = g.away if home else g.home
        mu = margin_mu(g.home, g.away, ratings)
        o = odds.get((g.home, g.away))
        if o and o.get("home_spread") is not None:
            mu = -o["home_spread"]
        pw = o["home_win_prob"] if o and o.get("home_win_prob") is not None else win_prob(mu)
        if not home:
            mu, pw = -mu, 1 - pw
        return mu, pw, home, opp

    # turn = game night within the current matchday (1 = first night). The platform's own sub-round
    # number per club is authoritative when present; otherwise the order of distinct game dates.
    nights = sorted({g.date_utc[:10] for g in horizon[0]})
    date_turn = {d: i + 1 for i, d in enumerate(nights)}

    def turn_of_game(g: Game) -> int:
        return turns.get(g.home) or turns.get(g.away) or date_turn.get(g.date_utc[:10], 1)

    rows = []
    for m in market:
        pid = str(m["id"])
        pos = (m.get("position") or {}).get("name")
        team_pl = (m.get("team") or {}).get("abbreviation")
        team = t2o.get(team_pl)
        prob_play = float(m.get("probability_of_playing") if m.get("probability_of_playing") is not None else 1.0)
        if m.get("is_injured") and prob_play >= 1.0:
            prob_play = 0.25
        code = p2o.get(pid)
        price0 = base_prices().get(pid)
        f = form.loc[code] if isinstance(code, str) and code in form.index else None
        flags = []
        if pos != "Head Coach" and (fl := availability_flag(m.get("is_injured"), prob_play)):
            flags.append(fl)
        if m.get("injury_note"):
            flags.append(f"reports - {m['injury_note']}")
        prob_platform = prob_play                    # the flag, the gate and the output keep the platform's value ...
        prob_play = effective_prob_play(prob_play)   # ... the points use the haircut one
        why = []
        games_detail = []
        md_pts, md_var, horizon_pts, games_md = 0.0, 0.0, 0.0, 0
        min_hat = rate_hat = 0.0
        if pos == "Head Coach":
            for h_i, games in enumerate(horizon):
                for g in games:
                    if team not in (g.home, g.away):
                        continue
                    mu, pw, home, opp = game_context(team, g)
                    ev = coach_ev(mu)
                    horizon_pts += p.horizon_weights[h_i] * ev
                    if h_i == 0:
                        md_pts += ev
                        md_var += (12.0 * p.sd_scale) ** 2
                        games_md += 1
                        games_detail.append({"turn": turn_of_game(g), "opp": opp, "home": home, "fp": round(ev, 2), "sd": 12.0, "pw": round(pw, 3)})
                        why.append(f"{'vs' if home else '@'} {opp}: margin {mu:+.0f}, win {pw:.0%} → EV {ev:+.1f}")
            flags.append("coach")
        else:
            if f is None:
                flags.append("no games this season")
            else:
                min_hat, rate_hat = float(f.min_hat), float(f.rate_hat)
                if f.n_games < 3:
                    flags.append(f"only {int(f.n_games)} game(s)")
                if f.last_min == 0:
                    flags.append("DNP last game")
            for h_i, games in enumerate(horizon):
                for g in games:
                    if team not in (g.home, g.away) or f is None:
                        continue
                    mu, pw, home, opp = game_context(team, g)
                    pace_f = ((r.pace.get(team, league_pace) + r.pace.get(opp, league_pace)) / 2) / league_pace
                    pir = min_hat * rate_hat * (1 + p.eta_home if home else 1 - p.eta_home) * pace_f
                    share = min_hat / max(pos_minutes.get(pos, 80.0), 1.0)
                    pir += p.gamma_dvp * share * dvp_idx.get((opp, pos), 0.0)
                    pir *= bias_factor(p, pos, min_hat) * tier_factor(p, pos, price0)
                    fp = prob_play * pir * (1 + WIN_BONUS * pw)
                    horizon_pts += p.horizon_weights[h_i] * fp
                    if h_i == 0:
                        dv = dvp_idx.get((opp, pos), 0.0)
                        f_sd = float(f.sd) * p.sd_scale
                        g_sd = float(np.sqrt((prob_play * f_sd) ** 2 + (pir ** 2) * prob_play * (1 - prob_play)))
                        games_detail.append({"turn": turn_of_game(g), "opp": opp, "home": home, "fp": round(fp, 2), "sd": round(g_sd, 2), "pw": round(pw, 3)})
                        why.append(f"T{turn_of_game(g)} {'vs' if home else '@'} {opp} (DvP {dv:+.1f}, win {pw:.0%}) → {fp:.1f}")
                        md_pts += fp
                        md_var += (prob_play * f_sd) ** 2 + (pir ** 2) * prob_play * (1 - prob_play)
                        games_md += 1
        if games_md == 0 and pos != "Head Coach":
            flags.append("no game this matchday")
        if f is not None and pos != "Head Coach":
            trend = "starter" if f.last_starter else "bench"
            why.insert(0, f"{min_hat:.0f} min proj ({trend}, last {f.last_min:.0f}), {rate_hat:.2f} PIR/min over {int(f.n_games)} g")
        rows.append(
            {
                "platform_id": pid, "name": f"{m.get('first_name','')} {m.get('last_name','')}".strip(),
                "pos": pos, "team": team_pl, "team_off": team, "quotation": float(m["quotation"]),
                "avg_pts_platform": m.get("avg_pts"), "popularity": m.get("popularity"),
                "prob_play": prob_platform, "min_hat": round(min_hat, 1), "rate_hat": round(rate_hat, 3),
                "n_games": int(f.n_games) if f is not None else 0,
                "games_md": games_md, "md_pts": round(md_pts, 2), "md_sd": round(float(np.sqrt(md_var)), 2),
                "md_p90": round(md_pts + 1.2816 * float(np.sqrt(md_var)), 2),
                "horizon_pts": round(horizon_pts, 2),
                "value": round(md_pts / float(m["quotation"]), 3) if float(m["quotation"]) > 0 else 0.0,
                "in_roster": pid in roster_ids, "flags": "; ".join(flags), "why": " · ".join(why),
                "first_turn": min((d["turn"] for d in games_detail), default=99),
                "games_json": json.dumps(games_detail),
            }
        )
    return pd.DataFrame(rows)
