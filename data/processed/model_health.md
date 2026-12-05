# Model health

No drift flags.

learn: train R4-R13, hold-out R14, R15
- new core: hold-out MAE R14 6.21, R15 5.89 vs current 6.21, 5.89 (gain +0.00)
→ kept current core
- kept bias layer (9 segment(s)): hold-out mean |bias| 0.36 → 0.31, RMSE +0.019
→ ADOPTED tier layer (3 segment(s)): hold-out segment |bias| R14 0.66 → 0.47, R15 1.14 → 1.09, RMSE -0.023
- sd scale kept at 1.096 (hold-out 80% band 85%; candidate ×1.081 → 84%)

## Calibration (walk-forward)
- 80% band holds 81% of outcomes (above p90 12%, below p10 7%; n=2729) → sd scale that would make it 80%: ×0.973
## Error attribution
- minutes MAE 5.0 min · share of absolute error from minutes 34%, from rate 66%
- surprise DNPs (projected ≥10 min, played 0): 31 costing 185.8 projected PIR
## Bias by segment (projected − actual PIR per game; ratio = actual/projected)
- Guard|15-20: n=397, err +0.21, ratio 0.976
- Guard|20-30: n=395, err +0.09, ratio 0.992
- Forward|15-20: n=316, err +0.18, ratio 0.978
- Forward|20-30: n=272, err +0.80, ratio 0.929
- Forward|10-15: n=250, err -0.10, ratio 1.016
- Guard|10-15: n=233, err +0.42, ratio 0.915
- Center|15-20: n=204, err -0.82, ratio 1.08
- Forward|<10: n=167, err -0.56, ratio 1.19
- Center|10-15: n=163, err -0.76, ratio 1.117
- Guard|<10: n=156, err -0.37, ratio 1.107
- Center|<10: n=109, err -1.15, ratio 1.35
- Center|20-30: n=66, err -0.35, ratio 1.025
## Bias by position x season-start price tier (after all corrections)
- Guard|9-13: n=459, err -0.19, ratio 1.02
- Guard|6-9: n=442, err +0.73, ratio 0.9
- Forward|6-9: n=371, err +0.39, ratio 0.95
- Forward|9-13: n=327, err -0.13, ratio 1.015
- Center|6-9: n=211, err -0.97, ratio 1.131
- Center|9-13: n=210, err -0.50, ratio 1.067
- Forward|<=6: n=202, err +0.18, ratio 0.953
- Guard|<=6: n=160, err +0.02, ratio 0.995
- Guard|13+: n=120, err -0.66, ratio 1.048
- Center|13+: n=93, err -1.27, ratio 1.097
- Forward|13+: n=93, err +0.09, ratio 0.993
- Center|<=6: n=28, err -0.50, ratio 1.147