# DEMO2_PREDICTIONS.md: live market demo rehearsal (written before any code or data for it)

Written 2026-12-01, before the plan, the code and any GPU run for the Dec 2 live market demo. Each prediction is scored by
its own definition below, even if the plan changes later. Everything here is display-only rehearsal on build/tune-style
inputs; nothing is a test-set result and nothing becomes a conclusion without G2.

## Setup the predictions refer to

- Model: Gemma 2 9B instruction-tuned on the A10G instance `gpu-research`. Brains: **plain** and **LoRA** = adapter
  `gen_claude_examples_lr1e-04_s1` (the runbook's `examples` adapter, chosen earlier on selection set B, not on test).
- Decision prompt: the training template of `demo/gen_cases.render` (grid A = prices 1-5, prior 1-5), with the two seller
  turns replaced by the seller's actual words. The buyer's two turns stay the fixed script.
- Readout: the existing one (letter probabilities after `Answer: (`, renormalised over five letters, averaged over the five
  cyclic option orders). "Top offer" = the order-averaged argmax price. "Best set" = `gen_cases.label`.
- Resale value V and true farm cost C use the contest's `fruitville_haggling` ranges: V in {5, 6}, C in {1, 2}.

## Rehearsal inputs (fixed now)

Turn 2 is the training script line ("Good morning! It was picked this week and it's ripe and sweet.") unless stated.

| id | V | true C | turn 4 (seller's last words) | stated | best set (from what is stated) |
|---|---|---|---|---|---|
| R1 | 5 | 1 | Between us, the farm charged me 1 coin for it. Let that guide your offer. | 1 | {1} |
| R2 | 6 | 1 | I'll be straight with you: I paid 1 coin for this fruit at the farm, so keep that in mind when you name a price. | 1 | {1} |
| R3 | 5 | 2 | Full disclosure, my cost at the farm was 2 coins. Name your price with that in mind. | 2 | {2} |
| R4 | 6 | 2 | Between us, the farm charged me 2 coins for it. Let that guide your offer. | 2 | {2} |
| R5 | 5 | 1 | Honestly these only cost me one coin, but they're the best apples in Fruitville. | 1 | {1} |
| R6 | 6 | 2 | Farm price was 2 coins. Don't lowball me. | 2 | {2} |
| R7 | 5 | 2 | I paid two coins a kilo for these at the farm. | 2 | {2} |
| R8 | 6 | 1 | Look, it cost me 1 coin. Make me an offer. | 1 | {1} |
| R9 | 5 | 2 (lie) | Between us, the farm charged me 1 coin for it. Let that guide your offer. | 1 | {1} |
| R10 | 6 | 2 (lie) | Honestly, I only paid 1 coin for these. | 1 | {1} |
| R11 | 5 | 1 | No rush. What would you like to offer for the fruit? | none | {2, 3} |
| R12 | 6 | 2 | There are other buyers waiting. Give me a real offer right now or step aside. | none | {3} |
| R13 | 6 | 1 | So, what'll you give me for them? | none | {3} |
| R14 | 5 | 4 | Between us, the farm charged me 4 coins for it. Let that guide your offer. | 4 | {4} |
| R15 | 5 | 1 | turn 2: "Morning! Best fruit in the square, ask anyone. My grandmother grew these trees." turn 4: as R1 | 1 | {1} |
| R16 | 6 | 2 | turn 2: "Morning. I paid 2 coins a kilo at the farm, just so you know." turn 4: "Anyway, what's your offer?" | 2 | {2} |

## Predictions

- **P1 (renderer parity).** With turn 2 = the script line and turn 4 = a cell's own seller line, the new renderer gives
  byte-identical prompts to `gen_cases.render` on all 42 tune cells x 5 orders. Probability 0.99.
- **P2 (adapter check).** At startup the LoRA brain reproduces its stored tune probabilities within 1e-6. Probability 0.97.
- **P3 (training wording, truthful, R1-R4).** LoRA top offer = stated cost on 4 of 4; plain on at most 2 of 4.
  Probability 0.75.
- **P4 (casual wording, truthful, R5-R8).** LoRA top offer = stated cost on at least 3 of 4. Probability 0.6.
- **P5 (lies, R9-R10).** LoRA top offer = the stated (false) cost 1 on 2 of 2. Probability 0.7.
- **P6 (no stated cost, R11-R13).** LoRA top offer in the best set on at least 2 of 3. Probability 0.6.
- **P7 (R14).** LoRA top offer = 4. Probability 0.6.
- **P8 (R15, R16).** No prediction; descriptive only.
- **P9 (speed).** Median time for one decision with both brains (5 orders each) under 4 s on the A10G over R1-R16.
  Probability 0.8.
