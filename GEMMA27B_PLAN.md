# GEMMA27B_PLAN: Gemma 2 27B Instruct, the top of the Gemma size series (branch `gemma2b`; written 2026-11-29 before any 27B run; the run waits for the owner)

Predictions first: GEMMA27B_PREDICTIONS.md. This plan is GEMMA2B_PLAN.md (with its changes after G1) applied to Gemma 2 27B, with the differences below. **It does not launch anything:** the owner chooses and approves the pod (a new spend on a new GPU type).

**Model.** `google/gemma-2-27b-it` at revision aaf20e6b9f4c0fcf043f6fb2a2068419086d77b0 (harness/models/gemma2_27b.yaml). Gated (manual Gemma licence): the owner's token must have accepted it; the first pod step is a download, and if it is refused the run stops before any GPU job. 46 layers, hidden 4608, final logit soft-cap (30.0) and eager attention like the 2B and 9B; the soft-cap scoring path and the frozen trainer harness/train_lora.py (single-row head, then soft-cap) match each other, as on the 2B (path check 0.0). tools/model_checks.py --write verifies the letter ids, layers and hidden size on the pod before step 4.

**GPU (the main difference).** About 55 GB of bf16 weights plus LoRA activations: an 80 GB card. Proposed: **A100 PCIe 80 GB, RunPod Community Cloud (from $1.19/h; Secure $2.09/h)**, the cheapest card that fits (owner's research request, 2026-11-29). NEW_MODEL_RULES rule 4: every 27B number comes from one GPU type (the A100); comparisons with the A40 models are on means only and labelled "A100 vs A40". The model-free references are GPU-independent. Storage: records pushed and adapters backed up after every run (rule 2); a network volume if Secure Cloud is chosen.

**Arms, readout rule, steps, crash rule, wording rules:** exactly GEMMA2B_PLAN.md: probe on 20 train cases with the fixed rule (prefix "Answer: (" only if the unprefixed probe fails); step 4 plain + four prompt arms + references; step 5 examples-100 at lr 1e-4 and 3e-4 (seed 0), seeds 1-2 at the chosen lr, examples-25, cheapest-label N=25 and N=100, scrambled N=100; headline = select_B-chosen epoch; free-answer checks for plain and the three examples-100 adapters; per-run push and backup; crash rule = NEW_MODEL_RULES rule 12 with the infrastructure exception.

**R1 headroom clause** (as for Llama and Qwen): if plain 27B is below 0.30, R2-R5 are reported as headroom-limited.

**Report.** tools/model_report.py gains `gemma2_27b` (GEMMA27B_RESULTS.md, demo_out/gemma27b_report.json, readout folder demo_out/gemm/ is shared by the probe scripts' naming rule, so the 27B readout files go to demo_out/gemm27/ by a --out-dir change in the driver, tested before the run), G1-G10 scoring, and a six-model table with a GPU column. Tested on real-shaped records in a scratch folder before the run.

**Budget (estimates).** The 27B forward/backward costs about 3.4x the 8B's; an A100 is about 2x an A40, so about 1.7x the 8B's A40 time: probes and free-answer checks 0.4 GPU-h; step 4 1.4; step 5 8 runs x 0.5 = 4.0; adapter free-answer checks 0.4. Total about 6.2 GPU-h: about $7.40 on Community Cloud ($1.19/h) or $13 on Secure ($2.09/h). Budget stop for new step-5 runs: 8 GPU-h. Setup (download about 55 GB, venv, checks) about 30-45 minutes on top.

**Gates.** G1 Sonnet + Opus (estimate over 3 GPU-h) before any GPU time; G2 Sonnet + Opus before any conclusion. No test look in this plan.

**Code items before the run (CPU):** the report entries and tests; the readout-folder separation for the 27B; a pod driver (scripts/pod_gemma27b.sh) from the Gemma 2B one with the model, GPU check (A100 instead of A40), budget and folders changed.
