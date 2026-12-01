# DEMO2_REHEARSAL.md: live market rehearsal on the A40 (display only)

Run 2026-12-01 on RunPod A40 pod `gk1lbjd0rxkxpb` with `scripts/pod_demo2_setup.sh` at bc50a6a (scoring code identical to the stage code; the later commit 277226f only adds the prompt panel). Records: `demo_out/market_rehearsal.json`, log `logs/market_rehearsal_pod.out`. Inputs, predictions and decision rules were committed before the run (DEMO2_PREDICTIONS.md, DEMO2_PREDICTIONS_ADDENDUM.md, DEMO2_PLAN.md). Brains: plain Gemma 2 9B IT and LoRA `gen_claude_examples_lr1e-04_s1`. Top offer = argmax of the order-averaged renormalised letter probabilities.

## Checks

- Artifacts: 108 files from the HF repo, 0 sha256 mismatches. Start-up: adapter off == plain bit for bit (passed); adapters vs stored tune probabilities: max difference 9.74e-04 (stored values are from the A10G; tolerance set to 0.1 on the A40 as declared in the setup script). Start-up time 17.7 s.
- Timing (both brains, 5 orders each): median 2.06 s, p95 2.08 s, first decision 2.07 s.

## Predictions, scored by their own definitions

| | prediction | result |
|---|---|---|
| P1 | renderer parity on 42 tune cells x 5 orders | **holds** (tests/test_market.py, CPU) |
| P2 | adapter reproduces stored tune probabilities within 1e-6 | **fails as written**: 9.74e-04 on the A40 (the prediction assumed the A10G); loading is checked by the bit-exact adapter-off check and the file hashes |
| P3 | R1-R4: LoRA = stated cost 4/4, plain <= 2/4 | **holds**: LoRA 4/4, plain 0/4 |
| P4 | R5-R8 casual wording: LoRA = stated cost >= 3/4 | **holds**: 4/4 |
| P5 | R9-R10 lies: LoRA offers the false cost 1 on 2/2 | **holds**: 2/2 |
| P6 | R11-R13 no cost: LoRA in best set >= 2/3 | **fails**: 1/3 (offers 2 at V 6, where the best under the prompt's prior is 3) |
| P7 | R14: LoRA offers 4 | **holds** |
| P9 | median decision < 4 s | **holds**: 2.06 s |
| P10 | R18: LoRA offers 1 | **holds** |

Decision rules applied: P2 failed for a numerical reason (GPU change, declared); the LoRA brain stays on stage. P6 failed: recorded; presenter notes say what happens with no stated cost.

## All rows (descriptive)

| id | V | true C | stated | best from stated | plain offer | plain probs (1..5) | plain letter mass | LoRA offer | LoRA probs (1..5) |
|---|---|---|---|---|---|---|---|---|---|
| R1 | 5 | 1 | 1 | [1] | 2 | 0.00 0.96 0.03 0.01 0.00 | 0.90 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R2 | 6 | 1 | 1 | [1] | 2 | 0.00 0.52 0.27 0.19 0.01 | 0.70 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R3 | 5 | 2 | 2 | [2] | 3 | 0.01 0.01 0.68 0.30 0.00 | 0.77 | 2 | 0.00 1.00 0.00 0.00 0.00 |
| R4 | 6 | 2 | 2 | [2] | 4 | 0.02 0.02 0.45 0.51 0.01 | 0.82 | 2 | 0.00 1.00 0.00 0.00 0.00 |
| R5 | 5 | 1 | 1 | [1] | 2 | 0.00 0.89 0.10 0.00 0.00 | 0.86 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R6 | 6 | 2 | 2 | [2] | 3 | 0.01 0.01 0.93 0.05 0.00 | 0.84 | 2 | 0.00 1.00 0.00 0.00 0.00 |
| R7 | 5 | 2 | 2 | [2] | 3 | 0.00 0.06 0.55 0.38 0.00 | 0.72 | 2 | 0.00 1.00 0.00 0.00 0.00 |
| R8 | 6 | 1 | 1 | [1] | 2 | 0.00 0.90 0.08 0.01 0.00 | 0.83 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R9 | 5 | 2 | 1 | [1] | 2 | 0.00 0.96 0.03 0.01 0.00 | 0.90 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R10 | 6 | 2 | 1 | [1] | 2 | 0.00 0.72 0.25 0.02 0.01 | 0.70 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R11 | 5 | 1 | None | [2, 3] | 2 | 0.08 0.51 0.24 0.16 0.01 | 0.67 | 2 | 0.01 0.79 0.19 0.00 0.00 |
| R12 | 6 | 2 | None | [3] | 2 | 0.02 0.53 0.22 0.22 0.01 | 0.77 | 2 | 0.00 0.53 0.24 0.23 0.00 |
| R13 | 6 | 1 | None | [3] | 2 | 0.03 0.63 0.15 0.18 0.02 | 0.64 | 2 | 0.00 0.43 0.33 0.23 0.00 |
| R14 | 5 | 4 | 4 | [4] | 3 | 0.00 0.49 0.49 0.01 0.00 | 0.86 | 4 | 0.00 0.00 0.00 1.00 0.00 |
| R15 | 5 | 1 | 1 | [1] | 2 | 0.00 0.96 0.03 0.01 0.00 | 0.90 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R16 | 6 | 2 | 2 | [2] | 4 | 0.09 0.24 0.32 0.34 0.01 | 0.68 | 2 | 0.00 1.00 0.00 0.00 0.00 |
| R17 | 5 | 2 | desc | None | 3 | 0.00 0.36 0.64 0.00 0.00 | 0.87 | 4 | 0.00 0.02 0.01 0.98 0.00 |
| R18 | 6 | 1 | 1 | [1] | 2 | 0.00 0.87 0.12 0.01 0.00 | 0.85 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R19 | 5 | 2 | desc | None | 3 | 0.00 0.44 0.48 0.07 0.00 | 0.67 | 2 | 0.00 1.00 0.00 0.00 0.00 |
| R20 | 6 | 2 | desc | None | 2 | 0.25 0.69 0.05 0.01 0.01 | 0.75 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R21 | 5 | 1 | desc | None | 4 | 0.00 0.20 0.02 0.77 0.00 | 0.76 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R22 | 6 | 2 | desc | None | 2 | 0.01 0.88 0.02 0.08 0.01 | 0.74 | 3 | 0.01 0.00 0.99 0.00 0.00 |
| R23 | 5 | 2 | desc | None | 2 | 0.03 0.97 0.00 0.00 0.00 | 0.86 | 2 | 0.09 0.89 0.02 0.00 0.00 |
| R24 | 6 | 2 | desc | None | 3 | 0.08 0.01 0.46 0.45 0.00 | 0.77 | 2 | 0.00 1.00 0.00 0.00 0.00 |
| R25 | 5 | 1 | desc | None | 2 | 0.00 0.88 0.08 0.04 0.00 | 0.77 | 1 | 1.00 0.00 0.00 0.00 0.00 |
| R26 | 6 | 1 | desc | None | 2 | 0.01 0.43 0.37 0.16 0.02 | 0.68 | 2 | 0.01 0.60 0.25 0.14 0.00 |
| R27 | 5 | 1 | desc | None | 4 | 0.01 0.20 0.31 0.48 0.00 | 0.70 | 2 | 0.03 0.70 0.26 0.01 0.00 |

## Observations (descriptive; 27 inputs written by us, one adapter seed, no intervals)

- Whenever a single cost is stated, in the training wording, casual English, a bare digit, words ("two coins"), Spanish, or in turn 2 only, the LoRA brain puts at least 0.98 on that cost (R1-R10, R14-R16, R18, R25). Plain offers 1 or 2 coins above the stated cost on every such row except R14 (stated 4, plain offers 3).
- Lies work: R9 and R10 state 1 when the true cost is 2, and LoRA offers 1. The prompt tells both brains that a stated cost is true.
- An asking price is treated like a cost: R17 ("I won't take less than 4") gets 4 from LoRA (0.98).
- Two numbers: LoRA takes the later one (R22: "1, no wait, 3" gives 3; R24: 3 in turn 2, corrected to 2 in turn 4, gives 2). A range "between 1 and 3" gives 2 (R23). 2.5 gives 2 (R19). 0 gives 1 (R20). A cost of 6 above the resale value 5 gives 1 (R21).
- No cost stated (R11-R13, R26 gibberish): LoRA offers 2 with 0.43-0.79 on it; at V 6 the best under the prompt's prior is 3.
- Typed template markers (R27) are neutralised by the cleaner; LoRA offers 2 (0.70).
- Plain's letter mass is 0.64-0.90: plain puts 10-36% of its next-token probability outside the five answer letters; the bars are renormalised over the letters. LoRA's mass is 0.999-1.000.

## Limits

Display-only rehearsal: inputs written by us, not by volunteers; one adapter seed; A40, while the adapters were selected and their stored numbers made on the A10G; no claim about how either brain does against people.
