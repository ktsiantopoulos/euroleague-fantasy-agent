## run reason: manual  (deadline 2026-12-16T16:59:00+00:00, -13.24 h away)
## pull-official
E2026: 170 games played, 3 box scores fetched now

## pull-platform
  ! platform still reports MD 17 (all games played) - rolled over to MD 18, deadline 2026-12-17 17:59 UTC from the schedule
pulled -> 
/home/runner/work/euroleague-fantasy-agent/euroleague-fantasy-agent/data/raw/fan
taking/md_18
team: UnderTakers86  credits: 120.1  trades used: 0/4

## pull-external
  fantasyedge: 365 players, 15 columns kept
price base: fantasyedge 240, top100_md1 122, first_seen 12

## build
        games  rows  mismatches
season                         
E2026     170  4068           0
teams mapped: 20; needs attention: 0
method
surname+team    318
UNMATCHED        27
coach            20
team context: 20 clubs · usage: 310 players · FDR: 20 clubs x next 5
price base: fantasyedge 240, top100_md1 122, first_seen 12
matchdays: 38 (one per round) · current MD 18 = R18, nights T1=2026-12-17, 
T2=2026-12-18

## reconcile
player-games compared: 6106
exact matches: 3953 (64.7%)
  no_boxscore_row: 1230
  no_player: 868
  MISMATCH: 55

first mismatches:
platform_id  matchday person_code  game_code  platform_pts  official_pir  
official_min team_won  expected_pts   status
      11490        14      014783        136          -2.7          -4.0     
13.416667     True          -3.6 MISMATCH
      11498         6      014731         51           0.0          -1.0     
11.800000     True          -0.9 MISMATCH
      11503        13      014732        124          19.8          17.0     
25.933333     True          18.7 MISMATCH
      11517        14      015162        136          20.0          19.0     
24.333333    False          19.0 MISMATCH
      11527        13      015168        126           1.1           0.0     
13.533333     True           0.0 MISMATCH
      11543         7      014802         61           0.0          -1.0     
11.450000    False          -1.0 MISMATCH
      11546         7      014738         61          14.0          13.0     
16.033333    False          13.0 MISMATCH
      11547        10      014737         98          12.0          11.0     
28.066667    False          11.0 MISMATCH
      11549        14      000898        139           3.0           2.0     
13.950000    False           2.0 MISMATCH
      12145         6      015244         53           4.4           3.0      
9.033333     True           3.3 MISMATCH
      12460        14      014785        132          -2.0          -3.0     
20.750000    False          -3.0 MISMATCH
      13930        14      015396        131           7.0           6.0     
12.250000    False           6.0 MISMATCH
       3769         6      005791         53          15.4          13.0     
16.983333     True          14.3 MISMATCH
       3788         8      011218         80           0.0           2.0     
18.550000     True           2.2 MISMATCH
       3790        14      006540        137          13.0          12.0     
21.900000    False          12.0 MISMATCH

## evaluate
# Projection evaluation

- MD8: 290 players · MAE 4.81 (platform avg_pts baseline 6.03) · bias -0.04 · 
corr 0.608 · above p90 11% / below p10 8% (target 10% each)
- MD9: 298 players · MAE 5.24 (platform avg_pts baseline 5.92) · bias -0.22 · 
corr 0.498 · above p90 11% / below p10 6% (target 10% each)
- MD10: 299 players · MAE 5.28 (platform avg_pts baseline 6.15) · bias +0.32 · 
corr 0.549 · above p90 12% / below p10 6% (target 10% each)
- MD11: 303 players · MAE 5.06 (platform avg_pts baseline 5.82) · bias +0.35 · 
corr 0.553 · above p90 11% / below p10 7% (target 10% each)
- MD12: 308 players · MAE 4.90 (platform avg_pts baseline 5.64) · bias +0.50 · 
corr 0.567 · above p90 8% / below p10 5% (target 10% each)
- MD13: 312 players · MAE 5.16 (platform avg_pts baseline 5.99) · bias +0.43 · 
corr 0.519 · above p90 10% / below p10 7% (target 10% each)
- MD14: 310 players · MAE 4.91 (platform avg_pts baseline 5.79) · bias +0.62 · 
corr 0.533 · above p90 8% / below p10 5% (target 10% each)
- MD15: 315 players · MAE 4.77 (platform avg_pts baseline 5.52) · bias +0.88 · 
corr 0.575 · above p90 7% / below p10 8% (target 10% each)
- MD16: 316 players · MAE 4.74 (platform avg_pts baseline 5.51) · bias +0.41 · 
corr 0.615 · above p90 8% / below p10 6% (target 10% each)
- MD17: 316 players · MAE 4.99 (platform avg_pts baseline 5.83) · bias +0.81 · 
corr 0.585 · above p90 11% / below p10 10% (target 10% each)

## Bias by segment (mean projected − actual; positive = we over-project)
- position: Center -0.4 (n=596), Forward +0.8 (n=1077), Guard +0.4 (n=1394)
- projected minutes: <10 +0.6 (n=631), 10-20 +0.3 (n=1480), 20-30 +0.4 (n=812), 
30+ +10.6 (n=1)
- price: ≤6 +0.8 (n=863), 6-9 +0.3 (n=1182), 9-13 +0.5 (n=763), 13+ -0.5 (n=259)
- availability: doubtful +0.1 (n=313), fit +0.5 (n=2754)

## Biggest misses
- under-projected: Lonnie Walker IV (0→40), Antonio Blakeney (9→38), Moses 
Wright (11→40), Austin Wiley (7→35), Cory Joseph (7→34)
- over-projected: Elijah Bryant (19→-6), Sasha Vezenkov (22→0), Johannes 
Thiemann (16→-5), Yam Madar (16→-5), Sasha Vezenkov (21→0)

