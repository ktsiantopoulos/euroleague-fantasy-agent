## run reason: manual  (deadline 2027-01-06T19:29:00+00:00, 146.39 h away)
## pull-official
E2026: 200 games played, 0 box scores fetched now

## pull-platform
pulled -> 
/home/runner/work/euroleague-fantasy-agent/euroleague-fantasy-agent/data/raw/fan
taking/md_21
team: UnderTakers86  credits: 124.3  trades used: 0/4

## pull-external
  fantasyedge: 365 players, 15 columns kept
price base: fantasyedge 240, top100_md1 122, first_seen 15

## build
        games  rows  mismatches
season                         
E2026     200  4786           0
teams mapped: 20; needs attention: 0
method
surname+team        322
UNMATCHED            22
coach                20
surname+any-team      1
team context: 20 clubs · usage: 320 players · FDR: 20 clubs x next 5
price base: fantasyedge 240, top100_md1 122, first_seen 15
matchdays: 38 (one per round) · current MD 21 = R21, nights T1=2027-01-06, 
T2=2027-01-07, T3=2027-01-08

## reconcile
player-games compared: 7200
exact matches: 4651 (64.6%)
  no_boxscore_row: 1522
  no_player: 962
  MISMATCH: 65

first mismatches:
platform_id  matchday person_code  game_code  platform_pts  official_pir  
official_min team_won  expected_pts   status
      11490        14      014783        136          -2.7          -4.0     
13.416667     True          -3.6 MISMATCH
      11492        19      014786        181          12.0          11.0     
20.866667    False          11.0 MISMATCH
      11498         6      014731         51           0.0          -1.0     
11.800000     True          -0.9 MISMATCH
      11503        13      014732        124          19.8          17.0     
25.933333     True          18.7 MISMATCH
      11517        14      015162        136          20.0          19.0     
24.333333    False          19.0 MISMATCH
      11543         7      014802         61           0.0          -1.0     
11.450000    False          -1.0 MISMATCH
      11546         7      014738         61          14.0          13.0     
16.033333    False          13.0 MISMATCH
      11547        10      014737         98          12.0          11.0     
28.066667    False          11.0 MISMATCH
      11547        19      014737        185          14.3          12.0     
23.800000     True          13.2 MISMATCH
      11549        14      000898        139           3.0           2.0     
13.950000    False           2.0 MISMATCH
      12145         6      015244         53           4.4           3.0      
9.033333     True           3.3 MISMATCH
      12460        14      014785        132          -2.0          -3.0     
20.750000    False          -3.0 MISMATCH
      13930        14      015396        131           7.0           6.0     
12.250000    False           6.0 MISMATCH
      13948        19      015405        181          20.9          18.0     
20.150000     True          19.8 MISMATCH
       3769         6      005791         53          15.4          13.0     
16.983333     True          14.3 MISMATCH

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
- MD18: 318 players · MAE 4.64 (platform avg_pts baseline 5.65) · bias -0.10 · 
corr 0.620 · above p90 9% / below p10 5% (target 10% each)
- MD19: 319 players · MAE 4.45 (platform avg_pts baseline 5.42) · bias +0.25 · 
corr 0.628 · above p90 8% / below p10 7% (target 10% each)
- MD20: 322 players · MAE 4.81 (platform avg_pts baseline 5.96) · bias +0.45 · 
corr 0.608 · above p90 11% / below p10 9% (target 10% each)

## Bias by segment (mean projected − actual; positive = we over-project)
- position: Center -0.2 (n=794), Forward +0.7 (n=1409), Guard +0.3 (n=1823)
- projected minutes: <10 +0.6 (n=824), 10-20 +0.3 (n=1925), 20-30 +0.3 (n=1085),
30+ +10.0 (n=2)
- price: ≤6 +0.7 (n=1198), 6-9 +0.3 (n=1505), 9-13 +0.3 (n=989), 13+ -0.4 
(n=334)
- availability: doubtful +0.1 (n=444), fit +0.4 (n=3582)

## Biggest misses
- under-projected: Lonnie Walker IV (0→40), Dain Dainja (4→40), Antonio Blakeney
(9→38), Moses Wright (11→40), Austin Wiley (7→35)
- over-projected: Elijah Bryant (19→-6), Sasha Vezenkov (22→0), Johannes 
Thiemann (16→-5), Yam Madar (16→-5), Sasha Vezenkov (21→0)

