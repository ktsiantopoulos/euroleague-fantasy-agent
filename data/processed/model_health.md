# Model health

No drift flags.

learn: train R4-R16, hold-out R17, R18
- new core: hold-out MAE R17 6.27, R18 5.68 vs current 6.27, 5.68 (gain +0.00)
→ kept current core
- kept bias layer (9 segment(s)): hold-out mean |bias| 0.55 → 0.53, RMSE +0.060
- kept tier layer (3 segment(s)): hold-out segment |bias| R17 1.09 → 1.05, R18 1.59 → 1.65, RMSE +0.000
- sd scale kept at 1.072 (hold-out 80% band 82%; candidate ×1.057 → 81%)

## Calibration (walk-forward)
- 80% band holds 81% of outcomes (above p90 12%, below p10 7%; n=3417) → sd scale that would make it 80%: ×0.984
## Error attribution
- minutes MAE 4.94 min · share of absolute error from minutes 33%, from rate 67%
- surprise DNPs (projected ≥10 min, played 0): 38 costing 213.9 projected PIR
## Bias by segment (projected − actual PIR per game; ratio = actual/projected)
- Guard|20-30: n=518, err -0.31, ratio 1.028
- Guard|15-20: n=470, err -0.19, ratio 1.022
- Forward|15-20: n=409, err -0.09, ratio 1.012
- Forward|20-30: n=338, err +0.36, ratio 0.967
- Forward|10-15: n=292, err -0.09, ratio 1.015
- Guard|10-15: n=292, err +0.47, ratio 0.903
- Center|15-20: n=268, err -0.96, ratio 1.096
- Forward|<10: n=209, err -0.42, ratio 1.148
- Center|10-15: n=204, err -0.80, ratio 1.128
- Guard|<10: n=197, err -0.38, ratio 1.114
- Center|<10: n=133, err -1.21, ratio 1.389
- Center|20-30: n=86, err -0.36, ratio 1.026
## Bias by position x season-start price tier (after all corrections)
- Guard|9-13: n=568, err -0.69, ratio 1.076
- Guard|6-9: n=543, err +0.39, ratio 0.945
- Forward|6-9: n=455, err +0.16, ratio 0.979
- Forward|9-13: n=396, err -0.33, ratio 1.038
- Center|6-9: n=272, err -0.89, ratio 1.123
- Center|9-13: n=263, err -0.50, ratio 1.07
- Forward|<=6: n=257, err +0.14, ratio 0.963
- Guard|<=6: n=209, err +0.18, ratio 0.952
- Guard|13+: n=151, err -0.43, ratio 1.031
- Center|13+: n=117, err -1.66, ratio 1.125
- Forward|13+: n=114, err -0.26, ratio 1.021
- Center|<=6: n=39, err -1.15, ratio 1.307