## Coaches: MAE 10.7, bias -0.0 (n=199)

## scorecard
# Decision scorecard

| MD | expected | actual | z | agent rec (actual) | market variant (actual) | no
trades (actual) | trades: agent / you | hindsight | regret | captain regret |
|---|---|---|---|---|---|---|---|---|---|---|
| 8 | 150.4 ± 28.5 | 155.2 | +0.17 | 154.05 | — | 163.85 | -9.8 / -8.7 | 248.25 
| 93.1 | 0.0 (Sasha Vezenkov) |
| 9 | 147.6 ± 31.3 | 166.6 | +0.61 | 158.0 | — | 164.9 | -6.9 / +1.7 | 272.3 | 
105.8 | 14.3 (Sasha Vezenkov) |
| 10 | 148.7 ± 30.4 | 176.9 | +0.93 | 189.4 | — | 155.35 | +34.1 / +21.6 | 279.6
| 102.7 | 0.0 (Sasha Vezenkov) |
| 11 | 151.7 ± 29.8 | 182.6 | +1.03 | 147.7 | 151.2 (+3.5) | 145.3 | +2.4 / 
+37.3 | 257.9 | 75.3 | 4.4 (Sasha Vezenkov) |
| 12 | 173.6 ± 28.8 | 190.8 | +0.60 | 196.5 | 192.15 (-4.3) | 206.75 | -10.2 / 
-15.9 | 282.8 | 92.0 | 25.3 (Jonas Valanciunas) |
| 13 | 170.1 ± 33.2 | 154.2 | -0.48 | 146.0 | 144.9 (-1.1) | 88.6 | +57.4 / 
+65.7 | 238.6 | 84.3 | 0.0 (Nadir Hifi) |
| 14 | 166.6 ± 32.8 | 120.7 | -1.40 | 171.85 | 163.15 (-8.7) | 157.65 | +14.2 / 
-37.0 | 308.25 | 187.6 | 20.9 (Nadir Hifi) |
| 15 | 160.6 ± 31.6 | 109.1 | -1.63 | 113.0 | 122.7 (+9.7) | 125.7 | -12.7 / 
-16.6 | 245.85 | 136.8 | 11.0 (Sasha Vezenkov) |
| 16 | 158.9 ± 33.2 | 208.5 | +1.49 | 201.5 | 204.6 (+3.1) | 176.05 | +25.4 / 
+32.4 | 269.05 | 60.6 | 0.0 (Moses Wright) |
| 17 | 174.7 ± 33.8 | 228.2 | +1.58 | 208.35 | 208.35 (same) | 173.2 | +35.2 / 
+55.0 | 269.6 | 41.5 | 2.7 (Moses Wright) |

Mean z +0.29 (0 = unbiased; |z| > 2 on a matchday is a miss worth reading) · 
mean regret 98.0 · cumulative trade value agent +129.1 / you +135.5
Market variant vs recommendation (matchdays where they differed): 3/6 wins, 
cumulative +2.2 pts · raise MU_PRICE only once this is consistently positive.

## trade backtest
# Trade-discipline replay

Matchdays: 8, 9, 10, 11, 12, 13, 14, 15, 16, 17 · realised gain = recommended 
squad minus no-trade squad, both on actual points

| setting | MD | trades | predicted gain | realised gain |
|---|---|---|---|---|
| current defaults | 8 | 4 | +17.4 | -2.6 |
| current defaults | 9 | 4 | +11.6 | +5.4 |
| current defaults | 10 | 4 | +26.9 | +45.4 |
| current defaults | 11 | 4 | +8.3 | +2.4 |
| current defaults | 12 | 4 | +13.8 | -8.8 |

## learn
learn: train R4-R15, hold-out R16, R17
- new core: hold-out MAE R16 6.05, R17 6.27 vs current 6.05, 6.27 (gain +0.00)
→ kept current core
- kept bias layer (9 segment(s)): hold-out mean |bias| 0.29 → 0.24, RMSE -0.028
- kept tier layer (3 segment(s)): hold-out segment |bias| R16 1.08 → 1.08, R17 
1.15 → 1.15, RMSE +0.000
- sd scale kept at 1.072 (hold-out 80% band 83%; candidate ×1.063 → 83%)
health: no drift flags

## top-100
top-100: 373 roster previews fetched now
# Top-348 managers — matchdays 1–17

## Ownership in the top 348, matchday 17

| player | pos | club | price | top own% | global% | captain # |
|---|---|---|---|---|---|---|
| Moses Wright | C | MIL | 16.4 | 28 | 25 | 47 |
| Theo Maledon | G | RMB | 14.0 | 25 | 20 | 48 |
| Aliou Diarra | C | VIR | 13.2 | 23 | 36 | 4 |
| Azuolas Tubelis | F | ZAL | 13.3 | 21 | 27 | 0 |
| Carlik Jones | G | PAR | 16.5 | 20 | 35 | 0 |
| Alex Mumbru | H | VIR | 4.7 | 18 | 21 | 0 |

## backtest
             subset    n  mae_model  corr_model  mae_base_mean  corr_base_mean  
mae_base_last3  corr_base_last3
all dressed players 3286       5.48       0.466           5.62           0.442  
5.95            0.396
projected >= 15 min 1944       6.17       0.347           6.34           0.330  
6.80            0.266
   >= 3 prior games 3115       5.51       0.466           5.63           0.445  
5.97            0.395

## recommend
- Trade discipline: each incoming player must clear 2.0 pts + 0.00×sd; no 
trade-ins with < 3 season games (unless ≥ 2 games and ≥ 20 projected minutes) or
< 70% to play (objective discount on this squad: 6.0; not deducted from the 
expected points).
- Optimiser status: Optimal / Optimal.
