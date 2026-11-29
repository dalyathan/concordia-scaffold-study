# NOCOST_PLAN: random no-cost extras vs random extras, on Llama 3.1 8B with test3 as the locked set (branch `gemma2b`; written 2026-11-29 before any run)

Predictions first: NOCOST_PREDICTIONS.md. Origin: the Qwen test3 look, where random no-cost extras (N) had the lowest no-cost regret; G2 (DECISIONS.md T6) called that a test3-informed hypothesis needing a fresh locked test, at least 5 seeds and a seed-level condition. Owner's go for this experiment and its look: DECISIONS.md O1 (conditional on G1 and G3).

**Why Llama and test3.** Only 28 unused no-cost pool cells remain, too few for both new no-cost training draws and a fresh locked no-cost test set (DEMO_STATUS.md, 2026-11-29). test3 has never been scored for Llama, and the Llama recipe and adapters were fixed before any test3 output existed. Testing the Qwen-derived hypothesis on a different model on unseen cells is the cleanest available test. Limitation stated: the hypothesis was formed on test3 (for another model), so a positive result says "the effect replicates on a second model on these cells", not "on new cells".

**Arms (Llama 3.1 8B, lr 1e-4, the Llama recipe and readout, "Answer: (" prefix):**
- **N:** the 100 base cells + 50 no-cost pool3 cells (V-balanced draw), seeds 0-4.
- **R:** the 100 base cells + 50 pool3 cells drawn uniformly, seeds 0-4.
- Both: 150 cells, 750 steps, select3 early stopping (patience 2, epoch 0 a candidate), the targeted experiment's procedure. Draws for seeds 0-2 are exactly the targeted experiment's N and R draws (checked in code); seeds 3-4 are new draws by the same procedure. Draws and labels are pinned by file hash in harness/train_lora_nocost.py (the frozen trainer with one added pin entry; harness/train_lora.py is frozen by the test3 look).
- **Labels:** Claude's labels. 235 of the 287 drawn cells reuse the targeted experiment's labels; 52 new cells were labelled by one fresh Claude instance from the same packet format (reply committed verbatim). Agreement with the payoff rule: 1.0 on every N draw's no-cost cells and on R's no-cost cells, 0.96-1.0 on R's below cells, 0.5-1.0 on R's 1-2 at-or-above cells (demo/gen/nocost_labels_llama31_8b.json). The labels do not favour one arm.
- **A0** (Llama's existing examples-100 adapters, seeds 0-2, select_B) and **plain** are scored in the look as descriptive anchors; A0 differs in cells, steps and selection set, so no rule uses it.

**Crash rule:** NEW_MODEL_RULES rule 12. A run that crashes or diverges is reported, not rerun; the rule then uses the remaining seeds only if at least 4 per arm remain, else the look is not run for this experiment and that is reported.

**Look (scripts/nocost_look.py; freeze demo/gen/nocost_freeze_llama31_8b.json):** the test3m mechanics (freeze by hash, refuse rebuild once records exist, clean tree, pin, all tune preflights before any test3 case, one process per arm, commit per arm, resume, one-look guard). Arms: plain; A0 s0-2; N s0-4; R s0-4 (14). References: the existing model-free test3 records.

**Rule H (primary), N minus R on test3 no-cost cases** (the gate and wording here are superseded by Changes after G1 items 1 and 3 and Changes after G3 below): mean < 0; 95% two-level interval (resampling each arm's seeds, then (V, grid) groups; 10,000 resamples; PCG64 seed 0) below 0; group sign-flip p < 0.05; **the worst N seed mean below the best R seed mean**; readout gate (every N, R, A0 seed and plain with mass >= 0.90 on all test3 cases and on no-cost cases).
**Rule H2 (harm):** N minus R on the other case types (below and at-or-above): the interval's upper bound <= +0.10.

**Wording (superseded by Changes after G1 item 1 and Changes after G3 item 3):**
- H holds: "on Llama 3.1 8B, 50 random no-cost extra examples reduced no-cost regret on test3 more than 50 random extra examples"; fails: "on Llama 3.1 8B, 50 random no-cost extra examples were not shown to reduce no-cost regret on test3 more than 50 random extra examples"; gate fails: "not concluded".
- H2 holds: "harm above 0.10 coins on the other case types is excluded"; fails: "harm above 0.10 coins on the other case types is not excluded".
- A rule can fail on one seed or on the interval alone; the report lists which condition failed. "Not shown" means not established.

**Descriptive:** by type, V band and grid; N and R against A0 and plain; per-seed means; label agreement by arm; the planted cases per seed; the extras stratum (is a test3 cell's (V, grid) among the run's extras?); Qwen's test3 N and R beside it (another model; no test).

**Report:** tools/nocost_report.py (imports the frozen tools/test3_report.py statistics), tested on stand-in records in a scratch folder before the look; frozen in the freeze.

**GPU:** 10 runs at about 0.44 GPU-h (Llama, 750 steps) = 4.4, plus the plain select3 record; look about 1.2 GPU-h (14 arms). Total about 5.7 GPU-h, about $3.40. Budget stop for new runs: 6 GPU-h of this experiment's records. Gates: G1 Sonnet + Opus (over 3 GPU-h); G3 Sonnet + Opus before the look.

## Changes after G1 (Sonnet + Opus, both go-with-changes; DECISIONS.md O3; before any run)

1. **What the contrast is.** N is all no-cost and V-balanced; R is uniform over the pool (19-25 no-cost cells per draw, more below-cost cells, a heavier V 10-15 share). H therefore compares two draws, not "no-cost content" alone. The H wording becomes "50 V-balanced random no-cost extra examples ... more than 50 uniformly drawn extra examples ... on test3's cells". H is also reported by V band, on the fresh draws (seeds 3-4) alone, and H2 by type, all descriptive. A V-balanced random arm (2.2 GPU-h) is not added tonight; the confound is named in every conclusion.
2. **Divergence, defined now (applied from the records, not by looking at test3):** a run is excluded only if it has no selected tune record (it crashed) or a NaN/inf training loss in its history. A run whose later epochs get worse is kept: early stopping on select3 already chose its best epoch. If fewer than 4 seeds per arm remain, the look is not run for this experiment.
3. **Readout gate:** N and R seeds only (the contrast's arms): each seed's mean letter mass over all test3 cases and over the no-cost cases >= 0.90. A0 and plain masses are reported, not gated.
4. **Seed condition alone:** if the mean, interval and p conditions hold but the five-seed separation fails, the report adds the fixed sentence "the mean and the interval favour the no-cost extras, but the five-seed separation condition fails, so the frozen rule does not establish it". H and H2 are the only confirmatory tests. If H holds and H2 fails, no substitution of N for R is recommended.
5. **Labels:** every label is in the oracle's best set (in_best_set 1.0); the few disagreements with the lowest-price tie-break (R: 1 below cell, 2 at-or-above cells) are tie-breaks, not errors. The 52 new labels came from one fresh instance and fall only in seeds 3-4 draws (labeller and seed confounded there; stated).
6. **"in_probe"** in the draw counts means the 90 pool cells of the Qwen failure map (the targeted experiment's probe), which were scored but never used for selection. select3 is excluded from every draw, so no extra cell is in the early-stopping set.
7. **The rule hash** in the trainer pin is the hash of the fixed string "no targeting rule: arms N and R only (NOCOST_PLAN.md)" (there is no targeting rule in this experiment), not Qwen's rule.
8. **Power, stated:** with 5 vs 5 seeds the separation condition is strict (complete separation), and on Qwen the H2 intervals were about 0.3 wide, so a failed H2 mostly means too little power. Headroom from tune is not computed tonight (Llama's examples-100 no-cost tune regret is in LLAMA_RESULTS.md); stated as a limitation.

## Changes after G3 (Sonnet + Opus, both go-with-changes; DECISIONS.md O7; while training runs, before the freeze and any test3 score)

1. **Exclusions, mechanical:** the freeze excludes an N or R seed only if it has no selected tune record or a non-finite training loss, lists exclusions with reasons, and needs plain, 3 A0 and at least 4 N and 4 R seeds (else the look is not run). Look-time failures: an arm is resumed at most twice, then counts as crashed (no record); the report needs at least 4 N and 4 R seeds with records.
2. **Frozen code path:** tools/test3m_report.py is added to the freeze's files; the report refuses to build if any frozen file changed, if a record is not a frozen arm, or if its weights differ.
3. **Wording:** H adds "(three of the five draws per arm are the Qwen experiment's draws)"; a fixed sentence for the reverse case (interval entirely above 0); H2 reads "the N draw doing worse than the R draw by more than 0.10 coins on the other case types is (not) excluded", noting R's below-cost extras. The conclusion prints N minus R on the fresh draws (seeds 3-4) beside the Qwen draws (seeds 0-2) and flags the result "not robust to the draw" if the signs differ.
4. **Gates and predictions:** H2 is also gated on mass over its own (other-type) cases; N1 and N5 are unscored if their gate fails.
5. **Descriptives added:** N and R against plain on no-cost cases; the extras stratum (is a test3 cell's (V, grid) among that run's extras?); power and design notes (1/252 separation; conditional p; pooled H2).
6. **Tests:** a 4-seed arm after a crash, a gate failure (not concluded, unscored), a changed frozen file (refuse), records outside the freeze (refuse).
