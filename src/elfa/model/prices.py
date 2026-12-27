"""Platform price dynamics: how a player's quotation moves from one matchday to the next.

Fitted on the committed price log (data/prices/md_XX.csv) joined to the per-player platform points
(data/raw/fantaking/fantasy_pts). MD 8→20 (4,100 player-transitions): the move is the round's score against
the player's current price,

    Δprice ≈ 0.09 + 0.0325 × pts − 0.040 × price        R² 0.84

which matches the rulebook ("with the same score, a lower-priced player gains more"). A player gains value
when he scores above roughly 1.24 × price − 2.9. The season average adds nothing once the price is in; the
earlier form, 0.03 × (pts − avg_pts), explained 73% and - because a projection sits close to the season
average - predicted almost no movement (R² 0.007 between expected and realised moves). A DNP counts as 0
points, so an injured premium player who is held loses ~0.6 credits a round.

`expected_price_change` turns our projection into an expected budget move over the optimiser's horizon,
which the ILP values at `mu_price` expected points per credit.
"""
from __future__ import annotations

import glob
import json
from itertools import pairwise
from pathlib import Path

import numpy as np
import pandas as pd

from elfa.config import PRICES, PROCESSED, RAW

DEFAULT_SLOPE = 0.0325      # credits per fantasy point scored (fallback before any fit)
DEFAULT_PRICE_COEF = -0.040 # credits per credit of current price
DEFAULT_INTERCEPT = 0.09
MIN_PAIRS = 200             # refit only with at least this many player-transitions
HORIZON_DECAY = 0.9         # excess shrinks as the season average absorbs each new result (~1/n, n≈10 games)
HORIZON_MDS = 3             # same horizon as the optimiser (this matchday + two more)
MODEL_FP = PROCESSED / "price_model.json"


def _platform_pts() -> dict[tuple[int, int], float]:
    out: dict[tuple[int, int], float] = {}
    for fp in glob.glob(str(RAW / "fantaking" / "fantasy_pts" / "*.json")):
        stem = Path(fp).stem
        try:
            pid, md = stem.split("_md")
            d = json.loads(Path(fp).read_text(encoding="utf-8"))
        except (ValueError, json.JSONDecodeError):
            continue
        v = d.get("fantasy_pts")
        if v is not None:
            out[(int(pid), int(md))] = float(v)
    return out


def price_pairs() -> pd.DataFrame:
    """One row per (player, matchday→next matchday) with the price move and that matchday's excess score."""
    files = sorted(PRICES.glob("md_*.csv"))
    snaps: dict[int, pd.DataFrame] = {}
    for fp in files:
        try:
            md = int(fp.stem.split("_")[1])
        except (IndexError, ValueError):
            continue
        df = pd.read_csv(fp).drop_duplicates("player_id").set_index("player_id")
        df["quotation"] = pd.to_numeric(df.quotation, errors="coerce")
        df["avg_pts"] = pd.to_numeric(df.avg_pts, errors="coerce")
        snaps[md] = df
    pts = _platform_pts()
    rows = []
    mds = sorted(snaps)
    for a, b in pairwise(mds):
        if b != a + 1:
            continue    # a gap in the log would mix several rounds of movement into one pair
        A, B = snaps[a], snaps[b]
        pos_col = "position" in A.columns
        for pid in A.index.intersection(B.index):
            qa, qb = A.at[pid, "quotation"], B.at[pid, "quotation"]
            sc = pts.get((int(pid), a))
            if pd.isna(qa) or pd.isna(qb) or sc is None or (pos_col and A.at[pid, "position"] == "Head Coach"):
                continue
            avg = A.at[pid, "avg_pts"]
            rows.append({"player_id": int(pid), "matchday": a, "price": float(qa), "dprice": round(float(qb - qa), 2),
                         "pts": sc, "avg_pts": float(avg) if pd.notna(avg) else float("nan")})
    df = pd.DataFrame(rows)
    if len(df):
        df["excess"] = df.pts - df.avg_pts
    return df


def _default_model(n: int = 0) -> dict:
    return {"form": "pts_price", "slope": DEFAULT_SLOPE, "price_coef": DEFAULT_PRICE_COEF, "intercept": DEFAULT_INTERCEPT,
            "r2": None, "n": n, "matchdays": [], "fitted": False}


