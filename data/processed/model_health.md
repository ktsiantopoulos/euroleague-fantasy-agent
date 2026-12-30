# Model health

No drift flags.

learn: train R4-R18, hold-out R19, R20
- new core: hold-out MAE R19 5.51, R20 5.69 vs current 5.51, 5.69 (gain +0.00)
→ kept current core
- kept bias layer (6 segment(s)): hold-out mean |bias| 0.21 → 0.17, RMSE +0.034
- kept tier layer (3 segment(s)): hold-out segment |bias| R19 1.07 → 1.12, R20 1.95 → 1.93, RMSE +0.005
- sd scale kept at 1.051 (hold-out 80% band 80%; candidate ×1.053 → 80%)

## Calibration (walk-forward)
- 80% band holds 80% of outcomes (above p90 12%, below p10 8%; n=3787) → sd scale that would make it 80%: ×1.001
## Error attribution
- minutes MAE 4.75 min · share of absolute error from minutes 31%, from rate 69%
- surprise DNPs (projected ≥10 min, played 0): 58 costing 320.6 projected PIR
## Bias by segment (projected − actual PIR per game; ratio = actual/projected)
- Guard|20-30: n=727, err +0.35, ratio 0.97
- Guard|15-20: n=458, err -0.49, ratio 1.067
- Forward|20-30: n=457, err +0.55, ratio 0.95
- Forward|15-20: n=446, err -0.20, ratio 1.027
- Forward|10-15: n=296, err -0.39, ratio 1.084
- Center|15-20: n=280, err +0.06, ratio 0.994
- Guard|10-15: n=275, err +0.27, ratio 0.94
- Center|10-15: n=225, err -0.35, ratio 1.053
- Forward|<10: n=182, err -0.80, ratio 1.375
- Guard|<10: n=172, err -0.86, ratio 1.391
- Center|20-30: n=154, err +0.94, ratio 0.937
- Center|<10: n=106, err +0.18, ratio 0.941
## Bias by position x season-start price tier (after all corrections)
- Guard|9-13: n=627, err -0.42, ratio 1.045
- Guard|6-9: n=596, err +0.28, ratio 0.961
- Forward|6-9: n=495, err +0.04, ratio 0.994
- Forward|9-13: n=437, err -0.20, ratio 1.023
- Center|6-9: n=303, err -0.13, ratio 1.016
- Forward|<=6: n=297, err -0.08, ratio 1.022
- Center|9-13: n=290, err +0.55, ratio 0.933
- Guard|<=6: n=239, err -0.05, ratio 1.013
- Guard|13+: n=169, err +0.51, ratio 0.966
- Center|13+: n=130, err -0.09, ratio 1.006
- Forward|13+: n=123, err -0.35, ratio 1.027
- Center|<=6: n=44, err -0.08, ratio 1.016