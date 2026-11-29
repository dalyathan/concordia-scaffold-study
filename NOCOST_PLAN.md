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

**Rule H (primary), N minus R on test3 no-cost cases:** mean < 0; 95% two-level interval (resampling each arm's seeds, then (V, grid) groups; 10,000 resamples; PCG64 seed 0) below 0; group sign-flip p < 0.05; **the worst N seed mean below the best R seed mean**; readout gate (every N, R, A0 seed and plain with mass >= 0.90 on all test3 cases and on no-cost cases).
**Rule H2 (harm):** N minus R on the other case types (below and at-or-above): the interval's upper bound <= +0.10.

**Wording, fixed now:**
- H holds: "on Llama 3.1 8B, 50 random no-cost extra examples reduced no-cost regret on test3 more than 50 random extra examples"; fails: "on Llama 3.1 8B, 50 random no-cost extra examples were not shown to reduce no-cost regret on test3 more than 50 random extra examples"; gate fails: "not concluded".
- H2 holds: "harm above 0.10 coins on the other case types is excluded"; fails: "harm above 0.10 coins on the other case types is not excluded".
- A rule can fail on one seed or on the interval alone; the report lists which condition failed. "Not shown" means not established.

**Descriptive:** by type, V band and grid; N and R against A0 and plain; per-seed means; label agreement by arm; the planted cases per seed; the extras stratum (is a test3 cell's (V, grid) among the run's extras?); Qwen's test3 N and R beside it (another model; no test).

**Report:** tools/nocost_report.py (imports the frozen tools/test3_report.py statistics), tested on stand-in records in a scratch folder before the look; frozen in the freeze.

**GPU:** 10 runs at about 0.44 GPU-h (Llama, 750 steps) = 4.4, plus the plain select3 record; look about 1.2 GPU-h (14 arms). Total about 5.7 GPU-h, about $3.40. Budget stop for new runs: 6 GPU-h of this experiment's records. Gates: G1 Sonnet + Opus (over 3 GPU-h); G3 Sonnet + Opus before the look.
