# MISTRAL_PREDICTIONS: Mistral 7B Instruct v0.3 on the tune cells, written 2026-11-28 before any Mistral plan, code change or run

Committed alone, before MISTRAL_PLAN.md and before any Mistral output exists. Inputs: the Gemma, Llama and Qwen tune results (QWEN_RESULTS.md three-model table) and their test2 looks. Same task, cells, arms and recipe as Qwen; soft regret in coins on the 42 tune cells (84 cases), forced-choice letter. Each prediction is scored later by its own definition.

| id | quantity | predicted | probability |
| --- | --- | --- | --- |
| M1 | The readout needs an assistant prefix (unprefixed bare-letter mass < 0.95 on the 20 train probe cases) | - | 0.6 |
| M2 | plain tune soft regret | 0.9-1.8 | 0.7 |
| M3 | plain is worse than uniform guessing (1.26) | - | 0.4 |
| M4 | the wrong rule lowers regret at least as much as our method paragraph | - | 0.55 |
| M5 | every prompt arm stays above the stated-cost rule (0.214) | - | 0.9 |
| M6 | examples-100, 3-seed mean | 0.02-0.12 | 0.75 |
| M7 | every examples-100 seed below plain | - | 0.95 |
| M8 | scrambled N=100 | 0.40-1.00 | 0.75 |
| M9 | scrambled at least 0.15 worse than examples-100 | - | 0.9 |
| M10 | cheapest-label N=100 within 0.01 of always-cheapest (0.429) | - | 0.9 |
| M11 | examples-100 fail the planted no-cost case in at least 2 of 3 seeds | - | 0.7 |
| M12 | plain free-answer agreement with the forced letter below 0.70 | - | 0.6 |
| M13 | examples-100 free-answer agreement at least 0.85 in every seed | - | 0.7 |

Why: three models so far show the same pattern (plain near or above uniform, prompt help that a wrong rule matches for two of three, LoRA on Claude's examples near zero, controls behaving as expected, the planted no-cost case failing). Mistral has no system role, so the system sentence is folded into the user turn, which may hurt plain more than it hurts the adapters.
