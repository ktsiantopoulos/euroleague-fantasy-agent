"""Orchestrates projection + optimisation and renders the matchday recommendation."""
from __future__ import annotations

import dataclasses
import datetime as dt
import json
import time
from pathlib import Path

import pandas as pd

from elfa.config import PROCESSED, RAW, ROOT
from elfa.features.dvp import attach_positions, compute_dvp, dvp_summary
from elfa.features.mapping import load_latest_market
from elfa.features.matchdays import matchday_turns
from elfa.features.trade_windows import (
    EXTRA_TRADE_HORIZON,
    EXTRA_TRADE_HORIZON_WEIGHTS,
    FULL_HORIZON,
    horizon_length,
    next_window,
)
from elfa.ingest.odds import fetch_odds, odds_dir
from elfa.model.baseline import changes_between, trade_baseline
from elfa.model.inround import simulate
from elfa.model.optimise_bridge import run_optimiser
from elfa.model.prices import HORIZON_DECAY, expected_price_change, fit_price_model
from elfa.model.prices import summary as price_model_summary
from elfa.model.projection import Params, project
from elfa.model.teams import (
    load_schedule,
    matchday_games,
    team_ratings,
    turns_from_market,
    upcoming_rounds,
)
from elfa.optimise import lineup as L

ELITE_TILT = 0.04   # 4% at 100% top-100 ownership


def _fmt_squad(sq: pd.DataFrame) -> str:
    cols = ["slot", "name", "pos", "team", "quotation", "dprice", "nights", "md_pts", "md_p90", "elite_own", "why"]
    sq = sq.copy()
    if "dprice" not in sq:
        sq["dprice"] = 0.0
    sq["dprice"] = sq.dprice.map(lambda v: f"{v:+.1f}" if pd.notna(v) and abs(v) >= 0.05 else "0.0")
    slot_names = {"starter": "Starter", "sixth": "6th man", "bench": "Bench (50%)", "coach": "Coach"}
    sq["slot"] = sq.role.map(slot_names)
    sq["nights"] = sq.games_json.map(lambda j: "/".join(f"T{g['turn']}" for g in json.loads(j)) if isinstance(j, str) else "")
    sq["name"] = sq.apply(lambda r: f"**{r['name']}** (C)" if r.captain else r["name"], axis=1)
    sq["why"] = sq.apply(lambda r: (r["why"] + (f" · ⚠ {r['flags']}" if r["flags"] and r["flags"] != "coach" else "")), axis=1)
    if "elite_own" not in sq:
        sq["elite_own"] = 0
    sq = sq[cols].rename(columns={"quotation": "price", "dprice": "Δprice", "md_pts": "exp pts", "md_p90": "p90", "elite_own": "top100 own%", "why": "justification"})
    head = "| " + " | ".join(sq.columns) + " |\n|" + "---|" * len(sq.columns)
    body = "\n".join("| " + " | ".join(str(v) for v in row) + " |" for row in sq.itertuples(index=False))
    return head + "\n" + body


def _flags_section(proj: pd.DataFrame) -> str:
    fl = proj["flags"].astype(str).str.strip()
    f = proj[proj.in_roster & fl.ne("") & fl.ne("coach")]
    return "\n".join(f"- {r.name}: {r.flags}" for r in f.itertuples()) if len(f) else "- none"



