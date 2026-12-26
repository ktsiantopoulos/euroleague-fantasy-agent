# Model health

No drift flags.

learn: train R4-R17, hold-out R18, R19
- new core: hold-out MAE R18 5.68, R19 5.75 vs current 5.68, 5.75 (gain +0.00)
→ kept current core
- kept bias layer (8 segment(s)): hold-out mean |bias| 0.37 → 0.57, RMSE +0.051
- kept tier layer (3 segment(s)): hold-out segment |bias| R18 1.59 → 1.83, R19 1.25 → 1.16, RMSE +0.016
- sd scale kept at 1.072 (hold-out 80% band 83%; candidate ×1.058 → 82%)

## Calibration (walk-forward)
- 80% band holds 81% of outcomes (above p90 12%, below p10 7%; n=3646) → sd scale that would make it 80%: ×0.983
## Error attribution
- minutes MAE 4.94 min · share of absolute error from minutes 34%, from rate 66%
- surprise DNPs (projected ≥10 min, played 0): 43 costing 245.2 projected PIR
## Bias by segment (projected − actual PIR per game; ratio = actual/projected)
- Guard|20-30: n=560, err -0.36, ratio 1.032
- Guard|15-20: n=495, err -0.08, ratio 1.009
- Forward|15-20: n=440, err +0.00, ratio 0.999
- Forward|20-30: n=360, err +0.31, ratio 0.972
- Guard|10-15: n=309, err +0.44, ratio 0.909
- Forward|10-15: n=307, err -0.11, ratio 1.019
- Center|15-20: n=284, err -0.95, ratio 1.093
- Forward|<10: n=223, err -0.39, ratio 1.14
- Center|10-15: n=223, err -0.78, ratio 1.126
- Guard|<10: n=214, err -0.58, ratio 1.174
- Center|<10: n=137, err -1.42, ratio 1.451
- Center|20-30: n=92, err -0.55, ratio 1.04
## Bias by position x season-start price tier (after all corrections)
- Guard|9-13: n=608, err -0.61, ratio 1.067
- Guard|6-9: n=579, err +0.29, ratio 0.959
- Forward|6-9: n=484, err +0.26, ratio 0.965
- Forward|9-13: n=421, err -0.25, ratio 1.029
- Center|6-9: n=291, err -0.91, ratio 1.125
- Center|9-13: n=280, err -0.52, ratio 1.072
- Forward|<=6: n=278, err +0.03, ratio 0.992
- Guard|<=6: n=225, err +0.12, ratio 0.967
- Guard|13+: n=161, err -0.40, ratio 1.029
- Center|13+: n=124, err -1.79, ratio 1.134
- Forward|13+: n=120, err -0.49, ratio 1.039
- Center|<=6: n=41, err -1.35, ratio 1.35