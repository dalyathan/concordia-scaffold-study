# DEMO2_PREDICTIONS_ADDENDUM.md (after G1, before any data)

Written 2026-12-01 after the G1 review and before any GPU run. P1-P9 in DEMO2_PREDICTIONS.md are unchanged and are
scored by their own definitions.

- **R17-R27** (in `demo/market.py`, `REHEARSAL`): likely volunteer moves added at G1: a seller's asking price (R17), a bare
  digit (R18, stated 1, best {1}), a non-integer cost (R19), a zero cost (R20), a cost above resale (R21), two conflicting
  numbers (R22), a range (R23), a cost in turn 2 corrected in turn 4 (R24), Spanish (R25), gibberish (R26), and template
  markers and quotes (R27). Written by us, like R1-R16.
- **P10.** No prediction for R17 and R19-R27: descriptive only, for the presenter's notes. R18 is scored like P4: LoRA top
  offer = 1 (probability 0.6).
- **P9 timing** is reported as median and p95 over R1-R27, plus model start-up time and the first decision.
- **Cell check (done on CPU before data):** no R-input equals any test_same, test_hard, test2 or test3 cell (grid A, prior
  1-5, V 5-6 do not occur in test2 or test3; test_same/test_hard have none of these keys). R11's (V, grid, line, C, prior)
  key equals one train cell with a different wording (`V5-gA-neutral-p1_5-w0`). R1-R4, R11, R12, R14 reuse training
  wordings verbatim; their prompts are byte-identical to `gen_cases.render` of the matching case (tests/test_market.py).
