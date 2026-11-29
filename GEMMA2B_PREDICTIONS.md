# GEMMA2B_PREDICTIONS: Gemma 2 2B Instruct on the tune cells, written 2026-11-29 before any Gemma 2B plan, code change or run

Committed alone, before GEMMA2B_PLAN.md and before any Gemma 2B output exists. Inputs: the four-model tune table (MISTRAL_RESULTS.md), the test looks so far, and the Gemma 2 9B results (same family, same tokenizer and chat template, about 4x the parameters). Same task, cells, arms and recipe as Mistral; soft regret in coins on the 42 tune cells (84 cases), forced-choice letter. Each prediction is scored later by its own definition, with the Qwen precedence for ranges (UNCLEAR whenever the 95% interval contains a range edge, else HELD inside, else FAILED) and a Brier term on each stated event.

The question this model adds is size: Gemma 2 2B against Gemma 2 9B, same family, same recipe.

| id | quantity | predicted | probability |
| --- | --- | --- | --- |
| S1 | The readout needs an assistant prefix (unprefixed bare-letter mass < 0.95 on the 20 train probe cases) | - | 0.25 |
| S2 | plain tune soft regret | 0.8-1.6 | 0.7 |
| S3 | plain is worse than Gemma 2 9B plain (0.657) by at least 0.15 | - | 0.75 |
| S4 | plain is worse than uniform guessing (1.26) | - | 0.35 |
| S5 | the written rule lowers regret (written minus plain interval below 0) | - | 0.6 |
| S6 | the wrong rule lowers regret at least as much as the written rule (point estimates) | - | 0.5 |
| S7 | examples-100, 3-seed mean | 0.03-0.20 | 0.75 |
| S8 | every examples-100 seed below plain | - | 0.95 |
| S9 | examples-100 mean is higher (worse) than Gemma 2 9B's (0.032) | - | 0.75 |
| S10 | scrambled N=100 at least 0.15 worse than examples-100 | - | 0.9 |
| S11 | cheapest-label N=100 within 0.01 of always-cheapest (0.429) | - | 0.85 |
| S12 | examples-100 fail the planted no-cost case in at least 2 of 3 seeds | - | 0.75 |
| S13 | examples-25 within 0.05 of the examples-100 mean | - | 0.5 |
| S14 | plain free-answer agreement with the forced letter below 0.70 | - | 0.65 |

Why: the 9B's unprefixed readout was clean (mass >= 0.99) and the 2B shares its template and tokenizer, so a prefix is unlikely (S1). Smaller models usually reason worse about stated versus hidden costs, so plain should sit between the 9B and uniform guessing (S2, S3). Prompts helped the 9B most of all models; a 2B may follow instructions less well (S5). On every model so far, LoRA on Claude's examples brought regret near 0.03-0.06; a 2B has less capacity, so somewhat higher, but still far below plain (S7-S9). The planted no-cost failure has appeared on all four models (S12).