def fit_price_model(write: bool = True) -> dict:
    """Δprice = intercept + slope × pts + price_coef × price, least squares on the price log.
    Falls back to the default coefficients while the log is thin."""
    pairs = price_pairs()
    model = _default_model(len(pairs))
    if len(pairs) >= MIN_PAIRS:
        X = np.c_[np.ones(len(pairs)), pairs.pts.values, pairs.price.values]
        y = pairs.dprice.values
        beta, *_ = np.linalg.lstsq(X, y, rcond=None)
        pred = X @ beta
        ss_res = float(((y - pred) ** 2).sum())
        ss_tot = float(((y - y.mean()) ** 2).sum()) or 1.0
        model.update(intercept=round(float(beta[0]), 4), slope=round(float(beta[1]), 4), price_coef=round(float(beta[2]), 4),
                     r2=round(1 - ss_res / ss_tot, 3), matchdays=sorted(int(m) for m in pairs.matchday.unique()), fitted=True)
    if write:
        MODEL_FP.write_text(json.dumps(model, indent=2), encoding="utf-8")
    return model


def break_even(price: float, model: dict | None = None) -> float:
    """Fantasy points a player must score this round for his price to hold."""
    m = model or load_price_model()
    slope = float(m.get("slope", DEFAULT_SLOPE)) or DEFAULT_SLOPE
    return -(float(m.get("intercept", DEFAULT_INTERCEPT)) + float(m.get("price_coef", DEFAULT_PRICE_COEF)) * float(price)) / slope


def load_price_model() -> dict:
    if MODEL_FP.exists():
        try:
            return json.loads(MODEL_FP.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return fit_price_model(write=True)


def expected_price_change(proj: pd.DataFrame, model: dict | None = None, horizon_mds: int = HORIZON_MDS,
                          decay: float = HORIZON_DECAY) -> dict[str, float]:
    """platform_id -> expected credits gained (or lost) over the horizon if the player is held.

    This matchday's expected move is `intercept + slope × md_pts + price_coef × price` (a player without a
    game moves nothing); later matchdays reuse it shrunk by `decay` each round, since a price that has moved
    toward the player's level moves less the next time. Coaches follow a different, flatter rule and get 0.
    A model saved in the old form (no `price_coef`) is read as the old rule, slope × (md_pts − avg_pts)."""
    m = model or load_price_model()
    slope, icpt = float(m.get("slope", DEFAULT_SLOPE)), float(m.get("intercept", 0.0))
    old_form = "price_coef" not in m
    c_price = float(m.get("price_coef", 0.0))
    mult = sum(decay ** k for k in range(horizon_mds))
    out: dict[str, float] = {}
    avg_col = "avg_pts_platform" if "avg_pts_platform" in proj else None
    for r in proj.itertuples():
        games = getattr(r, "games_md", 1)
        if r.pos == "Head Coach" or not games:
            out[r.platform_id] = 0.0
            continue
        if old_form:
            avg = getattr(r, avg_col) if avg_col else None
            if avg is None or pd.isna(avg):
                out[r.platform_id] = 0.0
                continue
            move = icpt + slope * (float(r.md_pts) - float(avg))
        else:
            move = icpt + slope * float(r.md_pts) + c_price * float(getattr(r, "quotation", 0.0) or 0.0)
        out[r.platform_id] = round(move * mult, 3)
    return out


def summary(model: dict) -> str:
    if "price_coef" not in model:
        return f"price model (old form): Δprice = {model.get('intercept', 0.0):+.3f} + {model.get('slope', 0.03):.4f} × (pts − avg)"
    core = (f"Δprice = {model['intercept']:+.3f} + {model['slope']:.4f} × pts {model['price_coef']:+.4f} × price "
            f"(holds value above {break_even(10.0, model):.1f} pts at 10 cr, {break_even(18.0, model):.1f} at 18 cr)")
    if not model.get("fitted"):
        return f"price model: default {core} (only {model.get('n', 0)} pairs logged)"
    return f"price model: {core} · R² {model['r2']} · n {model['n']} · MD {model['matchdays'][0]}→{model['matchdays'][-1] + 1}"
