# QWEN32B_PREDICTIONS: Qwen 2.5 32B Instruct on the tune cells (written 2026-11-29 ~21:00 UTC, before any 32B plan, code or run)

Committed alone. Model: Qwen/Qwen2.5-32B-Instruct (Apache 2.0, ungated; hub main sha 5ede1c97bbab6ce5cda5812749b4c0bdf79b18dd on 2026-11-29). Inputs: the Qwen 2.5 7B tune table (QWEN_RESULTS.md: plain 1.666, worse than uniform 1.260; written rule 0.753; wrong rule 0.515; examples-100 0.063; examples-25 0.044; prefix "Answer: (" needed), the Gemma 2 27B table (plain 0.530, examples-100 0.053) and the other models. Same cells, arms and recipe; soft regret in coins on the 42 tune cells (84 cases); forced-choice letter. Scored later by each item's own definition (Qwen precedence for ranges; a Brier term on every stated event). The 32B runs on the 80 GB A100 (not the A40), so it compares with the A40 models on means only, labelled. Weights are about 65 GB in bf16 (no quantisation); a memory smoke comes first.

| id | statement | probability |
| --- | --- | --- |
| Q32-1 | The readout needs the assistant prefix (unprefixed train-probe mass < 0.95) | 0.85 |
| Q32-2 | plain tune soft regret in 0.40-1.30 | 0.65 |
| Q32-3 | plain 32B better than plain Qwen 2.5 7B (1.666) | 0.85 |
| Q32-4 | the written rule lowers regret (written minus plain interval below 0) | 0.5 |
| Q32-5 | the wrong rule lowers regret at least as much as the written rule (point estimates) | 0.4 |
| Q32-6 | examples-100, 3-seed mean in 0.01-0.10 | 0.7 |
| Q32-7 | every examples-100 seed below plain | 0.9 |
| Q32-8 | examples-100 fail the planted no-cost case in at least 2 of 3 seeds | 0.6 |
| Q32-9 | scrambled N=100 at least 0.15 worse than examples-100 | 0.8 |
| Q32-10 | the 32B training run fits in 80 GB without quantisation (memory smoke completes an epoch's steps) | 0.7 |
| Q32-11 | examples-100 seed spread (max minus min) at most 0.05 | 0.5 |

Why: the 7B Qwen was badly off the answer format and worse than guessing, and the family's prompt gains were mixed (the wrong rule helped about as much as the written rule); a 32B should be clearly better as plain but is the same family and tokenizer, so the prefix need should carry over. LoRA reached near the floor on every model so far, and the planted no-cost failure appeared on all of them, but Qwen's own planted record is uncertain, hence 0.6. Seed spread was 0.009-0.141 on the 27B, so a tight spread is a coin flip. Memory is the main unknown: 65 GB of weights plus LoRA training state and activations with gradient checkpointing and short prompts should just fit.
