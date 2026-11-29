# GEMMA2B_PLAN: Gemma 2 2B Instruct, the size comparison within the Gemma family (branch `gemma2b`; written 2026-11-29 before any Gemma 2B run)

Predictions were committed alone first (GEMMA2B_PREDICTIONS.md). This plan follows NEW_MODEL_RULES.md and is MISTRAL_PLAN.md (with its "Changes after G1") applied to Gemma 2 2B: the same arms, recipe, decision rules R1-R5, stops, prediction-scoring precedence and report. Only the differences are written out here.

**Model.** `google/gemma-2-2b-it` at revision 299a8560bedf22ed1c72a8a11e7dce4a7f9f51f8 (harness/models/gemma2_2b.yaml; the project pin in scripts/download_models.py).
- **Gated (Gemma licence).** Rule 1: the pod token's access is checked by a download before any GPU job; if it fails, stop and ask the owner to accept the licence.
- **Final logit soft-cap (30.0)**, like the 9B: the harness scores it on the soft-cap path (last hidden row, float32 soft-cap; DECISIONS.md L35/L38).
- **Trainer: the frozen harness/train_lora.py.** Its readout (last hidden row through the head, then the soft-cap) is the same computation as the soft-cap scoring path, which is how the Gemma 9B parity was established. harness/train_lora_v2.py (full-sequence head) matches the non-soft-cap path only, so it is not used here. The parity assert (1e-2) decides at the start of every run, as before.
- `attn_implementation: eager` (Gemma 2 soft-capped attention). No system role (the system sentence is folded into the user turn, as for the 9B and Mistral).
- The answer letters are single tokens in context (235250, 235268, 235260, 235258, 235249; same tokenizer as the 9B). tools/model_checks.py --write reruns on the pod before step 4.

**Why this model.** It is the size question: Gemma 2 2B against Gemma 2 9B, same family, tokenizer, template and recipe. The 9B numbers are imported records from the pre-refactor code (A10G), with an A40 rescore for plain and the LoRA arms (QWEN_RESULTS.md three-model table). The 2B runs entirely in the harness on the A40. The comparison is labelled accordingly: plain and the LoRA arms compare A40 to A40; the 9B prompt arms exist only on the A10G.

**Data, splits and cells.** Train and tune only, select_B for early stopping and the lr rule; the same 100 Claude-labelled cells. No test split. Coverage: COVERAGE.md (rule 11). Training, select_B and tune all span V 2-9, grids A-C and wordings 0-1. No-cost grid A and grid C have 8 training cells each (thin); the planted no-cost case is in grid A. This is a stated limitation, the same for every model.

**Readout rule (fixed now, as for Mistral).** `scripts/llama_readout_probe.py --model gemma2_2b --split train_other --threshold 0.95` on the same 20 train cases. If the unprefixed probe fails (mean bare-letter mass < 0.95, or any type's mean < 0.90), the prefix "Answer: (" is set in the config and the probe is rerun; if that fails too, stop before step 4. S1 is scored on the unprefixed mean. Step 4 stops after plain tune if its mass is below 0.9.

**Step 4** (`scripts/llama_step4.py --model gemma2_2b`): plain, the four prompt arms (texts byte-equal), model-free references (the step rewrites them; duplicates are moved aside by the driver, DECISIONS.md M5).

**Step 5** (`scripts/llama_step5.py --model gemma2_2b --budget-stop-h 3`, trainer: the frozen one): examples-100 seed 0 at lr 1e-4 and 3e-4 (the lr rule: lower select_B soft regret; within 0.005, 1e-4); seeds 1-2 at the chosen lr; examples-25; cheapest-label N=25 and N=100; scrambled N=100; each also scored at its last epoch on tune.

**Crash rule** (NEW_MODEL_RULES rule 12, as in MISTRAL_PLAN change 1): a run that crashes or diverges is reported, not rerun; an infrastructure crash before any epoch is scored may be restarted once, logged, with its partial files in `_failed/`. A parity stop is not an infrastructure crash: it stops the step and is reported before anything else is changed.

**Report.** tools/model_report.py gains `gemma2_2b` (GEMMA2B_RESULTS.md, demo_out/gemma2b_report.json, readout files in demo_out/gemm/), its prediction scoring S1-S14 (each by its own definition), and a five-model table (Gemma 9B, Llama, Qwen, Mistral, Gemma 2B). The existing tests extend to it (every S path run on real-shaped records; nothing written outside scratch). Free-answer agreement and regret: plain and the three chosen examples-100 adapters, descriptive.

**Wording rules carried over from the Mistral and Qwen reviews.** Prompt gains are described against the wrong rule and the content-free "offer lower" shift. "Not shown" means not established. Tune results are in-family. Intervals are over cases, not seeds; with 19 clusters they undercover. The planted cases are reported in full (each case, each seed).

**Infrastructure.** A40 only. Backups after step 4 and after every step-5 run (backup tag `gemma2b/`; the log is written outside its own glob). The pod driver is scripts/pod_gemma2b.sh, the Mistral driver with the model, probe folder, trainer and budget changed.

**Gates.** G1: Sonnet alone (estimate under 3 GPU-h, below). G2: Sonnet + Opus before any conclusion. No test look in this plan.

**Budget (estimates).** A 2B forward and backward pass costs about a third of the 7B's: probes and free-answer checks 0.15 GPU-h; step 4 0.3; step 5 8 runs at about 0.12 = 1.0; adapter free-answer checks 0.2. Total about 1.7 GPU-h, about $1. Budget stop for new step-5 runs: 3 GPU-h.

## Changes after G1 (Sonnet alone, estimate under 3 GPU-h; go-with-changes; DECISIONS.md G2)

1. **Size is not isolated.** Each size is one model at one recipe (rank 4, lr grid 1e-4 / 3e-4, set on 7-9B models). Any 2B-vs-9B gap is a descriptive difference at this recipe, not an effect of size. Only plain and the LoRA arms compare A40 to A40 (the 9B prompt arms are A10G, pre-refactor). S3 and S9 are read as "against the 9B record", not as size claims.
2. **lr bracketing.** If 3e-4 wins the lr rule by more than 0.005 on select_B, the report states that the lr optimum is not bracketed for the 2B; no extra lr is run in this plan.
3. **Headline epoch fixed now:** every headline number is the select_B-chosen epoch; the last epoch is a tune-only sensitivity, never the headline.
4. **Predictions are descriptive:** the mean Brier is not a calibration claim (S8 follows from S7; S2-S4 overlap). S12 rests on one planted case in a thin slice (no-cost grid A, 8 training cells) and S13 on one examples-25 seed: both descriptive.
5. **Bias anchors:** the report's top-letter share per arm and the uniform (1.26) and always-cheapest (0.429) references are read beside every "better than plain".
6. **Seeds:** per-seed values and the seed range are reported next to every 3-seed mean; intervals are over cases.
7. **Free answers:** agreement on parsed answers, with letter-parsed agreement and the parse rate alongside (as for Mistral).
8. **Checks on the pod:** the parity value is printed by the trainer at every run start (the 1e-2 assert decides); model_checks reruns the letter ids before step 4.
