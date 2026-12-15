# Model health

No drift flags.

learn: train R4-R14, hold-out R15, R16
- new core: hold-out MAE R15 5.87, R16 6.04 vs current 5.87, 6.04 (gain +0.00)
→ kept current core
- kept bias layer (9 segment(s)): hold-out mean |bias| 0.28 → 0.29, RMSE -0.028
- kept tier layer (3 segment(s)): hold-out segment |bias| R15 1.08 → 1.09, R16 1.15 → 1.14, RMSE +0.005
- sd scale kept at 1.072 (hold-out 80% band 84%; candidate ×1.072 → 84%)

## Calibration (walk-forward)
- 80% band holds 81% of outcomes (above p90 12%, below p10 8%; n=2962) → sd scale that would make it 80%: ×0.992
## Error attribution
- minutes MAE 4.95 min · share of absolute error from minutes 34%, from rate 66%
- surprise DNPs (projected ≥10 min, played 0): 34 costing 200.2 projected PIR
## Bias by segment (projected − actual PIR per game; ratio = actual/projected)
- Guard|20-30: n=433, err +0.10, ratio 0.991
- Guard|15-20: n=426, err +0.18, ratio 0.98
- Forward|15-20: n=348, err -0.03, ratio 1.003
- Forward|20-30: n=294, err +0.74, ratio 0.933
- Forward|10-15: n=264, err -0.03, ratio 1.005
- Guard|10-15: n=255, err +0.69, ratio 0.861
- Center|15-20: n=228, err -0.64, ratio 1.062
- Forward|<10: n=177, err -0.56, ratio 1.192
- Center|10-15: n=175, err -0.78, ratio 1.12
- Guard|<10: n=169, err -0.21, ratio 1.063
- Center|<10: n=120, err -1.26, ratio 1.391
- Center|20-30: n=72, err -0.48, ratio 1.035
## Bias by position x season-start price tier (after all corrections)
- Guard|9-13: n=492, err -0.20, ratio 1.021
- Guard|6-9: n=478, err +0.78, ratio 0.893
- Forward|6-9: n=400, err +0.38, ratio 0.951
- Forward|9-13: n=353, err -0.21, ratio 1.024
- Center|9-13: n=230, err -0.31, ratio 1.042
- Center|6-9: n=222, err -0.74, ratio 1.101
- Forward|<=6: n=218, err +0.18, ratio 0.953
- Guard|<=6: n=176, err +0.16, ratio 0.958
- Guard|13+: n=131, err -0.50, ratio 1.036
- Center|13+: n=101, err -1.41, ratio 1.107
- Forward|13+: n=100, err -0.22, ratio 1.017
- Center|<=6: n=32, err -1.51, ratio 1.431