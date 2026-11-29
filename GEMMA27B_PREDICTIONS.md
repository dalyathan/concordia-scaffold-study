# GEMMA27B_PREDICTIONS: Gemma 2 27B Instruct on the tune cells (written 2026-11-29 ~08:05 UTC, before any 27B plan, code or run; the run itself waits for the owner's choice of pod)

Committed alone. Inputs: the five-model tune table (GEMMA2B_RESULTS.md: Gemma 2 2B 1.036 plain / 0.060 examples-100; Gemma 2 9B record 0.657 / 0.032; Llama, Qwen, Mistral 7-8B), the Gemma 2B readout (needed the "Answer: (" prefix) and the 9B's (did not). Same cells, arms and recipe; soft regret in coins on the 42 tune cells (84 cases); forced-choice letter. Scored later by each item's own definition (Qwen precedence for ranges; a Brier term on every stated event). The 27B would run on an 80 GB GPU (not the A40), so its numbers compare with the others on means only, labelled.

| id | statement | probability |
| --- | --- | --- |
| G1 | The readout needs the assistant prefix (unprefixed train-probe mass < 0.95) | 0.2 |
| G2 | plain tune soft regret in 0.25-0.80 | 0.65 |
| G3 | plain 27B better than plain Gemma 2 9B record (0.657) | 0.6 |
| G4 | the written rule lowers regret (written minus plain interval below 0) | 0.6 |
| G5 | the wrong rule lowers regret at least as much as the written rule (point estimates) | 0.35 |
| G6 | examples-100, 3-seed mean in 0.01-0.08 | 0.7 |
| G7 | every examples-100 seed below plain | 0.9 |
| G8 | examples-100 fail the planted no-cost case in at least 2 of 3 seeds | 0.7 |
| G9 | scrambled N=100 at least 0.15 worse than examples-100 | 0.8 |
| G10 | plain 27B below the stated-cost rule (0.214) | 0.15 |

Why: within Gemma, the 2B (1.04) was worse than the 9B (0.66), so plain should improve with size again; a larger model has more headroom for prompt content to matter (the Gemma family is where the wrong rule did not match the written rule); LoRA should again reach near the floor, and the planted no-cost failure has appeared on all five models. If plain is already below about 0.3, prompt and LoRA gains are headroom-limited (the R1 headroom clause).
