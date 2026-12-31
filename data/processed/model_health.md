# Model health

No drift flags.

learn: train R4-R18, hold-out R19, R20
- new core: hold-out MAE R19 5.51, R20 5.81 vs current 5.51, 5.81 (gain +0.00)
→ kept current core
- kept bias layer (6 segment(s)): hold-out mean |bias| 0.21 → 0.18, RMSE +0.021
- kept tier layer (3 segment(s)): hold-out segment |bias| R19 1.07 → 1.12, R20 1.06 → 1.09, RMSE +0.007
- sd scale kept at 1.051 (hold-out 80% band 80%; candidate ×1.053 → 80%)

## Calibration (walk-forward)
- 80% band holds 80% of outcomes (above p90 12%, below p10 8%; n=3905) → sd scale that would make it 80%: ×1.002
## Error attribution
- minutes MAE 4.74 min · share of absolute error from minutes 31%, from rate 69%
- surprise DNPs (projected ≥10 min, played 0): 60 costing 339.9 projected PIR
## Bias by segment (projected − actual PIR per game; ratio = actual/projected)
- Guard|20-30: n=752, err +0.35, ratio 0.97
- Guard|15-20: n=471, err -0.46, ratio 1.064
- Forward|20-30: n=469, err +0.50, ratio 0.955
- Forward|15-20: n=461, err -0.18, ratio 1.025
- Forward|10-15: n=304, err -0.37, ratio 1.08
- Center|15-20: n=288, err +0.14, ratio 0.986
- Guard|10-15: n=284, err +0.31, ratio 0.931
- Center|10-15: n=233, err -0.43, ratio 1.065
- Forward|<10: n=188, err -0.75, ratio 1.353
- Guard|<10: n=179, err -0.74, ratio 1.343
- Center|20-30: n=158, err +0.85, ratio 0.943
- Center|<10: n=109, err +0.09, ratio 0.97
## Bias by position x season-start price tier (after all corrections)
- Guard|9-13: n=648, err -0.35, ratio 1.037
- Guard|6-9: n=617, err +0.25, ratio 0.965
- Forward|6-9: n=515, err +0.03, ratio 0.996
- Forward|9-13: n=445, err -0.19, ratio 1.022
- Center|6-9: n=312, err -0.18, ratio 1.022
- Forward|<=6: n=306, err -0.05, ratio 1.015
- Center|9-13: n=301, err +0.55, ratio 0.933
- Guard|<=6: n=248, err -0.03, ratio 1.008
- Guard|13+: n=171, err +0.53, ratio 0.964
- Center|13+: n=132, err -0.15, ratio 1.01
- Forward|13+: n=126, err -0.38, ratio 1.029
- Center|<=6: n=45, err -0.09, ratio 1.019