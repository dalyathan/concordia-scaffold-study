# G2 test3 result: Opus (packet /tmp/gate_G2_5f295891)

**Verdict: partly justified.** The frozen sentence follows from the frozen rules. Readings 2b and 2c and next step 3 claim more than the evidence supports. Checked: arm means match seeds; T−R −0.085, T−N +0.103; slices add up; Brier 1.7775/8 = 0.222; rule outcome "neither"; H2 fails both ways (upper 0.154, 0.141).

1. Reading 2b is partly wrong: R−A0 is −0.120 [−0.311, 0.070]; A0 comparisons are descriptive and unmatched; H3 also holds for A0, so it says nothing about the extra cells. Fix: "T and N had lower no-cost regret than A0; R's interval includes 0. All four adapter arms beat always-cheapest (H3)."
2. Step 3 is not supported: N over T fails the plan's own seed test (T s0 0.155 < N s1 0.168); N−R is confounded (N 50 no-cost extras vs R about 18; N V-balanced like test3); N still fails the planted no-cost case in every seed (0.49, 0.63, 0.72); new-key no-cost cells were not tested; the idea is test3-informed. Fix: a hypothesis for a new pre-registered experiment with "N beats R and A0" primary, plus dose arms (N25, N50).
3. Reading 2c is confounded with V band (T's yes cells are mostly V 10-15). The table's n and means are pooled over seed x case, not "mean over seeds". Check: split yes/no within V band, compare T−A0 on the same cells.
4. Selective readings: T had the lowest below-cost regret (0.172 vs 0.237, 0.239), where its rule put weight; and the worst at-or-above (0.066 vs 0.017, 0.006). Add both; scope step 3 to one targeting rule from one Claude call.
5. The permutation p is conditional on the nine adapters; say so or replace it with a seed-level test.
6. Unchecked alternatives (CPU): label agreement by arm and the oracle-label trigger; composition counts computed from the draws (the composition note is static text in test3_report.py); best epoch per run.

Code: none that changes the result. Minor: verify() checks hashes only for records with a model; per_seed() unused; the extras heading says mean over seeds but values are pooled; static composition note.

Before any further look: mark test3 used for Qwen; pre-register the new primary contrast, success rule, wording and readout gate; >= 5 seeds with a seed-variance test; label-agreement and oracle-label gates with thresholds; freeze code and data; decide scope for other models.