def variant_diff(best, variant) -> dict:
    """How the market variant differs from the recommendation: paired swaps (same position where possible)."""
    b = {str(r.platform_id): r for r in best.squad.itertuples()}
    v = {str(r.platform_id): r for r in variant.squad.itertuples()}
    out_ = [b[i] for i in b if i not in v]
    in_ = [v[i] for i in v if i not in b]
    swaps = []
    for o in sorted(out_, key=lambda r: (r.pos, -r.md_pts)):
        j = next((k for k, r in enumerate(in_) if r.pos == o.pos), None)
        if j is None and in_:
            j = 0
        if j is None:
            swaps.append({"out": o.name, "in": None, "pos": o.pos})
            continue
        r = in_.pop(j)
        swaps.append({"out": o.name, "in": r.name, "pos": o.pos,
                      "d_pts": round(float(r.md_pts) - float(o.md_pts), 1),
                      "d_price": round(float(getattr(r, "dprice", 0.0) or 0.0) - float(getattr(o, "dprice", 0.0) or 0.0), 2)})
    for r in in_:
        swaps.append({"out": None, "in": r.name, "pos": r.pos})
    cap = best.captain != variant.captain
    differs = bool(swaps) or cap
    d_pts = round(variant.expected_md_pts - best.expected_md_pts, 1)
    d_cr = round(variant.price_gain - best.price_gain, 2)
    parts = [f"{s_['out']} → {s_['in']}" for s_ in swaps if s_["out"] and s_["in"]]
    if cap:
        parts.append(f"captain {best.captain} → {variant.captain}")
    summary = (", ".join(parts) + f" for {d_pts:+.1f} pts and {d_cr:+.1f} credits") if differs else "same squad"
    return {"differs": differs, "swaps": swaps, "d_pts": d_pts, "d_price": d_cr, "summary": summary}


def blocked_by_gate(proj: pd.DataFrame, min_pts: float = 8.0) -> pd.DataFrame:
    """Players with a game this matchday that the gate excludes, best projections first: the places where a
    rule, not the model, decided. Shown in the report so a strong small-sample pick is never hidden silently."""
    from elfa.optimise.lineup import buyable, games_played

    n_g = games_played(proj)
    rows = []
    for r in proj.itertuples():
        if r.pos == "Head Coach" or getattr(r, "in_roster", False) or not getattr(r, "games_md", 1):
            continue
        pp = float(getattr(r, "prob_play", 1.0) or 0.0)
        mh = float(getattr(r, "min_hat", 0.0) or 0.0)
        n = n_g.get(r.platform_id, L.MIN_GAMES_TRADE_IN)
        model_pts = float(getattr(r, "md_pts_model", r.md_pts) or 0.0)
        if not buyable(n, pp, mh) and (pp >= L.MIN_PROB_PLAY_TRADE_IN and model_pts >= min_pts):
            rows.append({"name": r.name, "pos": r.pos, "team": r.team, "quotation": r.quotation, "md_pts": r.md_pts,
                         "reason": L.gate_reason(n, pp, mh)})
    return pd.DataFrame(rows).sort_values("md_pts", ascending=False) if rows else pd.DataFrame()


def _blocked_lines(proj: pd.DataFrame, best) -> list[str]:
    b = blocked_by_gate(proj)
    if b.empty:
        return ["- none with a projection of 8+ points (injured / doubtful players are excluded and listed under Flags)"]
    return [f"- {r.name} ({r.pos[0]}, {r.team}, {r.quotation} cr): {r.md_pts} pts projected — {r.reason}" for r in b.head(8).itertuples()]


def _fmt_variant(best, variant, vdiff: dict, mu_mkt: float, horizon_txt: str = "3 matchdays") -> str:
    rows = [
        "| | Recommendation (μ = 0) | Market variant |",
        "|---|---|---|",
        f"| Expected pts | {best.expected_md_pts} | {variant.expected_md_pts} ({vdiff['d_pts']:+.1f}) |",
        f"| Expected Δbudget, {horizon_txt} | {best.price_gain:+.1f} | {variant.price_gain:+.1f} ({vdiff['d_price']:+.1f}) |",
        f"| Trades used | {len(best.trades_in)} | {len(variant.trades_in)} |",
        f"| Captain / coach | {best.captain} / {best.coach} | {variant.captain} / {variant.coach} |",
    ]
    if not vdiff["differs"]:
        rows.append("| Changes | — | identical squad |")
        return "\n".join(rows)
    ch = "; ".join(f"{s_['out']} → {s_['in']} ({s_['d_pts']:+.1f} pts, {s_['d_price']:+.1f} cr)" for s_ in vdiff["swaps"] if s_["out"] and s_["in"])
    rows.append(f"| Changes | — | {ch or vdiff['summary']} |")
    rows += ["", "_Both squads are frozen before the lock and scored after the round (scorecard: 'market variant' column); "
             "once the variant has beaten the recommendation over several matchdays, raise MU_PRICE._"]
    return "\n".join(rows)


