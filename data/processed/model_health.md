# Model health

No drift flags.

learn: train R4-R15, hold-out R16, R17
- new core: hold-out MAE R16 6.04, R17 6.02 vs current 6.04, 6.02 (gain +0.00)
→ kept current core
- kept bias layer (9 segment(s)): hold-out mean |bias| 0.41 → 0.36, RMSE -0.018
→ ADOPTED tier layer (3 segment(s)): hold-out segment |bias| R16 1.15 → 1.02, R17 1.51 → 1.31, RMSE -0.023
- sd scale kept at 1.072 (hold-out 80% band 84%; candidate ×1.063 → 84%)

## Calibration (walk-forward)
- 80% band holds 81% of outcomes (above p90 12%, below p10 7%; n=3125) → sd scale that would make it 80%: ×0.986
## Error attribution
- minutes MAE 4.94 min · share of absolute error from minutes 33%, from rate 67%
- surprise DNPs (projected ≥10 min, played 0): 36 costing 202.5 projected PIR
## Bias by segment (projected − actual PIR per game; ratio = actual/projected)
- Guard|20-30: n=462, err -0.06, ratio 1.006
- Guard|15-20: n=442, err -0.18, ratio 1.021
- Forward|15-20: n=367, err -0.16, ratio 1.02
- Forward|20-30: n=308, err +0.45, ratio 0.959
- Forward|10-15: n=276, err -0.10, ratio 1.017
- Guard|10-15: n=268, err +0.52, ratio 0.892
- Center|15-20: n=243, err -0.90, ratio 1.089
- Forward|<10: n=189, err -0.44, ratio 1.155
- Center|10-15: n=186, err -0.88, ratio 1.138
- Guard|<10: n=182, err -0.26, ratio 1.079
- Center|<10: n=124, err -1.31, ratio 1.421
- Center|20-30: n=77, err -0.67, ratio 1.049
## Bias by position x season-start price tier (after all corrections)
- Guard|9-13: n=518, err -0.48, ratio 1.052
- Guard|6-9: n=500, err +0.57, ratio 0.92
- Forward|6-9: n=419, err +0.17, ratio 0.977
- Forward|9-13: n=372, err -0.37, ratio 1.044
- Center|9-13: n=242, err -0.49, ratio 1.067
- Center|6-9: n=237, err -0.87, ratio 1.121
- Forward|<=6: n=232, err +0.24, ratio 0.935
- Guard|<=6: n=191, err +0.03, ratio 0.992
- Guard|13+: n=139, err -0.57, ratio 1.041
- Center|13+: n=107, err -1.62, ratio 1.124
- Forward|13+: n=104, err -0.29, ratio 1.023
- Center|<=6: n=33, err -1.53, ratio 1.44