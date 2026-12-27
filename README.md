# EuroLeague Fantasy Agent (elfa)

An agent that recommends the best EuroLeague Fantasy Challenge lineup for each matchday,
balancing projected PIR against budget growth over a rolling three-matchday horizon.

## How it works

```
platform API ─┐
official API ─┼─> ingest ─> features ─> projection ─> optimiser ─> report (email)
odds API ─────┘              (DvP, minutes, rate)     (ILP, 4 trades)
```

- **Scoring** is pure PIR; captain counts double.
- **Roster**: 11 slots = 4 G, 4 F, 2 C, 1 head coach; max 6 players per club; 4 trades per matchday.
- **Phases**: see `docs/plan.md` (mirrors the shared planning doc). Phase gates are backtests on played matchdays.

## Layout

```
src/elfa/
  ingest/     pull platform market/roster, official box scores, schedule, odds → data/raw
  features/   rolling minutes & PIR rate, pace, home/away, DvP / PIRoE, availability
  model/      projection (minutes × rate × adjustments), backtest harness
  optimise/   ILP lineup + trade optimiser (PuLP / OR-Tools)
  report/     recommendation report and email
data/
  raw/        JSON as fetched, one folder per matchday (gitignored)
  processed/  parquet feature tables (gitignored) + committed CSVs; matchdays.csv = matchday → round → game nights (turns), with the
              platform's turn split and deadline once seen (built by `elfa build`; the dashboard and the report read it first)
  prices/     price log, one CSV per matchday (committed); price_base.csv = season-start price per player (never overwritten)
  external/   slim copy of the Fantasy Edge IQ player CSV (season-start prices + cross-source check only; never a model input)
docs/
  data-sources.md   endpoints, IDs, rules, scoring (verified 24 Oct 2026)
tests/
notebooks/
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env   # then fill in FANTAKING_TOKEN (see docs/data-sources.md §1)
```

## Refresh from the app

The private app's Recommendation page has a **Refresh my team** button: it pulls your squad, credits, trades and the
market from the platform and re-runs the recommendation inside the app (~20-40 s). It needs `FANTAKING_TOKEN`
(and optionally `ODDS_API_KEY`, `FANTASY_TEAM_ID`) in the app's Streamlit secrets. The result lives in that app
container only — the next pipeline run or redeploy replaces it with the committed state.

## Secrets

Never commit `.env`. For the scheduled GitHub Actions relay, store `FANTAKING_TOKEN` and
`ODDS_API_KEY` as repository secrets.

## Model review

`docs/review-2026-12.md` — what was tested against actuals after R19 and what changed (captain option, between-nights plan,
price rule, challenger variant, projection fixes).

## Status

Phase 0 — data foundation. First target: matchday 8 (= EuroLeague R8, two game nights), deadline 2026-10-27 15:59 UTC.
One fantasy matchday is one EuroLeague round; the platform's `num_rounds` counts the game nights (turns) inside it.

## Phase 0 run order (on your PC)

```bash
elfa pull-official                 # ~140 box scores, public API, a few minutes
elfa pull-platform --history       # market + roster + price log; --history adds per-player pts (358 × 7 calls)
elfa pull-external                 # Fantasy Edge IQ CSV -> data/external + price_base.csv (network; CI does this daily)
elfa build                         # player_games.parquet, maps, team_context / usage / fdr / matchdays CSVs, price_base fallback
elfa probe-trend                   # dump raw /trend /profile /upcoming-matches for 3 players (looking for a price series)
elfa reconcile                     # gate: platform pts == official PIR
```

## Dashboard

Two Streamlit apps share one page library (`app/pages_lib.py`) over the committed data:

| app | file | pages | audience |
|---|---|---|---|
| **Fantasy Agent** (private) | `app/streamlit_app.py` | Recommendation, What-if optimiser + all scouting pages | me — shows my squad, credits, trades, pipeline log |
| **Fantasy Scout** (shareable) | `app/scout_app.py` | Overview, Projections, Captain, Fixtures & schedule, Game script (odds), Defence vs position, Team context, Player, Top 100 managers, Market & prices, Model health | anyone picking players — never loads my roster/team files |

Locally: `pip install -r requirements.txt && streamlit run app/streamlit_app.py` (or `app/scout_app.py`).
Both are hosted on Streamlit Community Cloud from this repo (main branch) as two separate apps, one per main file.

## Self-correction loop (after every refresh)

| Step | Command | What it does |
|---|---|---|
| Freeze at lock | `elfa recommend` | Every pre-lock run writes `projection_mdXX_locked.csv` + `decision_mdXX_locked.json`; runs after the first tip-off never touch them, so nothing post-lock leaks into scoring. |
| Player accuracy | `elfa evaluate` | Locked projection vs actual platform points: MAE, bias, correlation, p10/p90 coverage, bias by segment. |
| Decision scorecard | `elfa scorecard` | Team expected (±sd, z) vs actual; agent recommendation and no-trade squad on actual points; trade value; regret vs hindsight optimum; captain regret. |
| Recalibration | `elfa learn` | Minutes sub-model grid (minutes MAE) → rate sub-model grid (PIR MAE) → shrunk segment bias layer → sd calibration. Gate: wins on **every** one of the last 2 rounds and ≥0.03 MAE on average; sd scale gated on hold-out 80% coverage. Non-adopted best candidate runs as a shadow challenger and is promoted after 3 straight newest-round wins. |
| Health | `elfa learn` | `model_health.json/.md`: drift flag (model loses to a naive baseline 2 rounds running, team total off by >2 sd twice, or 80% band off by >10 pts), calibration, minutes-vs-rate error attribution. Drift shows as a banner on the recommendation and on the Model health page. |
