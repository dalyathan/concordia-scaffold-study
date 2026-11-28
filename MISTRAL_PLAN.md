# MISTRAL_PLAN: Mistral 7B Instruct v0.3 replication of the haggling study (branch `mistral`; DRAFT for G1; written 2026-11-28 before any Mistral run)

Predictions were committed alone first (MISTRAL_PREDICTIONS.md, 3e4828e). This plan follows NEW_MODEL_RULES.md. It is the Qwen plan (QWEN_PLAN.md, after its G1), with the same arms, recipe, decision rules R1-R5, stops, crash rule, prediction-scoring precedence and report, applied to Mistral. Only the differences are written out here.

**Model.** `mistralai/Mistral-7B-Instruct-v0.3` at revision c170c708 (harness/models/mistral7b_v03.yaml).
- Access: the Hugging Face API reports the repository as **not gated** (checked 2026-11-28; its main sha is c170c708, the pinned revision), so no terms form is needed. Rule 1 still applies: the pod token's read access is checked by a download before any GPU job.
- No final logit soft-cap, so the unchanged readout path is used, the one Llama and Qwen used.
- The chat template has **no system role**: the system sentence is folded into the user turn, exactly as the harness does for `system_role: false`. tools/model_checks.py records whether the template accepts a system message; the config stays `false` either way.
- The answer letters are single tokens in context (ids 29476, 29494, 29485, 29483, 29474), per the model check of 2026-11-23. The check is rerun on the pod with the pinned revision before step 4.

**Data, splits and cells.** As for Qwen: train and tune only, plus select_B for early stopping and the lr choice. No test split is opened. The same 100 Claude-labelled training cells.
- **Coverage (rule 11):** those cells cover resale values 2-9, grids A-C and wordings 0-1. High-value no-cost deals are thin. Tune has the same ranges, so this limits generalisation claims, not the tune comparison, and is stated as a limitation.
- The targeted experiment (TARGETED_PLAN.md) is the place where coverage is varied. It is not repeated on Mistral unless its Qwen G2 says so.

**Readout rule (fixed now, as for Qwen).**
1. `scripts/llama_readout_probe.py --model mistral7b_v03` runs on the same 20 train cases outside the 100 cells and select_B. It passes iff the mean bare-letter mass at the first assistant token is >= 0.95 **and** every case type's mean is >= 0.90.
2. If it fails, the assistant prefix "Answer: (" is set in the config and the probe is rerun on the same cases. If it still fails, stop before step 4 and report.
3. The tune cells never choose the framing.
4. If the prefix is used, a CPU check compares the natural tokenisation of "<prompt>Answer: (" + letter with the prefix tokens followed by the letter id. A mismatch is reported as off-distribution, not as a stop.
5. The free-answer agreement (`scripts/llama_freegen_check.py`, plain greedy decoding, repetition penalty 1.0) is descriptive, for plain and later for each examples-100 adapter.
6. **M1 is scored on the train probe's unprefixed mean.**
7. If the train probe passes but plain tune mass is below 0.9 at step 4, the run stops and is reported. The framing is not switched.

