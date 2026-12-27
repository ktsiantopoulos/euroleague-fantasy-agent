# Model health

No drift flags.

learn: train R4-R17, hold-out R18, R19
- new core: hold-out MAE R18 5.88, R19 5.51 vs current 5.88, 5.51 (gain +0.00)
→ kept current core
- kept bias layer (9 segment(s)): hold-out mean |bias| 0.53 → 0.65, RMSE +0.036
- kept tier layer (3 segment(s)): hold-out segment |bias| R18 1.51 → 1.71, R19 1.07 → 0.99, RMSE +0.026
- sd scale kept at 1.051 (hold-out 80% band 82%; candidate ×1.057 → 82%)

## Calibration (walk-forward)
- 80% band holds 80% of outcomes (above p90 12%, below p10 8%; n=3670) → sd scale that would make it 80%: ×1.0
## Error attribution
- minutes MAE 4.74 min · share of absolute error from minutes 31%, from rate 69%
- surprise DNPs (projected ≥10 min, played 0): 55 costing 304.8 projected PIR
## Bias by segment (projected − actual PIR per game; ratio = actual/projected)
- Guard|20-30: n=705, err +0.34, ratio 0.97
- Forward|20-30: n=447, err +0.59, ratio 0.947
- Guard|15-20: n=447, err -0.50, ratio 1.069
- Forward|15-20: n=428, err -0.21, ratio 1.028
- Forward|10-15: n=289, err -0.40, ratio 1.086
- Center|15-20: n=268, err +0.10, ratio 0.99
- Guard|10-15: n=264, err +0.54, ratio 0.881
- Center|10-15: n=221, err -0.42, ratio 1.064
- Forward|<10: n=172, err -0.94, ratio 1.432
- Guard|<10: n=169, err -0.86, ratio 1.39
- Center|20-30: n=150, err +0.78, ratio 0.947
- Center|<10: n=102, err +0.02, ratio 0.993
## Bias by position x season-start price tier (after all corrections)
- Guard|9-13: n=609, err -0.39, ratio 1.042
- Guard|6-9: n=582, err +0.33, ratio 0.954
- Forward|6-9: n=484, err +0.03, ratio 0.995
- Forward|9-13: n=421, err -0.25, ratio 1.029
- Center|6-9: n=294, err -0.10, ratio 1.012
- Center|9-13: n=283, err +0.49, ratio 0.94
- Forward|<=6: n=282, err -0.10, ratio 1.028
- Guard|<=6: n=231, err +0.07, ratio 0.98
- Guard|13+: n=161, err +0.40, ratio 0.973
- Center|13+: n=124, err -0.36, ratio 1.024
- Forward|13+: n=120, err -0.14, ratio 1.011
- Center|<=6: n=42, err -0.20, ratio 1.042