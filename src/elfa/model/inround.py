"""In-round management: Monte Carlo of the swap / captain policy across game nights.

Verified rules (euroleaguebasketball.net, Fantaking rulebook):
- A player's final role sets the multiplier for his whole round score (bench = 50%).
- Between turns, a field player who already played can be demoted; only a player who has NOT
  yet taken the field can be promoted (bench -> starter / sixth man / captain). Positions must
  match (formation may change among 2-2-1, 1-2-2, 2-1-2, 1-3-1, 3-1-1).
- Captain (2x) must be a starter and can be moved to a not-yet-played starter between turns.

Policy simulated here (greedy, one pass per turn boundary):
  swap bench b (not yet played) for field f (already played, same position) when E[b] > S_f,
  move captaincy to the not-yet-played field player with the highest expectation when it exceeds
  the current captain's realised total.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

FIELD_SLOTS = 6  # 5 starters + sixth man


@dataclass
class InRoundPlan:
    static_pts: float
    managed_pts: float
    gain: float
    notes: list[str]


def _games(row) -> list[dict]:
    return json.loads(row.games_json) if isinstance(row.games_json, str) else []


def simulate(squad: pd.DataFrame, n_sims: int = 3000, seed: int = 7) -> InRoundPlan:
    rng = np.random.default_rng(seed)
    players = squad[squad.pos != "Head Coach"].reset_index(drop=True)
    coach = squad[squad.pos == "Head Coach"]
    coach_pts = float(coach.md_pts.sum())
    n = len(players)
    games = [_games(r) for r in players.itertuples()]
    # game nights the squad actually plays, in order. The platform numbers nights 1..N for the whole matchday
    # (N = 3 on some weeks), and a squad can skip a night entirely, so the night number is NOT a column index.
    turns = sorted({int(g["turn"]) for gs in games for g in gs}) or [1]
    col = {t: k for k, t in enumerate(turns)}
    pos = players.pos.tolist()
    field0 = players.role.isin(["starter", "sixth"]).to_numpy()
    cap0 = int(np.argmax(players.captain.to_numpy())) if players.captain.any() else -1
    exp_total = np.array([sum(g["fp"] for g in gs) for gs in games])

    static_sum, managed_sum = 0.0, 0.0
    swap_counts = np.zeros(n)
    cap_moves = 0
    for _ in range(n_sims):
        # realised score per player per turn
        real = np.zeros((n, len(turns)))
        for i, gs in enumerate(games):
            for g in gs:
                real[i, col[int(g["turn"])]] += rng.normal(g["fp"], g["sd"])
        total = real.sum(axis=1)
        # static: initial roles
        mult = np.where(field0, 1.0, 0.5)
        if cap0 >= 0:
            mult[cap0] += 1.0
        static_sum += float((total * mult).sum())
        # managed
        field = field0.copy()
        cap = cap0
        played = np.zeros(n, dtype=bool)
        realised = np.zeros(n)
        for t in turns:
            # night t happens
            for i, gs in enumerate(games):
                if any(g["turn"] == t for g in gs):
                    played[i] = True
                    realised[i] += real[i, col[t]]
            if t == turns[-1]:
                break
            # expectation of what remains for each player
            remaining = np.array([sum(g["fp"] for g in gs if g["turn"] > t) for gs in games])
            # swaps: bench not-yet-played vs field already-played, same position
            for b in np.argsort(-exp_total):
                if field[b] or played[b]:
                    continue
                best_f, best_gain = -1, 0.0
                for f in range(n):
                    if not field[f] or not played[f] or pos[f] != pos[b]:
                        continue
                    gain = 0.5 * (exp_total[b] - (realised[f] + remaining[f]))
                    if gain > best_gain:
                        best_f, best_gain = f, gain
                if best_f >= 0:
                    field[b], field[best_f] = True, False
                    swap_counts[b] += 1
                    if cap == best_f:
                        cap = b  # captaincy follows the swap only if b is promotable to starter (it is: not yet played)
            # captain move: to a not-yet-played field player with higher expectation than captain's total
            if cap >= 0 and played[cap]:
                cap_total = realised[cap] + remaining[cap]
                cands = [i for i in range(n) if field[i] and not played[i]]
                if cands:
                    best = max(cands, key=lambda i: exp_total[i])
                    if exp_total[best] > cap_total:
                        cap = best
                        cap_moves += 1
        mult = np.where(field, 1.0, 0.5)
        if cap >= 0:
            mult[cap] += 1.0
        managed_sum += float((total * mult).sum())

    static = static_sum / n_sims + coach_pts
    managed = managed_sum / n_sims + coach_pts
    notes = []
    for i in np.argsort(-swap_counts):
        if swap_counts[i] / n_sims >= 0.15:
            notes.append(f"{players.name.iloc[i]} ({pos[i][0]}, T{players.first_turn.iloc[i]}) is promoted from the bench in {swap_counts[i] / n_sims:.0%} of simulations")
    if cap_moves / n_sims >= 0.15:
        notes.append(f"captaincy is moved between nights in {cap_moves / n_sims:.0%} of simulations")
    return InRoundPlan(round(static, 1), round(managed, 1), round(managed - static, 1), notes)


# ---------- between game nights: what to change now, from realised scores ----------
def _court_role(cp: int) -> str:
    return "starter" if cp <= 5 else "sixth" if cp == 6 else "coach" if cp == 11 else "bench"


def realised_from_boxscores(pg: pd.DataFrame, schedule: list[dict], player_map: pd.DataFrame, round_number: int) -> dict[str, float]:
    """platform_id -> fantasy points already scored in `round_number`, from the official box scores
    (PIR, +10% of |PIR| when the team won). Used when the platform roster does not flag a played match yet."""
    won = {}
    for g in schedule:
        if g.get("round") == round_number and g.get("played"):
            h, a = g["local"], g["road"]
            won[(g["gameCode"], h["club"]["code"])] = h["score"] > a["score"]
            won[(g["gameCode"], a["club"]["code"])] = a["score"] > h["score"]
    rows = pg[(pg["round"] == round_number) & pg.game_code.isin({k[0] for k in won})]
    c2p = dict(zip(player_map.person_code.astype(str), player_map.platform_id.astype(str)))
    out = {}
    for r in rows.itertuples():
        pid = c2p.get(str(r.player_code))
        if pid:
            pir = float(r.pir)
            out[pid] = round(pir + (0.1 * abs(pir) if won.get((r.game_code, r.team)) else 0.0), 2)
    return out


def between_nights(roster_players: list[dict], proj: pd.DataFrame, box_pts: dict[str, float] | None = None) -> dict:
    """Swaps and captain move to make now, given what the squad's played members actually scored.

    Rules (see module docstring): a field player who has played can be demoted (his score is halved); only a
    player who has NOT played can be promoted or receive the captaincy; swaps here are same-position, so the
    formation stays legal. A swap pays when the bench player's expectation beats the field player's score:
    gain = 0.5 x (E[bench] - score[field]). The captaincy moves when a not-yet-played starter's expectation
    beats the captain's score.
    Returns {"state": "not_started" | "between" | "finished", "swaps": [...], "captain": {...} | None, "rows": [...]}.
    """
    box_pts = box_pts or {}
    exp = dict(zip(proj.platform_id.astype(str), proj.md_pts))
    turn = dict(zip(proj.platform_id.astype(str), proj.first_turn)) if "first_turn" in proj else {}
    rows = []
    for p in roster_players:
        pid = str(p["id"])
        pos = (p.get("position") or {}).get("name")
        role = _court_role(int(p.get("court_position") or 11))
        if pos == "Head Coach" or role == "coach":
            continue
        played = bool(p.get("match_played")) or pid in box_pts
        pts = float(p["pts"]) if p.get("match_played") and p.get("pts") is not None else float(box_pts.get(pid, 0.0))
        rows.append({"platform_id": pid, "name": f"{p.get('first_name', '')} {p.get('last_name', '')}".strip(), "pos": pos,
                     "role": role, "captain": bool(p.get("is_captain")), "played": played, "pts": pts if played else None,
                     "exp": float(exp.get(pid, 0.0)), "turn": int(turn.get(pid, 99)),
                     "has_game": int(turn.get(pid, 99)) < 99})
    n_played = sum(r["played"] for r in rows)
    waiting = [r for r in rows if not r["played"] and r["has_game"]]
    state = "not_started" if n_played == 0 else "finished" if not waiting else "between"
    out = {"state": state, "swaps": [], "captain": None, "rows": rows}
    if state != "between":
        return out
    field = lambda r: r["role"] in ("starter", "sixth")
    used: set[str] = set()
    for b in sorted((r for r in waiting if r["role"] == "bench"), key=lambda r: -r["exp"]):
        cands = [f for f in rows if field(f) and f["played"] and f["pos"] == b["pos"] and not f["captain"] and f["platform_id"] not in used]
        if not cands:
            continue
        f = min(cands, key=lambda r: r["pts"])
        gain = 0.5 * (b["exp"] - f["pts"])
        if gain > 0:
            used.add(f["platform_id"])
            out["swaps"].append({"in": b["name"], "out": f["name"], "pos": b["pos"], "in_exp": round(b["exp"], 1),
                                 "out_pts": round(f["pts"], 1), "gain": round(gain, 1), "slot": f["role"]})
            b["role"], f["role"] = f["role"], "bench"
    cap = next((r for r in rows if r["captain"]), None)
    if cap and cap["played"]:
        cands = [r for r in rows if r["role"] == "starter" and not r["played"] and r["has_game"]]
        if cands:
            best = max(cands, key=lambda r: r["exp"])
            if best["exp"] > cap["pts"]:
                out["captain"] = {"from": cap["name"], "from_pts": round(cap["pts"], 1), "to": best["name"],
                                  "to_exp": round(best["exp"], 1), "gain": round(best["exp"] - cap["pts"], 1)}
    return out


def between_nights_lines(plan: dict) -> list[str]:
    """Report lines for a `between_nights` plan in the 'between' state."""
    lines = []
    for s in plan["swaps"]:
        lines.append(f"- **Swap:** bring **{s['in']}** ({s['pos']}, not played yet, {s['in_exp']} expected) onto the field for "
                     f"**{s['out']}** (scored {s['out_pts']}) → {s['gain']:+.1f} expected.")
    c = plan["captain"]
    if c:
        lines.append(f"- **Captain:** move the armband from **{c['from']}** (scored {c['from_pts']}) to **{c['to']}** "
                     f"({c['to_exp']} expected) → {c['gain']:+.1f} expected.")
    else:
        cap = next((r for r in plan["rows"] if r["captain"]), None)
        if cap and cap["played"]:
            lines.append(f"- **Captain:** keep **{cap['name']}** — he scored {cap['pts']:.1f}, more than any starter still to play is expected to.")
        elif cap:
            lines.append(f"- **Captain:** keep **{cap['name']}** — he has not played yet ({cap['exp']:.1f} expected).")
    if not plan["swaps"]:
        lines.append("- **Swaps:** none — no bench player still to play is expected to beat a field player's score at his position.")
    played = [r for r in plan["rows"] if r["played"]]
    lines.append("- Scored so far: " + ", ".join(f"{r['name']} {r['pts']:.1f}" for r in sorted(played, key=lambda r: -r["pts"])) + ".")
    wait = [r for r in plan["rows"] if not r["played"] and r["has_game"]]
    lines.append("- Still to play: " + ", ".join(f"{r['name']} ({r['role']}, {r['exp']:.1f} exp)" for r in sorted(wait, key=lambda r: -r["exp"])) + ".")
    return lines
