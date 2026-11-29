# TEST3M_PREDICTIONS: one test3 look each for Mistral 7B v0.3 and Gemma 2 2B (written 2026-11-29 ~07:20 UTC, before the plan, any code and any test3 score for these models)

Committed alone. test3 (120 locked cells, 240 cases; 60 no-cost, 30 below, 30 at-or-above cells; V 2-15, grids A-F, wordings 0-3) has been scored only for Qwen 2.5 7B (TARGETED_TEST3_RESULTS.md); no Mistral or Gemma 2B output exists on it. Inputs: the Qwen test3 look (A0 = examples-100: all cases 0.330, no-cost 0.433; plain 2.557; stated-cost rule 0.487 all, 0.974 no-cost; scrambled was not in that look), the test2 looks of Llama and Qwen, and the Mistral and Gemma 2B tune results. Each is scored later by its own definition; K-rule outcomes are as defined in TEST3M_PLAN.md (mean, two-level interval over seeds and (V, grid) groups, group sign-flip p, worst examples-100 seed, readout gate).

| id | statement | probability |
| --- | --- | --- |
| P1 | Mistral: K1 holds (examples-100 below plain on all test3 cases) | 0.9 |
| P2 | Mistral: K2 holds (examples-100 below the stated-cost rule on no-cost cases) | 0.65 |
| P3 | Mistral: K3 holds (examples-100 below scrambled N=100 on all cases) | 0.8 |
| P4 | Gemma 2B: K1 holds | 0.85 |
| P5 | Gemma 2B: K2 holds | 0.5 |
| P6 | Gemma 2B: K3 holds | 0.7 |
| P7 | Mistral examples-100 mean regret on all test3 cases is between 0.15 and 0.60 | 0.6 |
| P8 | Gemma 2B examples-100 mean regret on all test3 cases is higher than Mistral's | 0.7 |
| P9 | For both models, examples-100 regret on V 10-15 cases is at least twice that on V 2-9 cases (out-of-family values are harder) | 0.75 |
| P10 | For both models, every examples-100 seed fails the planted no-cost case on test3 | 0.6 |

Why: on every model so far the adapters beat plain by a wide margin on fresh in-family cells, and Qwen's beat plain and the stated-cost rule on test3's no-cost cases. test3 is mostly out of the training ranges (V 10-15, grids D-F, wordings 2-3), where the 2B, with less capacity, should generalise worse.
