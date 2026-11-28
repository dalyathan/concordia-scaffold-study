# G2 test3 result: Sonnet (packet /tmp/gate_G2_5f295891)

**Verdict: partly justified.** The frozen sentence and the "harm not excluded" clause follow from the report. Readings 2b and 2c are not supported as written; next step 3 goes beyond the evidence.

1. Next step 3 is post hoc and confounded. N < T was never pre-registered; T−N [0.005, 0.219] barely clears 0 and the seeds overlap (T best 0.155 < N s1 0.168). The permutation p (0.0001) is conditional on the adapters and ignores seed and draw variance. N has about 2x the no-cost extras of T and is V-balanced like test3; T concentrated on V 10-15 and spread about half its cells onto below-cost. Fix: call it a hypothesis for a new locked set (test4, >= 5 seeds, a no-cost-only targeted arm T', an N' arm weighted to V 10-15); drop "do not repeat targeting" in favour of a revised rule that fixes the no-cost count.
2. Reading 2c is confounded: the extras stratum proxies high V, hard for every arm; R shows yes > no too, N the reverse. Cheapest check: T−A0 and T−N within the yes/no strata, or stratify by V band x grid; else drop 2c.
3. Reading 2b is mislabelled and partly false: H3 is against always-cheapest, not A0; R−A0 is −0.120 [−0.311, 0.070]; A0 is not matched (100 cells / 500 steps vs 150 / 750; select_B vs select3). The planted no-cost case still fails for almost every adapter (only T s2 passes, 0.91). Fix: only T and N shown below A0, note the confound, report the planted failure next to any "fix" claim.
4. Label agreement by arm and the selected epochs are not in the packet; T's labels sit on hard cells. Check: report agreement by arm and type, and the selected epochs; consider the oracle-label run.
5. Seed variance (T 0.155-0.332) exceeds the effects; descriptive contrasts have no multiplicity adjustment. Report seed ranges, not the permutation p; add seeds.
6. Code: no bug that changes the result. Limitations: the group sign-flip is anti-conservative (item 1); the interval is not exactly centred on the case-weighted estimate; the extras stratum matches on (V, grid) only.

Before any further look: test3 is spent; freeze direction and primary comparison (N vs T, N vs R); composition-matched arms; a matched A0 or drop it; >= 5 seeds and a seed-level test; the planted-case criterion; a larger early-stopping set; the label policy; the wording per outcome.
