# TEST3M_PLAN: one test3 look each for Mistral 7B v0.3 and Gemma 2 2B (branch `gemma2b`; written 2026-11-29 before any test3 score for these models)

Predictions first: TEST3M_PREDICTIONS.md. Owner's go: DECISIONS.md O1 (conditional on this plan's G3). Lock token `G3-OWNER-GO:2026-11-29-overnight`; pin `scorer-pin-1` (HARNESS_PIN_REF).

**Why test3, not a new set.** test3 (demo/gen_test3.py: 120 locked cells, 240 cases; fingerprinted) has been scored only for Qwen 2.5 7B. Its problems are disjoint from every training, tune and select cell. Neither model's recipe or adapters were chosen with any test3 output: Mistral and Gemma 2B ran the Qwen recipe unchanged, and their adapters were selected on select_B. The Qwen test3 result is known and informed TEST3M_PREDICTIONS.md; that is stated. test3 is out of family for both models (V 10-15, grids D-F and wordings 2-3 never occur in training), so it measures generalisation beyond the training ranges, as test2_newkey did for Llama and Qwen. The rules below are judged on all test3 cases and on its no-cost cases, not on an in-family slice.

**Arms per model (frozen by file hash before any score):** plain; examples-100 seeds 0-2 at the chosen lr (the select_B-selected adapters, never `_last`); scrambled N=100 (seed 0); cheapest-label N=100 (seed 0). The model-free references (oracle, uniform, always-cheapest, stated-cost rule) are the existing test3 records under runs/haggling/none (CPU, model-free; scored once). Prompt arms are not in this look.

**Mechanics** (scripts/test3m_look.py, a new module; the frozen scripts/test2_look.py and tools/test3_report.py are imported, not edited): a freeze file per model (demo/gen/test3m_freeze_<model>.json) with the arms' tune records, adapter hashes, the package versions and file hashes; refuses to build once that model has test3 records; clean tree, committed freeze and the pin before anything is written; all tune preflights (each arm re-scored on tune, max |dp| < 1e-3 against its committed record) before any test3 case; one process per arm; a commit after each arm; resume scores only arms without a record; the harness one-look guard keyed on (model, split, solver, seed).

**Rules (per model; "holds" needs every condition):**
- **K1 (training helps out of family):** examples-100 minus plain on all test3 cases: mean < 0; 95% two-level interval (resampling examples-100 seeds, then (V, grid) groups; 10,000 resamples, PCG64 seed 0) below 0; group sign-flip p < 0.05; every examples-100 seed's mean below plain's.
- **K2 (beats the stated-cost rule where there is no stated cost):** examples-100 minus the stated-cost rule on no-cost cases: the same four conditions (the rule is one record).
- **K3 (the labels' content matters):** examples-100 minus scrambled N=100 on all cases: the same four conditions.
- **Readout gate:** every adapter seed and plain has mean letter mass >= 0.90 on the rule's cases, or the rule reads "not concluded".
- The p-value is conditional on the adapters (it flips (V, grid) groups of seed-mean differences); the seed condition carries the seed variance. With few seeds and clusters the intervals undercover; that is stated in the report.

**Conclusion wording, fixed now (per model M; one sentence per rule):**
- K1 holds: "on test3, M's adapters trained on Claude's 100 examples had lower regret than plain M"; fails: "on test3, M's adapters were not shown to beat plain M".
- K2 holds: "on test3's no-cost cases, M's adapters beat the stated-cost rule"; fails: "on test3's no-cost cases, M's adapters were not shown to beat the stated-cost rule".
- K3 holds: "on test3, Claude's labels beat scrambled labels for M"; fails: "on test3, Claude's labels were not shown to beat scrambled labels for M".
- Readout gate fails: "the comparison is not concluded". "Not shown" means not established, not shown absent. Every sentence is scoped to test3 and one model.

**Descriptive (no rule):** regret by type; V 2-9 vs V 10-15; grids A-C vs D-F; wordings 0-1 vs 2-3; cheapest-label against always-cheapest; per-seed means; the planted cases per seed; Qwen's A0 and plain on test3 beside them (another look, another model; no test).

**Report:** tools/test3m_report.py (new; imports Arm, two_level, perm and load from the frozen tools/test3_report.py) writes TEST3M_RESULTS.md and demo_out/test3m_report.json; tested before the look on stand-in records in a scratch folder (rule 15); frozen in each freeze file. Predictions P1-P10 scored by their own definitions.

**GPU:** about 0.6 GPU-h for Mistral (5 adapters + plain: preflights and 240 cases x 5 orders each), about 0.3 for Gemma 2B. Same A40.

**Order:** Mistral's freeze and look can run as soon as G3 is done; Gemma 2B's freeze is built only after its step 5, its tune G2 and its report are complete.

## Changes after G3 (Sonnet + Opus, both go-with-changes for Mistral; DECISIONS.md O2; made before any test3 score for these models)

1. **Report checks (code):** every arm must score exactly the same non-planted test3 cases as examples-100 (else the report stops); the records must be exactly the frozen (solver, seed) set with the frozen adapter weights and a passing tune preflight on record (else it stops); every case carries V, grid_name and wording; every descriptive slice is non-empty.
2. **Readout gate, one definition:** every model arm (plain, the three examples-100 seeds, scrambled, cheapest-label) has mean letter mass >= 0.90 on all test3 cases and on its no-cost cases; if not, every rule for that model reads "not concluded".
3. **Wording:** K2 adds "(which on these cases equals always-cheapest)"; K3 compares with "the one scrambled-label adapter" (one seed, selected on select_B; no extra seeds are trained: stated as a limitation).
4. **Reading:** plain is close to uniform guessing on tune for both models, so K1 says little about generalisation; the descriptive contrasts of examples-100 against uniform, always-cheapest and the stated-cost rule on all cases (two-level intervals), K2 split by V band, per-seed means, and Qwen's A0 beside it are reported. A rule can fail on one seed or on the interval alone; the report lists which condition failed. No correction across the six rule tests; each sentence is scoped to one rule and one model.
5. **Gemma 2B is not cleared by this G3.** Its freeze (chosen lr, adapter hashes, preflights) is built after its tune G2 and goes to a short G3 confirmation (Sonnet + Opus) before its look. Its trainer is harness/train_lora.py (the frozen one; Mistral's is train_lora_v2, DECISIONS.md M4); the recipe is otherwise the Qwen recipe. P4-P6 and P8 were written before Gemma 2B's tune results were complete (only its step-4 numbers and one training run were known).