**Step 4 (GPU, `scripts/llama_step4.py --model mistral7b_v03`, train and tune).** Run:
- plain;
- the four prompt arms (written rule, Claude's lesson, neutral text, wrong rule), with texts byte-equal to the earlier rows;
- `plain:noprefix` on train, only if a prefix is used.

The model-free references are already on file.

**Step 5 (GPU, `scripts/llama_step5.py --model mistral7b_v03`).** The Qwen run list:
- examples-100 seed 0 at lr 1e-4 and 3e-4, with the same lr rule (lower select_B soft regret; within 0.005, 1e-4);
- examples-100 seeds 1-2 at the chosen lr;
- examples-25;
- cheapest-label N=25 and N=100;
- scrambled N=100.

Every run is also scored at its last epoch on tune, as before. The budget stop for new runs is 5 GPU-h (the driver's default for unlisted models).

**Report.** tools/llama_report.py is frozen by hash for the test2 look (NEW_MODEL_RULES.md rule 14), so it is not edited. A new `tools/model_report.py` is written and tested before step 4. It:
- sets the report module's output paths for Mistral (MISTRAL_RESULTS.md, demo_out/mistral_report.json, demo_out/mist/);
- reuses its build;
- replaces only the Qwen-specific prediction scoring with Mistral's (MISTRAL_PREDICTIONS.md, each prediction scored by its own definition with the Qwen precedence rule);
- extends the three-model table to four columns.

LLAMA_RESULTS.md and QWEN_RESULTS.md must regenerate byte-identically with the tool, and that is checked by its test.

**Infrastructure before any GPU time (rules 1-5).**
- **Tokens:** check the HF token can download the Mistral repo and its write access to the artifact repo, and check that the GitHub token can push.
- **A40 only.**
- **Lock file:** peft is in the lock on this branch (it inherits the fix).
- **Backups:** `scripts/backup_llama_artifacts.py --model mistral7b_v03` after step 5, under `mistral/` on the hub, then verified by download. This needs the script's tag map to include Mistral. That is a code item, since the script is not frozen.

**Gates.**
- **G1:** Sonnet + Opus, because the estimate (about 3.5 GPU-h) is above 3 GPU-h.
- **G2:** Sonnet + Opus before any conclusion.
- **A test look:** test2 is already used for Llama and Qwen; Mistral would get its own test plan, G3, the owner's go and the pin.

**Budget (estimates).**
- readout probe and free-answer check: 0.15 GPU-h;
- step 4: 0.85 GPU-h;
- step 5: 8 runs at about 0.3 GPU-h;
- adapter free-answer checks: 0.15 GPU-h.

Total about 3.5 GPU-h, about $2.10 on the A40. The budget stop for new runs is at 5 GPU-h.

**Code items (CPU, before step 4; tested). Done before G1:** tools/model_report.py written (tests/test_model_report.py: the Qwen build through the wrapper hashes identical to the direct build; a Mistral build runs into a scratch folder); the backup tag map has mistral7b_v03 → mistral/ and also collects demo_out/mist/. Items:
- `tools/model_report.py` (above);
- the backup script's tag map;
- confirm that llama_readout_probe.py and llama_freegen_check.py write to demo_out/mist/ (their `model.split("_")[0][:4]` rule gives "mist").

## Changes after G1 (Sonnet + Opus, both go-with-changes; DECISIONS.md M1)

1. **Crash rule: NEW_MODEL_RULES rule 12 holds.** A run that crashes or diverges is reported, not rerun. The one exception is a crash before any epoch is scored that is clearly infrastructural (pod restart, network loss, out of disk). That run may be restarted once, with its partial files moved to demo_out/adapters_harness/_failed/ (which the backup collects), and it is logged. This overrides the Qwen crash rule.
2. **Backups during step 5 (rule 2):** after step 4, and after every step-5 run record appears, records are committed and pushed and `scripts/backup_llama_artifacts.py --model mistral7b_v03` runs. That is a polling loop on the pod, not one backup at the end.
3. **Rule 10 in full:** free-answer regret (free answer against the forced letter's hard regret) is reported descriptively for plain and the three examples-100 adapters. The inherited report already computes it (the "free-answer regret" table).
4. **Readout:** M1 is scored on the unprefixed train-probe mean only; the per-type floor's outcome is reported separately. If the prefix is used, the letter ids are rechecked in the prefixed context (the probe's top tokens after "(") before step 4, and the mass on space-prefixed letter pieces is reported descriptively. Step 4 scores plain tune first and stops at once if its mass is below 0.9, so a framing failure costs only the plain tune pass.
5. **Confound stated:** Mistral has no system role, so the system sentence and each arm's note sit in the user turn. Prompt-arm effects and the plain-to-adapter gap on Mistral are not model-independent effect sizes; if a prefix is used, plain on Mistral is compared with the other models only under that label.
6. **Scoring definitions pinned in tools/model_report.py:** M4 is scored on its own point definition (wrong-rule mean <= method mean), not R2's paired test. M11 counts seeds with a failing planted no-cost case. M13 uses the chosen lr's three main adapters and needs exactly three values, else "not testable". M12 and M13 report agreement on parsed answers with the letter-parsed agreement and parse rate alongside. The mean Brier is descriptive (the items are correlated). Tests: tests/test_model_report.py runs every M1-M13 path on real-shaped (Qwen) records, checks that the wrapper's Llama and Qwen outputs equal the frozen tool's, and that nothing outside scratch folders is written.
7. **Reading results:** non-rejection is "not shown", not "absent". The lr rule uses select_B, never tune.
8. **Test look:** none in this plan. A Mistral test look gets its own plan, freeze, G3 and owner go. test2 was informed by the earlier looks, so reusing it must be justified in writing.

Deferred (logged): the coverage table by type x V band x grid x wording and select_B coverage (rule 11) is committed before step 5; download size (both weight formats were fetched, about 29 GB, fine on the 100 GB disk); the Gemma column uses the A10G originals, labelled.
