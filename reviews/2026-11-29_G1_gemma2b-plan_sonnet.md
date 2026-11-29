# G1 Gemma 2B plan: Sonnet (packet /tmp/gate_G1_976ed251)

**Verdict: go-with-changes.** The reviewer saw only the markdown files (no code).
1. Size comparison confounded (one model per size, one recipe; 9B prompt arms A10G and pre-refactor): call gaps descriptive at this recipe; A40-vs-A40 only for plain and LoRA; relabel S3/S9.
2. lr grid may be at its edge for a 2B: allow 1e-3 if 3e-4 wins by > 0.005, or state the optimum is not bracketed.
3. Fix the headline epoch (select_B-chosen) before the run; last epoch as sensitivity.
4. Weak/correlated predictions (S8 given S7; S2-S4 overlap): Brier descriptive.
5. Letter/position bias could drive plain's regret: report the letter distribution and the anchors.
6. 19 clusters, 3 seeds; S12 is n=1 in a thin slice; S13 a 0.05 band on one seed: descriptive; per-seed values.
7. S14: pin the denominator; parsed agreement plus parse rate.
8. Minor: dates (UTC vs local); budget consistent; Sonnet-alone G1 correct.
Code: not readable in the packet; check on the pod that train_lora's soft-cap path matches scoring (log the parity value), eager attention and letter ids.
Before any test look: adapters, readout, texts, metric, comparisons, rules, intervals, test set with reuse justified, report hash, meaning of a null, lr outcome, G3, the owner's go.