## Coaches: MAE 10.4, bias -0.0 (n=259)

## scorecard
# Decision scorecard

| MD | expected | actual | z | agent rec (actual) | challenger variant (actual) 
| no trades (actual) | trades: agent / you | hindsight | regret | captain regret
|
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
| 18 | 160.2 ± 33.3 | 193.3 | +0.99 | 208.2 | 197.6 (-10.6) | 186.1 | +22.1 / 
+7.2 | 269.3 | 76.0 | 2.2 (Theo Maledon) |
| 19 | 166.3 ± 32.9 | 147.4 | -0.58 | 184.45 | 176.55 (-7.9) | 211.95 | -27.5 / 
-64.5 | 311.2 | 163.8 | 0.0 (Moses Wright) |
| 20 | 171.5 ± 32.7 | 187.0 | +0.47 | 187.0 | 209.25 (+22.2) | 221.4 | -34.4 / 
-34.4 | 287.85 | 100.9 | 8.8 (Carlik Jones) |

Mean z +0.29 (0 = unbiased; |z| > 2 on a matchday is a miss worth reading) · 
mean regret 101.6 · cumulative trade value agent +89.3 / you +43.8
Variant vs recommendation (matchdays where they differed): 4/9 wins, cumulative 
+5.9 pts. Up to MD 19 the variant was the old market term (pts − avg price rule,
μ = 8); from MD 20 it is the challenger (price rule on pts and price, μ = 8, 
trade hurdle 4).
Challenger only (MD 20+): 1/1 wins, cumulative +22.2 pts · promote it only once 
this is consistently positive.

## trade backtest
# Trade-discipline replay

Matchdays: 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20 · realised gain = 
recommended squad minus no-trade squad, both on actual points

| setting | MD | trades | predicted gain | realised gain |
|---|---|---|---|---|
| current defaults | 8 | 4 | +17.4 | -2.6 |
| current defaults | 9 | 4 | +11.6 | +5.4 |
| current defaults | 10 | 4 | +28.8 | +45.4 |
| current defaults | 11 | 4 | -1.5 | +2.4 |
| current defaults | 12 | 4 | +13.8 | -8.8 |

## learn
learn: train R4-R18, hold-out R19, R20
- new core: hold-out MAE R19 5.51, R20 5.81 vs current 5.51, 5.81 (gain +0.00)
→ kept current core
- kept bias layer (6 segment(s)): hold-out mean |bias| 0.21 → 0.18, RMSE +0.021
- kept tier layer (3 segment(s)): hold-out segment |bias| R19 1.07 → 1.12, R20 
1.06 → 1.09, RMSE +0.007
- sd scale kept at 1.051 (hold-out 80% band 80%; candidate ×1.053 → 80%)
health: no drift flags

## top-100
top-100: 0 roster previews fetched now
# Top-376 managers — matchdays 1–20

## Ownership in the top 376, matchday 20

| player | pos | club | price | top own% | global% | captain # |
|---|---|---|---|---|---|---|
| Theo Maledon | G | RMB | 15.4 | 27 | 32 | 7 |
| Sasha Vezenkov | F | OLY | 19.8 | 23 | 38 | 49 |
| Moses Wright | C | MIL | 17.7 | 22 | 28 | 7 |
| Chris Jones | G | CZV | 14.2 | 18 | 24 | 5 |
| Georgios Bartzokas | H | OLY | 10.8 | 17 | 8 | 0 |
| Aliou Diarra | C | VIR | 14.3 | 17 | 36 | 0 |

## backtest
             subset    n  mae_model  corr_model  mae_base_mean  corr_base_mean  
mae_base_last3  corr_base_last3
all dressed players 3997       5.42       0.485           5.57           0.452  
5.91            0.411
projected >= 15 min 2608       6.05       0.378           6.25           0.339  
6.68            0.292
   >= 3 prior games 3810       5.44       0.486           5.56           0.458  
5.91            0.413

## recommend
- Trade discipline: each incoming player must clear 2.0 pts + 0.00×sd; no 
trade-ins with < 3 season games (unless ≥ 2 games and ≥ 20 projected minutes) or
< 70% to play (objective discount on this squad: 8.0; not deducted from the 
expected points).
- Optimiser status: Optimal / Optimal (night-balance relaxed).
