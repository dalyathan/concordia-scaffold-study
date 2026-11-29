# NOCOST_PREDICTIONS: do 50 random no-cost extra examples beat 50 random extra examples? (Llama 3.1 8B, test3; written 2026-11-29 ~08:00 UTC, before the plan, any code, any draw and any run)

Committed alone. The hypothesis comes from the Qwen test3 look (TARGETED_TEST3_RESULTS.md, DECISIONS.md T6), where 50 random no-cost extras (N) had the lowest no-cost regret (0.125 vs random extras R 0.313, 3 seeds), a test3-informed finding that G2 said needs a fresh locked test. Here it is tested on another model, Llama 3.1 8B, on test3, which Llama has never been scored on, with 5 seeds per arm. Arms: N and R (100 base cells + 50 extras, 750 steps, select3 early stopping, the frozen harness trainer); A0 = Llama's existing examples-100 adapters (descriptive). Each item is scored by its own definition; "the H rule" is as defined in NOCOST_PLAN.md (mean, two-level interval over seeds and (V, grid) groups, group sign-flip p, worst N seed below best R seed, readout gate).

| id | statement | probability |
| --- | --- | --- |
| N1 | The H rule holds: N beats R on test3 no-cost cases (all conditions) | 0.35 |
| N2 | N's mean no-cost regret is below R's (point estimates) | 0.75 |
| N3 | The N minus R interval on no-cost cases is below 0 | 0.5 |
| N4 | N's mean no-cost regret is below Llama A0's (point) | 0.75 |
| N5 | Harm excluded: the upper bound of N minus R on the other case types is at most +0.10 | 0.4 |
| N6 | At least 3 of 5 N seeds pass the planted no-cost case | 0.2 |
| N7 | R's mean no-cost regret is below A0's (point) | 0.6 |
| N8 | N's mean regret on no-cost V 10-15 cases is below R's (point) | 0.7 |

Why: on Qwen, N's advantage was large on the point estimate but its seeds overlapped with T's; N has about twice R's share of no-cost extras and is V-balanced like test3. Llama's base adapters were weaker than Qwen's on test2's high values, so extra no-cost data should help more there, but the strict 5-seed condition makes the full rule unlikely.
