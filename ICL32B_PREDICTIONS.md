# ICL32B_PREDICTIONS: the same worked examples in the prompt of plain Qwen 2.5 32B (written 2026-11-30 ~06:30 UTC, before any plan, code or run of this experiment)

Committed alone. Question (raised by both reviewers of the 32B run): is the LoRA gain from fine-tuning, or would the same Claude-labelled worked examples shown in the prompt do as well? Arms, all on plain Qwen 2.5 32B Instruct (no adapter), tune cases only, one A100 SXM4 80 GB, forced-choice letters read unprefixed as in the 32B run: k Claude-labelled training examples as earlier chat turns, k = 10 (two example draws) and k = 25 (one draw), and k = 10 with the scrambled labels (one draw). Inputs known now: plain 0.436, teacher paragraph 0.205, examples-100 LoRA 0.045, always-cheapest 0.429, stated-cost rule 0.214 (all tune, soft regret in coins).

| id | statement | probability |
| --- | --- | --- |
| I-1 | k=10 Claude labels, mean of the two draws, scores below plain 0.436 | 0.85 |
| I-2 | k=10 Claude labels mean is below the teacher paragraph 0.205 | 0.55 |
| I-3 | k=10 Claude labels mean is within 0.10 of the examples-100 LoRA mean 0.045 (at most 0.145) | 0.3 |
| I-4 | k=25 Claude labels scores below k=10 draw 0 (point estimates) | 0.65 |
| I-5 | k=10 scrambled labels at least 0.15 worse than k=10 Claude labels, draw 0 | 0.7 |
| I-6 | k=10 Claude labels (draw 0) passes the planted no-cost case | 0.4 |
| I-7 | mean letter mass is at least 0.95 in every in-context arm | 0.9 |
| I-8 | the four runs use at most 1.5 GPU-h in total (run records) | 0.6 |

Why: the 7B and 32B plain models answer the format cleanly, and the teacher paragraph (one short lesson) already halves plain's regret, so ten worked cases should help a lot, but a LoRA sees 500 prompt-answer pairs and updates the weights directly, so matching it from ten shown cases is unlikely; more shown cases should help; scrambled labels should hurt, but in-context learners are often insensitive to label content (the scrambled arm may stay near plain, which would still count as 'at least 0.15 worse' only if it is above k=10 Claude plus 0.15).
