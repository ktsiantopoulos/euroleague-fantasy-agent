# Model health

No drift flags.

learn: train R4-R15, hold-out R16, R17
- new core: hold-out MAE R16 6.05, R17 6.27 vs current 6.05, 6.27 (gain +0.00)
→ kept current core
- kept bias layer (9 segment(s)): hold-out mean |bias| 0.29 → 0.24, RMSE -0.028
- kept tier layer (3 segment(s)): hold-out segment |bias| R16 1.08 → 1.08, R17 1.15 → 1.15, RMSE +0.000
- sd scale kept at 1.072 (hold-out 80% band 83%; candidate ×1.063 → 83%)

## Calibration (walk-forward)
- 80% band holds 81% of outcomes (above p90 12%, below p10 7%; n=3193) → sd scale that would make it 80%: ×0.986
## Error attribution
- minutes MAE 4.94 min · share of absolute error from minutes 33%, from rate 67%
- surprise DNPs (projected ≥10 min, played 0): 37 costing 209.3 projected PIR
## Bias by segment (projected − actual PIR per game; ratio = actual/projected)
- Guard|20-30: n=476, err -0.17, ratio 1.015
- Guard|15-20: n=446, err -0.17, ratio 1.02
- Forward|15-20: n=377, err -0.11, ratio 1.014
- Forward|20-30: n=317, err +0.43, ratio 0.96
- Forward|10-15: n=278, err -0.10, ratio 1.017
- Guard|10-15: n=276, err +0.62, ratio 0.873
- Center|15-20: n=247, err -0.93, ratio 1.092
- Forward|<10: n=192, err -0.46, ratio 1.161
- Center|10-15: n=189, err -0.79, ratio 1.125
- Guard|<10: n=186, err -0.29, ratio 1.088
- Center|<10: n=128, err -1.33, ratio 1.431
- Center|20-30: n=80, err -0.56, ratio 1.041
## Bias by position x season-start price tier (after all corrections)
- Guard|9-13: n=517, err -0.47, ratio 1.051
- Guard|6-9: n=515, err +0.50, ratio 0.929
- Forward|6-9: n=426, err +0.09, ratio 0.988
- Forward|9-13: n=381, err -0.23, ratio 1.027
- Center|6-9: n=253, err -0.90, ratio 1.124
- Center|9-13: n=246, err -0.44, ratio 1.061
- Forward|<=6: n=237, err +0.21, ratio 0.945
- Guard|<=6: n=192, err +0.05, ratio 0.986
- Guard|13+: n=141, err -0.53, ratio 1.038
- Center|13+: n=109, err -1.85, ratio 1.141
- Forward|13+: n=107, err -0.28, ratio 1.023
- Center|<=6: n=36, err -1.53, ratio 1.43