# Trade-discipline replay

Matchdays: 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20 · realised gain = recommended squad minus no-trade squad, both on actual points

| setting | MD | trades | predicted gain | realised gain |
|---|---|---|---|---|
| current defaults | 8 | 4 | +17.4 | -2.6 |
| current defaults | 9 | 4 | +11.6 | +5.4 |
| current defaults | 10 | 4 | +28.8 | +45.4 |
| current defaults | 11 | 4 | -1.5 | +2.4 |
| current defaults | 12 | 4 | +13.8 | -8.8 |
| current defaults | 13 | 4 | +12.8 | +57.4 |
| current defaults | 14 | 3 | +4.6 | -19.3 |
| current defaults | 15 | 4 | +23.2 | -12.7 |
| current defaults | 16 | 3 | +12.3 | +25.4 |
| current defaults | 17 | 3 | +7.9 | +49.5 |
| current defaults | 18 | 3 | +18.6 | +22.1 |
| current defaults | 19 | 5 | +11.1 | -42.0 |
| current defaults | 20 | 4 | +13.0 | -34.4 |
| no discipline | 8 | 4 | +18.1 | -2.1 |
| no discipline | 9 | 4 | +9.6 | -3.0 |
| no discipline | 10 | 4 | +28.8 | +45.4 |
| no discipline | 11 | 4 | +8.3 | +2.4 |
| no discipline | 12 | 4 | +13.8 | -2.6 |
| no discipline | 13 | 4 | +17.7 | +66.2 |
| no discipline | 14 | 5 | +7.7 | +14.2 |
| no discipline | 15 | 4 | +23.2 | -12.7 |
| no discipline | 16 | 4 | +9.9 | +15.6 |
| no discipline | 17 | 4 | +7.7 | -21.1 |
| no discipline | 18 | 4 | +20.5 | +5.1 |
| no discipline | 19 | 8 | +11.7 | -30.9 |
| no discipline | 20 | 4 | +11.2 | -25.6 |

Predicted trade gain overshoots realised by 1.9 pts per trade (all grid settings).

Top grid settings by realised gain:

```
 trade_hurdle  trade_sd_penalty  min_games_in  trades  pred_gain  real_gain
          4.0              0.00             3      38      148.4      179.6
          4.0              0.00             1      38      141.2      158.0
          2.0              0.25             1      38      144.4      139.2
          2.0              0.25             3      36      154.9      132.7
          0.0              0.50             3      38      154.9      108.8
```