def _stale_warning(md_number: int, first: list, cfg: dict) -> list[str]:
    """Banner lines when the matchday was rolled over from the schedule, or when its own round is already
    played and the fixtures fell back to the next round (a stale platform pull - do not act on it)."""
    out = []
    ro = cfg.get("rollover")
    if isinstance(ro, dict):
        out.append(f"> ℹ️ Platform still reported MD {ro['platform_current']} (finished); this report uses MD {ro['used']} "
                   f"with the deadline taken from the schedule ({ro['deadline_utc'][:16].replace('T', ' ')} UTC).")
    rounds = sorted({g.round for g in first})
    if rounds and rounds != [md_number]:
        out.append(f"> ⚠️ **Stale pull:** MD {md_number} is fully played, so the fixtures below are R{', R'.join(map(str, rounds))} "
                   f"but the squad, trades and deadline are still MD {md_number}'s. Re-run once the platform rolls over before acting.")
    try:
        h = json.loads((PROCESSED / "model_health.json").read_text(encoding="utf-8"))
        if h.get("drift"):
            out.append("> ⚠️ **Model drift:** " + "; ".join(h.get("reasons", [])) + " — weigh this recommendation with extra judgement.")
    except (OSError, ValueError):
        pass
    return out

def recommend(horizon_rounds: tuple[int, int, int] | None = None, mu_price: float | None = None, params: Params | None = None,
              keep: list[str] | None = None) -> Path:
    md_number, market, cfg = load_latest_market()
    md_dir = RAW / "fantaking" / f"md_{md_number:02d}"
    roster = json.loads((md_dir / "roster.json").read_text(encoding="utf-8"))
    tmd = json.loads((md_dir / "team_matchday.json").read_text(encoding="utf-8"))
    roster_ids = {str(p["id"]) for p in roster["players"]}          # pending squad (what the platform shows now)
    budget = float(tmd["credits"])
    market_ids = {str(p["id"]) for p in market}
    base = trade_baseline(md_dir, tmd, cfg, market_ids)              # locked squad + full allowance while the window is open
    trades_left = base.trades_left
    print(f"  baseline: {base.label} ({len(base.ids)} ids), trades left {trades_left} - {base.note}")

    pg = pd.read_parquet(PROCESSED / "player_games.parquet")
    season = pg.season.max()
    pg = pg[pg.season == season]
    team_map = pd.read_csv(PROCESSED / "team_map.csv")
    player_map = pd.read_csv(PROCESSED / "player_map.csv", dtype={"platform_id": str, "person_code": str})
    schedule = load_schedule(season)

    pg = attach_positions(pg, player_map, market)
    dvp, _split = compute_dvp(pg)
    ratings = team_ratings(pg, schedule)

    # One fantasy matchday == one EuroLeague round. The platform's `num_rounds` is the number of game
    # nights (turns) inside the matchday — never use it to span several EuroLeague rounds.
    first = matchday_games(schedule, md_number)
    start_next = (first[-1].round + 1) if first else None
    # extra-trade matchday (e.g. 11 changes): only 4 per round afterwards, so plan further ahead with a flatter
    # discount - the premium core bought now has to last until the next unlimited window
    extra = L.is_extra_trade(base.max_trades)
    full = EXTRA_TRADE_HORIZON if extra else FULL_HORIZON
    params = params or Params.load()
    if extra:
        params = dataclasses.replace(params, horizon_weights=EXTRA_TRADE_HORIZON_WEIGHTS)
    bench_floor = L.bench_floor_for(base.max_trades)
    # stop the horizon at the next unlimited-trade window: later value can be bought for free there
    cur_round = first[-1].round if first else md_number
    n_horizon = horizon_length(cur_round, full=full)
    window = next_window(cur_round, full=full)
    later = [upcoming_rounds(schedule, 1, start_next + k) if start_next else [] for k in range(full - 1)]
    horizon = ([first] + later)[:n_horizon]
    if len(horizon) > len(params.horizon_weights):
        raise ValueError(f"horizon of {len(horizon)} matchdays but only {len(params.horizon_weights)} horizon weights")
    horizon_txt = f"{n_horizon} matchday{'s' if n_horizon != 1 else ''}"
    if extra:
        print(f"  extra-trade matchday ({base.max_trades} changes): horizon {horizon_txt}, weights "
              f"{params.horizon_weights[:n_horizon]}, bench floor penalty {bench_floor}")
    if n_horizon < min(full, FULL_HORIZON):
        print(f"  unlimited trade window after R{window[0]} ({window[1]}): horizon cut to {horizon_txt}")
    turns = turns_from_market(market, team_map)
    n_turns = int(cfg["current_matchday"].get("num_rounds") or 0)
    if n_turns and turns and max(turns.values()) != n_turns:
        print(f"  ! platform says {n_turns} game night(s) but the market's round numbers go up to {max(turns.values())}")

    odds = fetch_odds(schedule, odds_dir())
    proj = project(market, roster_ids, pg, player_map, team_map, dvp, ratings, horizon, odds, params, turns=turns)
    own_fp = PROCESSED / "top_ownership.csv"
    if own_fp.exists():
        own = pd.read_csv(own_fp)
        proj["elite_own"] = proj.name.map(dict(zip(own.player, own.own_pct))).fillna(0).astype(int)
    else:
        proj["elite_own"] = 0
    # consensus prior from managers who demonstrably beat the market: up to +ELITE_TILT at 100% ownership
    proj["md_pts_model"] = proj.md_pts
    tilt = 1 + ELITE_TILT * proj.elite_own / 100.0
    proj["md_pts"] = (proj.md_pts * tilt).round(2)
    proj["horizon_pts"] = (proj.horizon_pts * tilt).round(2)
    proj["md_p90"] = (proj.md_p90 * tilt).round(2)
    # market: expected price move over the horizon from (projection - season average), refit on the price log each run
    price_model = fit_price_model()
    epc = expected_price_change(proj, price_model, horizon_mds=n_horizon)
    proj["dprice"] = proj.platform_id.map(epc).fillna(0.0)
    mu = L.MU_PRICE if mu_price is None else float(mu_price)
    print(f"  {price_model_summary(price_model)} · μ = {mu:.1f} pts/credit")
    proj.to_csv(PROCESSED / f"projection_md{md_number:02d}.csv", index=False)

    # hold = the squad the optimiser trades away from (locked squad while the window is open), best lineup, no trades
    hold = run_optimiser(proj, budget, base.ids, trades_left, mu, lock_squad=True, exp_price_change=epc,
                         bench_floor_penalty=bench_floor)
    # pending = what is selected on the platform right now (differs from hold only while trades are pending)
    pending = (run_optimiser(proj, budget, roster_ids, 0, mu, lock_squad=True, exp_price_change=epc,
                             bench_floor_penalty=bench_floor) if roster_ids != base.ids else hold)
    keep_ids = set()
    for k in keep or []:
        hit = proj[proj.name.str.lower().str.contains(k.lower())]
        keep_ids |= set(hit.platform_id)
    hurdle = L.hurdle_for(base.max_trades)
    best = run_optimiser(proj, budget, base.ids, trades_left, mu, lock_squad=False, keep_ids=keep_ids, exp_price_change=epc,
                         trade_hurdle=hurdle, bench_floor_penalty=bench_floor)
    # market variant: same rules, the market term at its season-long value; shown as a diff and scored alongside
    mu_mkt = L.MU_PRICE_MARKET
    variant = run_optimiser(proj, budget, base.ids, trades_left, mu_mkt, lock_squad=False, keep_ids=keep_ids, exp_price_change=epc,
                            trade_hurdle=hurdle, bench_floor_penalty=bench_floor)
    vdiff = variant_diff(best, variant)
    rcosts = (L.rule_costs(proj, budget, base.ids, trades_left, best, trade_hurdle=hurdle, exp_price_change=epc,
                           bench_floor_penalty=bench_floor, horizon_mds=n_horizon) if base.open else [])
    # what to change on the platform to get from the pending squad to the recommended one
    best_ids = set(best.squad.platform_id)
    undo_ids, add_ids = changes_between(roster_ids, best_ids)
    names = dict(zip(proj.platform_id, proj.name))
    to_undo = [names.get(i, i) for i in sorted(undo_ids)]
    to_add = [names.get(i, i) for i in sorted(add_ids)]

    rounds_txt = ", ".join(sorted({f"R{g.round}" for g in first}))
    deadline = (cfg.get("current_round") or {}).get("started_at", "")[:16].replace("T", " ") + " UTC" if cfg.get("current_round") else "unknown"
    # night dates in turn order: T1 = earliest date of the games the platform puts in sub-round 1, etc.
    by_turn: dict[int, str] = {}
    for g in first:
        t = turns.get(g.home) or turns.get(g.away)
        if t:
            by_turn[t] = min(by_turn.get(t, g.date_utc[:10]), g.date_utc[:10])
    nights = [by_turn[t] for t in sorted(by_turn)] if by_turn else sorted({g.date_utc[:10] for g in first})
    _rounds_tbl, nights_tbl = matchday_turns(md_number)
    if nights_tbl and nights_tbl != nights:
        print(f"  ! matchdays.csv nights {nights_tbl} differ from the market's {nights} - using the market")
    nights_txt = ", ".join(f"T{i + 1}={d[5:]}" for i, d in enumerate(nights))
    plan_best = simulate(best.squad)
    plan_hold = simulate(hold.squad)
    lines = [
        f"# Recommendation — matchday {md_number} ({rounds_txt})",
        "",
        f"**Deadline: {deadline}** (first tip-off of the matchday; trades close then).",
        "",
        (f"Generated {time.strftime('%Y-%m-%d %H:%M UTC', time.gmtime())} · team **{tmd['name']}** · budget {budget} · "
         f"trades {trades_left} vs the {base.label} ({base.pending_trades} pending on the platform) · "
         f"odds {'ON (' + str(len(odds)) + ' games)' if odds else 'OFF (model margins)'}"),
        f"_{base.note}_",
    ] + _stale_warning(md_number, first, cfg) + [
        "",
        "## Decision",
    ] + ([(f"- **Unlimited trade window after R{window[0]} ({window[1]}):** planning horizon cut to {horizon_txt} — "
           "future-round value is free to pick up in the window, so only this round's points count.")]
         if n_horizon < min(full, FULL_HORIZON) else []) + [
        f"- Game nights: {nights_txt}. Bench players with later nights are swap options; captain can move to a not-yet-played starter.",
        f"- {base.label.capitalize()}, best lineup: **{hold.expected_md_pts} pts** expected; in-round swaps add {plan_hold.gain:+.1f} (simulated).",
    ] + ([f"- Pending squad (your {base.pending_trades} current trade(s)), best lineup: **{pending.expected_md_pts} pts** expected "
          f"({pending.expected_md_pts - hold.expected_md_pts:+.1f} vs the locked squad)."] if pending is not hold else []) + ([f"- **Extra-trade matchday:** {base.max_trades} changes allowed (normally {L.STANDARD_TRADES}); trade hurdle off; "
          f"bench price floor off; planning horizon {horizon_txt}"
          + (f" (to the window after R{window[0]})" if window else "")
          + f", future weights {', '.join(f'{w:g}' for w in params.horizon_weights[:n_horizon])} - "
          "only 4 changes per round afterwards, so the core bought now has to last."]
         if base.max_trades > L.STANDARD_TRADES else []) + [
        f"- Recommended with ≤{trades_left} trade(s): **{best.expected_md_pts} pts** expected (+{round(best.expected_md_pts - hold.expected_md_pts, 1)} vs {base.label}"
        + (f", {best.expected_md_pts - pending.expected_md_pts:+.1f} vs pending" if pending is not hold else "")
        + f"); in-round swaps add {plan_best.gain:+.1f} (simulated); cost {best.cost}/{budget}.",
        f"- Trades vs the {base.label}: OUT {', '.join(best.trades_out) or '—'} → IN {', '.join(best.trades_in) or '—'}",
    ] + ([f"- **To do on the platform** (from what you have selected now): remove {', '.join(to_undo) or '—'} → add {', '.join(to_add) or '—'}"
          if (to_undo or to_add) else "- **Nothing to change on the platform** — your pending squad is already the recommendation."]
         if base.open else []) + [
        f"- Captain **{best.captain}**, coach **{best.coach}**." + (f" Kept by request: {', '.join(keep)}." if keep else ""),
        f"- Market: recommended squad expected to move **{best.price_gain:+.1f} credits** over the next {horizon_txt} "
        f"(locked squad {hold.price_gain:+.1f}" + (f"; μ = {mu:.1f} pts/credit in the objective, {best.price_value:+.1f} pts" if mu else "; not in the objective") + "). "
        + (f"Market variant (μ = {mu_mkt:.0f}): {vdiff['summary']} — see below." if vdiff["differs"] else f"The market variant (μ = {mu_mkt:.0f}) picks the same squad."),
        "",
        "## Recommended squad (with trades)",
        _fmt_squad(best.squad),
        "",
        "### In-round plan (from 3,000 simulations)",
        "- " + ("\n- ".join(plan_best.notes) if plan_best.notes else "no frequent swaps — the lineup is mostly set-and-forget"),
        "- Rule of thumb after each night: promote a not-yet-played bench player over a field player of the same position whose realised score is below the bench player's expectation; move the captaincy to the not-yet-played starter with the highest expectation if it beats the captain's realised total.",
        "",
        f"## Market variant (μ = {mu_mkt:.0f} pts/credit) vs the recommendation",
        _fmt_variant(best, variant, vdiff, mu_mkt, horizon_txt),
        "",
        f"## {base.label.capitalize()}, best lineup (no trades)",
        _fmt_squad(hold.squad),
    ] + (["", f"## Pending squad on the platform ({base.pending_trades} trade(s) made, reversible), best lineup",
          _fmt_squad(pending.squad)] if pending is not hold else []) + [
        "",
        "## Defence vs position (this season, shrunk to league mean; +PIR = concedes more)",
        "```",
        dvp_summary(dvp),
        "```",
        "",
        "## Top value outside the squad (exp pts per credit, players with a game this matchday)",
    ]
    cand = proj[(~proj.in_roster) & (proj.games_md > 0) & (proj.pos != "Head Coach")].sort_values("value", ascending=False)
    for pos_ in ("Guard", "Forward", "Center"):
        top = cand[cand.pos == pos_].head(5)
        lines.append(f"- {pos_}: " + "; ".join(f"{r.name} {r.team} {r.quotation} → {r.md_pts} (top100 {r.elite_own}%{', ' + r.flags if r.flags else ''})" for r in top.itertuples()))
    lines += ["", "## Blocked by the availability gate (not buyable this matchday)"] + _blocked_lines(proj, best)
    lines += ["", "## What each rule costs this matchday (re-solved with that rule off)",
              "_Positive = switching the rule off would add expected points this matchday. Anything above ~2 pts is worth a look._",
              "| rule | Δ exp pts | would swap out | would bring in |", "|---|---|---|---|"]
    for rc in rcosts:
        if rc.get("error"):
            lines.append(f"| {rc['rule']} | — | error: {rc['error'][:60]} | |")
        else:
            lines.append(f"| {rc['rule']} | {rc['d_pts']:+.1f} | {', '.join(rc['out']) or '—'} | {', '.join(rc['in']) or '—'} |")
    lines += [
        "",
        "## Flags",
        _flags_section(proj),
        "",
        "## Assumptions still to confirm",
        "- Coach: win by 21+ set to +25 (user-provided; not yet observed in API data).",
        "- Starting five constrained to 1–3 players per position (covers the platform's formations).",
        (f"- Market term: {price_model_summary(price_model)}; a player's expected move over the horizon is that slope × (projection − season average), "
         f"decayed ×{HORIZON_DECAY} per matchday, valued at μ = {mu:.1f} expected points per credit (frontier ≈ 0.95 pts/credit/matchday, re-spent every remaining round). "
         "Δprice column = expected credits over the horizon."),
        "- Elite-consensus tilt: expected points scaled by up to +4% at 100% top-100 ownership (raw model value kept as md_pts_model).",
        f"- Soft rules from the top-100 study: {L.CLUB_CAP_PENALTY:.0f} points penalty per player above {L.SOFT_CLUB_CAP} from one club; {L.BENCH_FLOOR_PENALTY} point per credit for bench players under {L.BENCH_PRICE_FLOOR:.1f}"
        + (" (off on this extra-trade matchday)." if extra else "."),
        f"- Trade discipline: each incoming player must clear {hurdle:.1f} pts + {L.TRADE_SD_PENALTY:.2f}×sd"
        + (f" (extra-trade matchday: {base.max_trades} changes, hurdle off; normally {L.TRADE_HURDLE:.1f})" if base.max_trades > L.STANDARD_TRADES else "")
        + "; "
        f"no trade-ins with < {L.MIN_GAMES_TRADE_IN} season games (unless ≥ {L.MIN_GAMES_ROLE} games and ≥ {L.ROLE_MINUTES:.0f} projected minutes) "
        f"or < {L.MIN_PROB_PLAY_TRADE_IN:.0%} to play "
        f"(objective discount on this squad: {best.trade_penalty:.1f}; not deducted from the expected points).",
        f"- Optimiser status: {best.status} / {hold.status}.",
    ]
    out = ROOT / "reports" / f"recommendation_md{md_number:02d}.md"
    out.parent.mkdir(exist_ok=True)
    out.write_text("\n".join(lines), encoding="utf-8")
    (ROOT / "reports" / "recommendation_latest.md").write_text("\n".join(lines), encoding="utf-8")

    # structured copy for the dashboard
    def _records(sq: pd.DataFrame) -> list[dict]:
        cols = ["role", "name", "pos", "team", "quotation", "dprice", "md_pts", "md_p90", "md_sd", "elite_own", "why", "flags", "captain", "first_turn", "games_json"]
        return [{k: (None if pd.isna(v) else (v.item() if hasattr(v, "item") else v)) for k, v in r.items()} for r in sq[[c for c in cols if c in sq]].to_dict("records")]

    def _pl(names: list[str]) -> list[dict]:
        rows = []
        for n in names:
            hit = proj[proj.name == n]
            if len(hit):
                r = hit.iloc[0]
                rows.append({"name": n, "pos": r.pos, "team": r.team, "price": float(r.quotation), "md_pts": float(r.md_pts)})
            else:
                rows.append({"name": n})
        return rows

    top_value = {}
    for pos_ in ("Guard", "Forward", "Center"):
        top_value[pos_] = [{"name": r.name, "team": r.team, "price": r.quotation, "md_pts": r.md_pts, "elite_own": int(r.elite_own), "flags": r.flags or ""}
                           for r in cand[cand.pos == pos_].head(5).itertuples()]
    payload = {
        "matchday": md_number, "rounds": sorted({g.round for g in first}), "deadline_utc": (cfg.get("current_round") or {}).get("started_at"),
        "nights": nights, "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "team": tmd["name"], "budget": budget,
        "trades_left": trades_left, "odds_games": len(odds), "kept": keep or [],
        "market": {"mu_price": mu, "model": price_model, "best_price_gain": best.price_gain, "hold_price_gain": hold.price_gain,
                   "best_price_value": best.price_value},
        "baseline": {"label": base.label, "open": base.open, "note": base.note, "max_trades": base.max_trades,
                     "pending_trades": base.pending_trades, "locked_known": bool(base.locked_ids)},
        "pending": {"expected": pending.expected_md_pts, "cost": pending.cost, "status": pending.status, "captain": pending.captain,
                    "coach": pending.coach, "squad": _records(pending.squad), "differs": pending is not hold},
        "changes_vs_pending": {"remove": _pl(to_undo), "add": _pl(to_add)},
        "hold": {"expected": hold.expected_md_pts, "inround_gain": round(plan_hold.gain, 1), "cost": hold.cost, "status": hold.status, "captain": hold.captain, "coach": hold.coach, "squad": _records(hold.squad)},
        "best": {"expected": best.expected_md_pts, "inround_gain": round(plan_best.gain, 1), "cost": best.cost, "status": best.status, "captain": best.captain, "coach": best.coach,
                 "trades_out": _pl(best.trades_out), "trades_in": _pl(best.trades_in), "squad": _records(best.squad), "plan": plan_best.notes},
        "variant": {"mu_price": mu_mkt, "expected": variant.expected_md_pts, "price_gain": variant.price_gain, "cost": variant.cost,
                    "status": variant.status, "captain": variant.captain, "coach": variant.coach, "differs": vdiff["differs"],
                    "swaps": vdiff["swaps"], "summary": vdiff["summary"], "trades_out": _pl(variant.trades_out), "trades_in": _pl(variant.trades_in),
                    "squad": _records(variant.squad)},
        "rule_costs": rcosts,
        "blocked": blocked_by_gate(proj).head(8).to_dict("records") if not blocked_by_gate(proj).empty else [],
        "top_value": top_value,
        "flags": [{"name": r.name, "flags": r.flags} for r in proj[proj.in_roster & proj["flags"].astype(str).str.strip().ne("") & proj["flags"].astype(str).ne("coach")].itertuples()],
    }
    (ROOT / "reports" / f"recommendation_md{md_number:02d}.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    (ROOT / "reports" / "recommendation_latest.json").write_text(json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    froze = freeze_if_pre_lock(md_number, proj, first, base, hold, best, budget, trades_left, params=params, variant=variant)
    print(f"  lock snapshot: {froze}")
    return out


def matchday_lock_utc(first: list) -> dt.datetime | None:
    """Trades lock at the first tip-off of the matchday (one minute before, the platform's convention)."""
    if not first:
        return None
    tip = min(dt.datetime.fromisoformat(g.date_utc.replace("Z", "+00:00")) for g in first)
    tip = tip if tip.tzinfo else tip.replace(tzinfo=dt.UTC)
    return tip - dt.timedelta(minutes=1)


def _squad_records(sol) -> list[dict]:
    sq = sol.squad
    return [{"platform_id": str(r.platform_id), "name": r.name, "pos": r.pos, "role": r.role, "captain": bool(r.captain),
             "md_pts": float(r.md_pts), "md_sd": float(r.md_sd)} for r in sq.itertuples()]


def freeze_if_pre_lock(md_number: int, proj: pd.DataFrame, first: list, base, hold, best, budget: float, trades_left: int,
                       now: dt.datetime | None = None, params: Params | None = None, variant=None) -> str:
    """Keep the last projection made BEFORE the matchday locks - the only honest thing to score afterwards.

    Every pre-lock run overwrites projection_mdXX_locked.csv / decision_mdXX_locked.json; runs after the lock
    never touch them, so post-lock data (first-night box scores, stale pulls) can't leak into the evaluation.
    """
    now = now or dt.datetime.now(dt.UTC)
    lock = matchday_lock_utc(first)
    rounds = sorted({g.round for g in first})
    if lock is None or rounds != [md_number]:
        return "skipped (fixtures are not this matchday's own round)"
    if not base.open or now >= lock:
        return f"kept (matchday locked at {lock:%Y-%m-%d %H:%M} UTC)"
    proj.to_csv(PROCESSED / f"projection_md{md_number:02d}_locked.csv", index=False)
    decision = {
        "matchday": md_number, "frozen_utc": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "lock_utc": lock.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "budget": budget, "trades_left": trades_left, "baseline_ids": sorted(base.ids),
        "hold": {"expected": float(hold.expected_md_pts), "captain": hold.captain, "squad": _squad_records(hold)},
        "best": {"expected": float(best.expected_md_pts), "captain": best.captain, "squad": _squad_records(best),
                 "trades_out": best.trades_out, "trades_in": best.trades_in, "price_gain": float(getattr(best, "price_gain", 0.0))},
        "params": dataclasses.asdict(params or Params.load()),
    }
    if variant is not None:
        decision["variant"] = {"mu_price": float(L.MU_PRICE_MARKET), "expected": float(variant.expected_md_pts), "captain": variant.captain,
                               "squad": _squad_records(variant), "trades_out": variant.trades_out, "trades_in": variant.trades_in,
                               "price_gain": float(getattr(variant, "price_gain", 0.0))}
    (PROCESSED / f"decision_md{md_number:02d}_locked.json").write_text(json.dumps(decision, indent=1, default=str), encoding="utf-8")
    return f"written (locks {lock:%Y-%m-%d %H:%M} UTC)"
